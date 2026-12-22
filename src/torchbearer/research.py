"""Durable, bounded research rounds using the public task and verification contracts."""

import json
import re

from .audit import scorecard
from .contracts import Agent, ModelIdentity, Result, Task
from .coordinator import Coordinator
from .graph import claim_at, resolve_dependencies
from .memory import record_claim
from .runtime import Runtime
from .store import canonical


INVESTIGATE = """Develop the strongest defensible answer to the supplied question. Address earlier
objections, check limiting cases, compare relevant precedents and identify what remains unknown.
Return statement (string), assumptions (array of strings), argument (detailed string including
calculations and evidence locations), next_action (string). If blocked, return instead just
request (nonempty string specifying the missing source or computation and why it matters)."""
DERIVE = """Independently solve the stated problem from the approved brief. Give a checkable
derivation or counterexample, limits and unresolved steps. Return account and scope (strings)."""
COMPARE = """Compare the original with your frozen independent account. State the exact scope,
discrepancies, corrections and missing evidence. Return verdict (supported, conditional,
counterexample or unresolved), reasons and next_action (strings). Use supported only when the
entire statement follows under its stated conditions. Identify any counterexample explicitly."""
AUDIT = """Examine the research trajectory and referenced evidence. Identify premature closure,
neglected feasible methods and any need to change scope. Return recommendation and basis (strings)."""


def text(value):
    return isinstance(value, str) and bool(value.strip())


def validate(kind, body):
    if not isinstance(body, dict):
        raise ValueError('Expected a JSON object')
    fields = {'research': ('statement', 'argument', 'next_action'),
              'blind_derivation': ('account', 'scope'),
              'comparison': ('verdict', 'reasons', 'next_action'),
              'material': ('response', 'provenance'),
              'audit': ('recommendation', 'basis')}
    if kind == 'research' and set(body) == {'request'} and text(body['request']):
        return
    if not all(text(body.get(key)) for key in fields[kind]):
        raise ValueError(f'{kind} requires nonempty strings: {fields[kind]}')
    if kind == 'research':
        items = body.get('assumptions')
        if not isinstance(items, list) or not all(map(text, items)) or len(set(items)) != len(items):
            raise ValueError('Expected distinct assumptions')
    if kind == 'comparison' and body['verdict'] not in ('supported', 'conditional', 'counterexample', 'unresolved'):
        raise ValueError('Invalid comparison verdict')


class ScientificBackend:
    def __init__(self, provider, resources):
        self.provider, self.resources = provider, resources

    def run(self, agent, task, materials):
        if task.kind == 'material':
            if self.resources is None:
                raise ValueError('Material worker is not configured')
            result = self.resources.run(agent, task, materials)
        else:
            result = self.provider.run(agent, task, materials)
        if result.status == 'completed':
            try:
                validate(task.kind, result.content)
            except ValueError as exc:
                return Result('unknown', {'error': str(exc), 'received': result.content})
        return result


class Waiting(Exception):
    """An explicit handoff or budget boundary, with a durable continuation point."""


class Investigation:
    def __init__(self, store, plan, identities, provider, budget, resources=None):
        if store.is_demo or budget < 1:
            raise ValueError('Use project state and a positive dispatch budget')
        if not isinstance(plan, dict) or set(plan) - {'id', 'question', 'sources', 'topics', 'depends_on'}:
            raise ValueError('Expected a research plan with id, question and optional sources, topics, depends_on')
        if not isinstance(plan.get('sources', []), list):
            raise ValueError('Sources must be an array of brief materials')
        self.name = plan.get('id')
        if not text(self.name) or not re.fullmatch(r'[a-zA-Z0-9_-]+', self.name) or not text(plan.get('question')):
            raise ValueError('Supply a unique alphanumeric plan id and a question')
        self.topics = plan.get('topics', [self.name])
        if not isinstance(self.topics, list) or not all(map(text, self.topics)) or len(set(self.topics)) != len(self.topics):
            raise ValueError('Expected distinct topic names')
        if not {'researcher', 'verifier'} <= set(identities) <= {'researcher', 'verifier', 'auditor'}:
            raise ValueError('Configure researcher, verifier and optionally auditor')
        agents = {role: Agent(role, role, ModelIdentity(**spec)) for role, spec in identities.items()}
        a, b = agents['researcher'].model, agents['verifier'].model
        if a.parameter_id == b.parameter_id or (a.provider, a.model) == (b.provider, b.model):
            raise ValueError('Use distinct research and verification models and parameter identities')
        self.audit = 'auditor' in agents
        self.store, self.budget = store, budget
        self.coordinator = Coordinator(store)
        self.resources = resources
        self.runtime = Runtime(self.coordinator, ScientificBackend(provider, resources))
        self.prefix = 'study:' + self.name
        self.brief = self.prefix + ':brief'
        self.dependencies = plan.get('depends_on', [])
        if not isinstance(self.dependencies, list) or any(not isinstance(x, dict) for x in self.dependencies):
            raise ValueError('Pin prerequisites as id/revision records')
        with store.transaction():
            store.db.execute("INSERT OR IGNORE INTO controls VALUES('research_runner','true')")
            if not self.has_artifact(self.prefix):
                if store.db.execute('SELECT 1 FROM claims WHERE id=?', (self.name,)).fetchone():
                    raise ValueError('Claim identity already exists')
            if resources:
                # Material preparation is a researcher task with a dedicated command.
                self.coordinator.register(Agent('materials', 'researcher', ModelIdentity('host', 'materials', 'host-tool')))
            resolve_dependencies(store, self.dependencies)
            for agent in agents.values():
                self.coordinator.register(agent)
            self.save(self.prefix, {'plan': plan, 'agents': identities})
            self.save(self.brief, {'question': plan['question'], 'sources': plan.get('sources', [])})

    def save(self, key, body, origin=None):
        self.store.put_artifact(key, body, visibility='restricted', origin=origin)
        return key

    def has_artifact(self, key):
        return self.store.db.execute('SELECT 1 FROM artifacts WHERE id=?', (key,)).fetchone() is not None

    def task_row(self, key):
        return self.store.db.execute('SELECT state,spec,result FROM tasks WHERE id=?', (key,)).fetchone()

    def execute(self, task):
        row = self.task_row(task.id)
        if not row:
            if task.kind == 'comparison':
                self.coordinator.comparison_task(task.case_id, task.id, goal=COMPARE)
            else:
                if task.kind != 'blind_derivation':
                    for artifact in task.artifact_ids:
                        self.coordinator.share(artifact, [task.agent_id])
                self.coordinator.submit(task)
            row = self.task_row(task.id)
        if row['spec'] != canonical(vars(task)):
            raise ValueError(f'Task definition changed: {task.id}')
        while row['state'] == 'pending' and self.budget:
            if self.runtime.tick(task_id=task.id) is None:
                break
            self.budget -= 1
            row = self.task_row(task.id)
        if row['state'] != 'completed':
            raise Waiting({'task': task.id, 'state': row['state'], 'budget_remaining': self.budget})
        body = json.loads(row['result'])
        validate(task.kind, body)
        return body

    def draft(self, prefix, context, supplies):
        materials = list(context)
        while True:
            key = prefix + ':research:' + str(len(materials) - len(context))
            report = self.execute(Task(key, 'researcher', 'research', INVESTIGATE, tuple(materials)))
            if set(report) != {'request'}:
                replies = materials[len(context):]
                return self.save(key + ':original', report, key), report, replies
            reply = key + ':reply'
            job = key + ':material'
            if self.task_row(job) or (self.resources and key not in supplies and not self.has_artifact(reply)):
                if not self.resources and not self.has_artifact(reply):
                    raise Waiting({'state': 'material_worker_required', 'task': job})
                request = self.save(key + ':request', report, key)
                data = self.execute(Task(job, 'materials', 'material',
                    'Prepare the requested evidence. Return response and provenance as strings.', (request,)))
                self.save(reply, {**report, **data}, job)
            elif key in supplies:
                if not text(supplies[key]):
                    raise ValueError('Supply a nonempty source or computation report')
                self.save(reply, {'request': report['request'], 'response': supplies[key]}, key)
            if not self.has_artifact(reply):
                raise Waiting({'state': 'material_requested', 'task': key, **report})
            materials.append(reply)

    def verify(self, case, original, claim):
        def stage():
            row = self.store.db.execute('SELECT state FROM cases WHERE id=?', (case,)).fetchone()
            return row['state'] if row else None
        if stage() is None:
            self.coordinator.begin_verification(case, 'researcher', 'verifier', [self.brief], original,
                                                target_claim=claim)
        if stage() == 'deriving':
            derive = Task(case + ':derive', 'verifier', 'blind_derivation', DERIVE, (self.brief,), case_id=case)
            self.execute(derive)
            self.coordinator.freeze(case, derive.id)
        comparison = Task(case + ':compare', 'verifier', 'comparison', COMPARE,
                          (self.brief, case + ':independent-account', original), case_id=case)
        review = self.execute(comparison)
        if stage() == 'comparing':
            self.coordinator.close_comparison(case, comparison.id)
        return self.save(comparison.id + ':report', review, comparison.id), review

    def run(self, rounds, supplies, guidance, traces):
        if rounds < 1 or not isinstance(supplies, dict):
            raise ValueError('Use positive rounds and a JSON object of material responses')
        context = [self.brief]
        for dep in self.dependencies:
            prior = claim_at(self.store, dep['id'], dep['revision'])
            context.append(self.save(self.prefix + ':prior:' + str(len(context)), prior))
        for revision in range(1, rounds + 1):
            prefix = f'{self.prefix}:r{revision}'
            note = prefix + ':guidance'
            if str(revision) in guidance:
                if not text(guidance[str(revision)]):
                    raise ValueError('Guidance must be nonempty text')
                if self.task_row(prefix + ':research:0') and not self.has_artifact(note):
                    raise ValueError('Give new guidance for an unstarted round')
                self.save(note, {'guidance': guidance[str(revision)]}, 'operator')
            if self.has_artifact(note):
                context.append(note)
            original, draft, replies = self.draft(prefix, context, supplies)
            context.extend(replies)
            claim = {'id': self.name, 'revision': revision, 'statement': draft['statement'],
                     'assumptions': draft['assumptions'], 'topic_ids': self.topics,
                     'depends_on': self.dependencies, 'evidence_ids': [self.brief, *replies, original],
                     'verification': {'agent': prefix, 'human': None}}
            report_id, review = self.verify(prefix, original, claim)
            # A counterexample to a proposed statement does not make that statement true.
            claim['outcome'] = review['verdict']
            if review['verdict'] == 'counterexample':
                claim.update(outcome='failed_attempt', failure_reason=review['reasons'])
            try:
                retained = claim_at(self.store, self.name, revision)
            except KeyError:
                record_claim(self.store, claim)
            else:
                if any(retained[k] != v for k, v in claim.items()):
                    raise ValueError('Existing revision differs from this case')
            context.extend([original, report_id])
            output = {'state': 'complete', 'claim': claim, 'research': draft, 'comparison': review,
                      'independent': self.store.get_artifact(prefix + ':independent-account')['content']}
            if self.audit:
                key = prefix + ':audit'
                trace_key = key + ':trace'
                if str(revision) in traces:
                    trace = traces[str(revision)]
                    if self.task_row(key) and not self.has_artifact(trace_key):
                        raise ValueError('Supply a trace before the audit starts')
                    self.save(trace_key, {'trace': trace, 'scorecard': scorecard(trace)}, 'operator')
                if self.has_artifact(trace_key):
                    context.append(trace_key)
                audit = self.execute(Task(key, 'auditor', 'audit', AUDIT, tuple(context)))
                context.append(self.save(key + ':report', audit, key))
                output['audit'] = audit
        return output
