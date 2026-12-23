"""Durable scientific handoffs. The host owns reasoning, execution and scheduling."""

from dataclasses import asdict
import json

from . import __version__, materials as supplies
from .contracts import Agent, ModelIdentity, Task
from .coordinator import Coordinator
from .graph import resolve_dependencies
from .memory import record_claim, check_references, trusted_premises
from .project_files import FILE_SCHEMA, FIELDS, file_ids, identifier, packet_materials
from .project_library import manuscript_basis
from .research import COMPARE, DERIVE, text, validate
from .store import canonical, now


SCHEMA = """
CREATE TABLE IF NOT EXISTS lines (
    id TEXT PRIMARY KEY, parent TEXT REFERENCES lines(id), question TEXT NOT NULL,
    constraints TEXT NOT NULL, state TEXT NOT NULL, decision TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS work (
    id TEXT PRIMARY KEY REFERENCES tasks(id), line TEXT NOT NULL REFERENCES lines(id),
    context_id TEXT, receipt TEXT);
CREATE TABLE IF NOT EXISTS findings (
    claim TEXT, revision INTEGER, line TEXT NOT NULL REFERENCES lines(id),
    source TEXT NOT NULL REFERENCES work(id), body TEXT NOT NULL, review TEXT UNIQUE REFERENCES cases(id),
    PRIMARY KEY(claim,revision));
CREATE TABLE IF NOT EXISTS notices (
    seq INTEGER PRIMARY KEY, line TEXT NOT NULL REFERENCES lines(id),
    kind TEXT NOT NULL, body TEXT NOT NULL, resolved_by TEXT REFERENCES work(id));
"""


def require(data, *fields):
    if not isinstance(data, dict) or not all(text(data.get(k)) for k in fields):
        raise ValueError('Supply nonempty text fields: ' + ', '.join(fields))


def accept(kind, result):
    if kind in ('comparison', 'blind_derivation', 'audit'):
        validate(kind, result)
    elif kind in FIELDS:
        require(result, *FIELDS[kind])
    else:
        raise ValueError('Unknown work kind')


class Project:
    def __init__(self, store):
        self.store, self.db = store, store.db
        self.coordinator = Coordinator(store)
        with store.transaction():
            if store.is_demo or self.db.execute("SELECT 1 FROM controls WHERE key='research_runner'").fetchone():
                raise ValueError('Choose a separate project database')
            if not self.db.execute("SELECT 1 FROM controls WHERE key='host_project'").fetchone():
                if any(self.db.execute(f'SELECT 1 FROM {table} LIMIT 1').fetchone()
                       for table in ('tasks', 'agents', 'artifacts', 'claims', 'cases')):
                    raise ValueError('Existing state belongs to a different workflow')
                self.db.execute("INSERT INTO controls VALUES('host_project','1')")
            for statement in (SCHEMA + FILE_SCHEMA + supplies.SCHEMA).split(';'):
                if statement.strip():
                    self.db.execute(statement)

    def line(self, key, active=False):
        row = self.db.execute('SELECT * FROM lines WHERE id=?', (key,)).fetchone()
        if not row or (active and row['state'] != 'active'):
            raise ValueError('Select an existing' + (' active' if active else '') + ' line')
        return dict(row)

    def work(self, key):
        row = self.db.execute('SELECT t.*,w.line,w.context_id,w.receipt FROM tasks t JOIN work w USING(id) WHERE id=?',
                              (key,)).fetchone()
        if not row:
            raise KeyError(key)
        return {**dict(row), 'spec': json.loads(row['spec']), 'result': json.loads(row['result'] or 'null')}

    def notice(self, line, kind, body):
        seq = self.db.execute('INSERT INTO notices(line,kind,body) VALUES(?,?,?)', (line, kind, canonical(body))).lastrowid
        self.store.event('line.' + kind, line=line, detail=body, notice=seq)
        return seq

    def start(self, line, question, constraints, parent=None):
        identifier(line)
        if not text(question) or not text(constraints):
            raise ValueError('Specify the scientific question and authorized resources/limits')
        if parent:
            base = self.line(parent, active=True)
            constraints = base['constraints'] + '\nBranch: ' + constraints
        self.db.execute("INSERT INTO lines VALUES(?,?,?,?,'active','Select the first discriminating step')",
                        (line, parent, question, constraints))
        self.store.event('line.started', line=line, parent=parent, question=question, constraints=constraints)
        return self.line(line)

    def decide(self, line, state, decision, constraints=None):
        old = self.line(line)
        if state not in ('active', 'paused', 'retired', 'completed') or not text(decision):
            raise ValueError('Provide a scientific decision for active, paused, retired or completed')
        if state == 'completed':
            if not self.db.execute("SELECT 1 FROM work JOIN tasks USING(id) WHERE line=? AND state='completed' AND json_extract(spec,'$.kind')='research'", (line,)).fetchone():
                raise ValueError('Retain a research response before completion')
            if any(ref['line'] == line for ref in self.stale()):
                raise ValueError('Reassess and revise findings with changed premises before completion')
        if state in ('retired', 'completed'):
            if self.db.execute("SELECT 1 FROM material_requests WHERE line=? AND state IN ('open','awaiting_user')", (line,)).fetchone():
                raise ValueError('Address outstanding requests or record why they are no longer needed')
            outstanding = self.db.execute("SELECT id FROM work JOIN tasks USING(id) WHERE line=? AND state NOT IN ('completed','cancelled')", (line,)).fetchall()
            if outstanding:
                raise ValueError('Resolve outstanding work first: ' + ', '.join(r[0] for r in outstanding))
            if state == 'completed' and self.db.execute('SELECT 1 FROM notices WHERE line=? AND resolved_by IS NULL', (line,)).fetchone():
                raise ValueError('Address outstanding feedback before completing this line')
        if constraints is not None and not text(constraints):
            raise ValueError('Record revised constraints from the operator')
        self.db.execute('UPDATE lines SET state=?,decision=?,constraints=? WHERE id=?',
                        (state, decision, constraints or old['constraints'], line))
        self.store.event('line.decision', line=line, state=state, decision=decision, constraints=constraints)
        return self.line(line)

    def register(self, who, role):
        require(who, 'id', 'provider', 'model', 'parameter_id')
        agent = Agent(identifier(who['id']), role, ModelIdentity(who['provider'], who['model'], who['parameter_id']))
        self.coordinator.register(agent)
        return agent

    def feedback(self, line, seq):
        row = self.db.execute('SELECT * FROM notices WHERE seq=? AND line=? AND resolved_by IS NULL',
                              (seq, line)).fetchone()
        if not row:
            raise ValueError('Unknown or resolved line feedback')
        body = json.loads(row['body'])
        refs = [body['artifact']] if 'artifact' in body else []
        if row['kind'] == 'recheck':
            refs = [f"claim:{body['id']}:{body['revision']}",
                    f"claim:{body['premise']}:{body['pinned']}",
                    f"claim:{body['premise']}:{body['current']}"]
        return {'seq': seq, 'kind': row['kind'], 'detail': body, 'materials': refs}

    def queue(self, line, job, kind, goal, worker, materials, after, fulfills=None, feedback=(),
              starting_conditions=None, initial_files=()):
        self.line(line, active=True)
        identifier(job)
        if job in ('claim', 'file', 'request'):
            raise ValueError('Use a job ID outside the reserved claim, file and request namespaces')
        if kind not in ('research', 'literature', 'compute', 'audit', 'manuscript') or not text(goal):
            raise ValueError('Specify the requested scientific work')
        if kind == 'manuscript':
            manuscript_basis(self, materials)
        agent = self.register(worker, 'auditor' if kind == 'audit' else 'researcher')
        if any(self.work(k)['state'] == 'cancelled' for k in after):
            raise ValueError('Replace cancelled prerequisites')
        if fulfills is not None and fulfills not in materials:
            materials = [*materials, fulfills]
        context = {}
        if starting_conditions is not None or initial_files:
            if kind != 'research':
                raise ValueError('Only research jobs establish shared starting conditions')
            require(starting_conditions, 'problem', 'definitions')
            assumptions = starting_conditions.get('assumptions')
            if (set(starting_conditions) != {'problem', 'definitions', 'assumptions'}
                    or not isinstance(assumptions, list) or not all(map(text, assumptions))
                    or len(set(assumptions)) != len(assumptions)):
                raise ValueError('Supply only problem, definitions and an array of distinct assumptions')
            # Pin the common inputs before the author runs. Other grants (including
            # prior results and feedback) can never enter this set by inheritance.
            shared = [job + ':start', *file_ids(self, initial_files)]
            self.store.put_artifact(shared[0], starting_conditions, visibility='restricted', origin=job)
            context['initial_materials'] = shared
            materials = list(dict.fromkeys([*shared, *materials]))
        if feedback:
            if kind != 'research' or len(set(feedback)) != len(feedback):
                raise ValueError('Select distinct feedback items for a research job')
            context['feedback'] = [self.feedback(line, seq) for seq in feedback]
            materials = list(dict.fromkeys([*materials, *(a for item in context['feedback'] for a in item['materials'])]))
        if fulfills is not None:
            context['fulfills'] = fulfills
        for artifact in materials:
            self.coordinator.share(artifact, [agent.id])
        task = Task(job, agent.id, kind, goal, tuple(materials), tuple(after), context=context)
        self.coordinator.submit(task)
        self.db.execute('INSERT INTO work(id,line) VALUES(?,?)', (job, line))
        if fulfills is not None:
            supplies.assign(self, fulfills, line, job, kind)
        return {'queued': job}

    def paused(self):
        return bool(self.db.execute("SELECT 1 FROM controls WHERE key='paused' AND value='true'").fetchone())

    def ready(self, work):
        return work['state'] == 'pending' and not self.paused() and self.line(work['line'])['state'] == 'active' and all(
            self.db.execute("SELECT 1 FROM tasks WHERE id=? AND state='completed'", (d,)).fetchone()
            for d in work['spec']['depends_on'])

    def take(self, job, context):
        w = self.work(job)
        if not text(context) or not self.ready(w):
            raise ValueError('Select ready work and a host context ID')
        task = Task(**w['spec'])
        if self.db.execute("SELECT 1 FROM work JOIN tasks USING(id) WHERE context_id=? AND state IN ('running','held')", (context,)).fetchone():
            raise ValueError('Finish or reconcile the active handoff in this context first')
        if task.kind == 'blind_derivation' and self.db.execute('SELECT 1 FROM work WHERE context_id=?', (context,)).fetchone():
            raise ValueError('Independent derivation requires a fresh isolated context')
        if task.kind == 'comparison':
            if context != w['context_id']:
                raise ValueError('Continue the frozen verifier context')
        elif self.db.execute("SELECT 1 FROM work JOIN tasks USING(id) WHERE context_id=? AND json_extract(spec,'$.case_id') IS NOT NULL", (context,)).fetchone():
            raise ValueError('Verifier contexts are reserved for their assigned case')
        if task.kind == 'manuscript':
            manuscript_basis(self, task.artifact_ids)
        materials = self.coordinator.materials(task)
        # A completed dependency authorizes its response, never its entire input scope.
        for prior in task.depends_on:
            aid = prior + ':result'
            self.coordinator.share(aid, [task.agent_id])
            if aid not in task.artifact_ids:
                materials.append(self.store.get_artifact(aid))
        attempt = w['attempts'] + 1
        self.db.execute("UPDATE tasks SET state='running',attempts=?,updated_at=? WHERE id=?", (attempt, now(), job))
        self.db.execute('UPDATE work SET context_id=?,receipt=NULL WHERE id=?', (context, job))
        self.store.event('work.reserved', job=job, attempt=attempt, context=context, software_version=__version__)
        packet = {'goal': task.goal, 'materials': packet_materials(self, materials, task.kind == 'blind_derivation')}
        if not task.case_id:
            line = self.line(w['line'])
            packet.update(task.context)
            packet.update(question=line['question'], constraints=line['constraints'], decision=line['decision'],
                          material_ids=[m['id'] for m in materials])
        self.store.put_artifact(f'{job}:dispatch:{attempt}', packet, visibility='restricted', origin=job)
        return {'job': job, 'attempt': attempt, 'worker': asdict(self.coordinator.agent(task.agent_id)), 'packet': packet}

    def receive(self, job, attempt, context, receipt, status, result=None, resolves=(), files=()):
        w = self.work(job)
        if (not text(receipt) or w['state'] not in ('running', 'held') or w['attempts'] != attempt
                or not text(context) or context != w['context_id']):
            raise ValueError('Match the active job, host context and attempt with a receipt')
        task = Task(**w['spec'])
        if status == 'completed':
            accept(task.kind, result)
            for aid in file_ids(self, files):
                self.db.execute('INSERT INTO work_files VALUES(?,?)', (job, aid))
            self.store.put_artifact(job + ':result', result, visibility='restricted', origin=job)
        elif status == 'not_executed':
            status = 'pending' if attempt < task.max_attempts else 'failed'
            if task.kind == 'blind_derivation':
                self.db.execute('UPDATE work SET context_id=NULL WHERE id=?', (job,))
        elif status not in ('running', 'held', 'failed'):
            raise ValueError('Use running, held, failed, completed or confirmed not_executed')
        if status != 'completed' and (result is not None or resolves or files):
            raise ValueError('Only completed work delivers a result or resolves feedback')
        self.db.execute('UPDATE tasks SET state=?,result=?,updated_at=? WHERE id=?',
                        (status, canonical(result) if result is not None else None, now(), job))
        self.db.execute('UPDATE work SET receipt=? WHERE id=?', (receipt, job))
        self.store.event('work.receipt', job=job, attempt=attempt, context=context, receipt=receipt, state=status,
                         software_version=__version__)
        response = {'job': job, 'state': status}
        if status != 'completed':
            return response
        response['artifact'] = job + ':result'
        if task.kind == 'research' and 'material_requests' in result:
            response['requests'] = supplies.register(self, w['line'], job, result['material_requests'])
        if task.kind in ('compute', 'literature'):
            delivery = supplies.finish(self, job)
            if delivery:
                response['delivery'] = delivery
        if resolves and task.kind != 'research':
            raise ValueError('Route feedback to a research response')
        for seq in resolves:
            item = self.feedback(w['line'], seq)
            supplied = set(task.artifact_ids) | {dep + ':result' for dep in task.depends_on}
            if not set(item['materials']).issubset(supplied) or (
                    not item['materials'] and item not in task.context.get('feedback', [])):
                raise ValueError('Deliver the feedback to the research task before acknowledging it')
            if self.db.execute('UPDATE notices SET resolved_by=? WHERE seq=? AND line=? AND resolved_by IS NULL',
                               (job, seq, w['line'])).rowcount != 1:
                raise ValueError('Unknown or resolved line feedback')
        if task.kind == 'blind_derivation':
            self.coordinator.freeze(task.case_id, job)
            key = task.case_id + ':compare'
            target = self.db.execute('SELECT body FROM findings WHERE review=?', (task.case_id,)).fetchone()
            released = [aid for aid in json.loads(target[0])['evidence_ids'] if aid.startswith('file:')
                        and self.db.execute('SELECT 1 FROM retained_files WHERE artifact=?', (aid,)).fetchone()]
            self.coordinator.comparison_task(task.case_id, key, goal=COMPARE, released_ids=released)
            self.db.execute('INSERT INTO work(id,line,context_id) VALUES(?,?,?)', (key, w['line'], context))
            response['comparison'] = key
        elif task.kind == 'comparison':
            self.coordinator.close_comparison(task.case_id, job)
            row = self.db.execute('SELECT body FROM findings WHERE review=?', (task.case_id,)).fetchone()
            claim = json.loads(row[0])
            claim['outcome'] = result['verdict']
            if claim['outcome'] == 'counterexample':
                claim.update(outcome='failed_attempt', failure_reason=result['reasons'])
            self.retain(claim)
            response['claim'] = claim
            self.notice(w['line'], 'comparison', {'artifact': response['artifact'], 'next_action': result['next_action']})
        elif task.kind == 'audit':
            self.notice(w['line'], 'direction', {'artifact': response['artifact'], 'recommendation': result['recommendation']})
        return response

    def cancel(self, job, reason):
        row = self.work(job)
        if not text(reason) or row['state'] not in ('pending', 'failed'):
            raise ValueError('Only pending or terminally failed work can be withdrawn')
        case = row['spec']['case_id']
        if case:
            self.db.execute("UPDATE cases SET state='withdrawn' WHERE id=?", (case,))
            finding = json.loads(self.db.execute('SELECT body FROM findings WHERE review=?', (case,)).fetchone()[0])
            finding['verification']['agent'] = None
            finding['outcome'] = 'unresolved'
            self.retain(finding)
            self.notice(row['line'], 'withdrawn', {'case': case, 'reason': reason})
        self.db.execute("UPDATE tasks SET state='cancelled',updated_at=? WHERE id=?", (now(), job))
        supplies.unassign(self, job, reason)
        self.store.event('work.cancelled', job=job, reason=reason)
        return {'cancelled': job}

    def finding(self, source, claim_id, revision, statement, assumptions, topics, premises,
                evidence, outcome, failure_reason, verifier, domain_of_validity, background=()):
        w = self.work(source)
        self.line(w['line'], active=True)
        if w['spec']['kind'] != 'research' or w['state'] != 'completed':
            raise ValueError('Select the completed research task containing the argument')
        identifier(claim_id)
        prior = self.db.execute('SELECT line, MAX(revision) AS rev FROM findings WHERE claim=?', (claim_id,)).fetchone()
        if prior['rev'] and prior['line'] != w['line']:
            raise ValueError('Revise the claim on its originating line or create a dependent claim')
        latest = self.db.execute('SELECT MAX(revision) FROM claims WHERE id=?', (claim_id,)).fetchone()[0] or 0
        if revision != latest + 1 or (prior['rev'] or 0) != latest:
            raise ValueError('Use the next revision and finish any open verification first')
        if not text(domain_of_validity):
            raise ValueError('State the domain of validity for this revision')
        if not text(statement) or not topics or any(not text(v) for v in topics + assumptions):
            raise ValueError('Supply the statement, assumptions and at least one topic')
        if len(set(topics)) != len(topics) or len(set(assumptions)) != len(assumptions):
            raise ValueError('Use distinct topics and assumptions')
        if any(not isinstance(p, dict) or p.get('id') == claim_id for p in premises):
            raise ValueError('Pin other claims by ID and revision')
        dependencies = resolve_dependencies(self.store, premises)
        pins = {f"claim:{d['id']}:{d['revision']}" for d in dependencies}
        received = {a for a in w['spec']['artifact_ids'] if a.startswith('claim:')
                    or (a.startswith('shared:') and '/claim:' in a)}
        if set(background) - received or set(background) & pins or received - pins - set(background):
            raise ValueError('Classify each received claim as a pinned premise or background only')
        if any(c['id'] == claim_id for c in trusted_premises(self.store, dependencies)):
            raise ValueError('A premise would be invalidated by this revision')
        original = source + ':result'
        initial = w['spec']['context'].get('initial_materials', [])
        evidence_ids = list(dict.fromkeys([original, *initial, *evidence]))
        for aid in evidence_ids:
            self.store.get_artifact(aid)
        case = f'check:{claim_id}:{revision}' if verifier is not None else None
        claim = {'id': claim_id, 'revision': revision, 'statement': statement, 'assumptions': assumptions,
                 'domain_of_validity': domain_of_validity, 'software_version': __version__,
                 'topic_ids': topics, 'depends_on': dependencies, 'evidence_ids': evidence_ids,
                 'outcome': outcome, 'verification': {'agent': case, 'human': None}}
        if background:
            claim['background'] = sorted(set(background))
        check_references(claim, dependencies)
        if case:
            if outcome != 'unresolved' or failure_reason:
                raise ValueError('Submit an unresolved verification target')
            if not initial:
                raise ValueError('First dispatch research with shared starting_conditions; no retrospective briefs')
            start = self.store.get_artifact(initial[0])['content']
            if set(start['assumptions']) != set(assumptions):
                raise ValueError('Changed assumptions require a new research assignment with revised starting conditions')
            agent = self.register(verifier, 'verifier')
            researcher = self.coordinator.agent(w['spec']['agent_id'])
            if self.db.execute('SELECT 1 FROM cases WHERE verifier=?', (agent.id,)).fetchone():
                raise ValueError('Assign a fresh verifier ID for each check')
            argument = case + ':argument'
            self.store.put_artifact(argument, {
                'statement': statement, 'assumptions': assumptions, 'premises': dependencies,
                'domain_of_validity': domain_of_validity, 'argument': w['result']['argument'],
                'research_report': w['result'], 'background_only': list(background),
                'evidence': [self.store.get_artifact(key)['content'] for key in evidence_ids[1:]],
            }, visibility='restricted', origin=source)
            self.coordinator.begin_verification(case, researcher.id, agent.id, initial, argument, target_claim=claim)
            job = case + ':derive'
            self.coordinator.submit(Task(job, agent.id, 'blind_derivation', DERIVE, tuple(initial), case_id=case))
            self.db.execute('INSERT INTO work(id,line) VALUES(?,?)', (job, w['line']))
        else:
            if outcome not in ('unresolved', 'conditional', 'failed_attempt', 'counterexample'):
                raise ValueError('Use a provisional or negative outcome, or assign a verifier')
            if outcome == 'failed_attempt':
                if not text(failure_reason):
                    raise ValueError('Explain the obstruction')
                claim['failure_reason'] = failure_reason
        self.db.execute('INSERT INTO findings VALUES(?,?,?,?,?,?)',
                        (claim_id, revision, w['line'], source, canonical(claim), case))
        if not case:
            self.retain(claim)
        return {'claim': claim, 'derivation': case + ':derive' if case else None}

    def retain(self, claim):
        record_claim(self.store, claim)
        self.db.execute('UPDATE findings SET body=? WHERE claim=? AND revision=?',
                        (canonical(claim), claim['id'], claim['revision']))
        self.store.put_artifact(f"claim:{claim['id']}:{claim['revision']}", claim,
                                visibility='restricted', origin='scientific-memory')
        # Re-evaluate direct and transitive consumers, including historical
        # pins used after a newer revision had already arrived.
        for ref in self.stale():
            line = ref.pop('line')
            if not self.db.execute("SELECT 1 FROM notices WHERE line=? AND kind='recheck' AND body=?",
                                   (line, canonical(ref))).fetchone():
                self.notice(line, 'recheck', ref)
                self.db.execute("UPDATE lines SET state='paused' WHERE id=? AND state='completed'", (line,))

    def stale(self):
        rows = self.db.execute('''WITH RECURSIVE
          latest AS (SELECT id,MAX(revision) rev FROM claims GROUP BY id),
          links AS (SELECT c.id,c.revision,json_extract(d.value,'$.id') premise,
                    json_extract(d.value,'$.revision') pinned FROM claims c,
                    json_each(c.body,'$.resolved_dependencies') d),
          affected(id,revision,premise,pinned,current) AS (
            SELECT k.id,k.revision,k.premise,k.pinned,l.rev FROM links k
            JOIN latest l ON l.id=k.premise WHERE k.pinned<>l.rev
            UNION
            SELECT k.id,k.revision,a.premise,a.pinned,a.current FROM links k
            JOIN affected a ON k.premise=a.id AND k.pinned=a.revision)
          SELECT f.line,a.* FROM affected a JOIN latest l ON a.id=l.id AND a.revision=l.rev
          JOIN findings f ON f.claim=a.id AND f.revision=a.revision''')
        return [dict(row) for row in rows]

    def checkpoints(self, line):
        """Last scientific state and recent completed work, ordered by receipt, not dispatch."""
        rows = self.db.execute('''WITH ranked AS (
            SELECT w.line,t.id,t.updated_at,json_extract(t.spec,'$.kind') kind,
                   row_number() OVER (PARTITION BY w.line,json_extract(t.spec,'$.kind')
                                      ORDER BY t.updated_at DESC,t.rowid DESC) position
            FROM tasks t JOIN work w USING(id)
            WHERE t.state='completed' AND (? IS NULL OR w.line=?))
            SELECT r.line,r.id,r.kind,r.updated_at,
                CASE WHEN r.kind='research' THEN t.result END research
            FROM ranked r JOIN tasks t ON t.id=r.id WHERE r.position=1''', (line, line))
        summaries = {}
        for row in rows:
            item = {'artifact': row['id'] + ':result', 'received': row['updated_at']}
            if row['research']:
                result = json.loads(row['research'])
                for key in ('understanding', 'alternatives', 'next_action'):
                    item[key] = result[key][:1000]
            summaries.setdefault(row['line'], {})[row['kind']] = item
        return summaries

    def status(self, line=None, compact=False):
        if line is not None:
            self.line(line)
        lines = [dict(r) for r in self.db.execute('SELECT * FROM lines WHERE ? IS NULL OR id=?', (line, line))]
        jobs = []
        changes = self.stale()
        stale = {(r['id'], r['revision']) for r in changes}
        rows = self.db.execute('''SELECT t.id,t.state,t.spec,t.attempts,t.updated_at,w.context_id,w.receipt,w.line
            FROM work w JOIN tasks t USING(id) WHERE (? IS NULL OR w.line=?)
            AND (?=0 OR t.state NOT IN ('completed','cancelled')) ORDER BY w.rowid''', (line, line, compact))
        for row in rows:
            entry = dict(row)
            spec = json.loads(entry.pop('spec'))
            entry.update({k: spec[k] for k in ('kind', 'goal', 'agent_id', 'depends_on')})
            if spec.get('context'):
                entry['fulfills'] = spec['context'].get('fulfills')
                entry['feedback'] = [item['seq'] for item in spec['context'].get('feedback', [])]
            entry['ready'] = self.ready({'state': row['state'], 'line': row['line'], 'spec': spec})
            if spec['kind'] == 'manuscript' and row['state'] != 'cancelled':
                try:
                    entry['claim_artifacts'] = list(manuscript_basis(self, spec['artifact_ids'], stale))
                except ValueError as exc:
                    entry.update(ready=False, revision_issue=str(exc))
            if row['state'] == 'pending' and not entry['ready']:
                entry['waiting_on'] = {d: s for d in spec['depends_on']
                                       if (s := self.db.execute('SELECT state FROM tasks WHERE id=?', (d,)).fetchone()[0]) != 'completed'}
            jobs.append(entry)
        notices = [{**dict(r), 'body': json.loads(r['body'])} for r in self.db.execute(
            'SELECT * FROM notices WHERE resolved_by IS NULL AND (? IS NULL OR line=?)', (line, line))]
        paused = self.paused()
        guide = self.db.execute("SELECT time,body FROM events WHERE kind='human.guidance' ORDER BY seq DESC LIMIT 1").fetchone() if paused else None
        return {'paused': paused,
                'latest_guidance': {'time': guide['time'], **json.loads(guide['body'])} if guide else None,
                'material_requests': supplies.requests(self, line, active_only=compact),
                'lines': lines, 'jobs': jobs, 'feedback': notices, 'checkpoints': self.checkpoints(line),
                'stale_dependencies': [r for r in changes if not line or r['line'] == line]}

    def history(self, line, before, limit):
        """Read past line decisions, dispatches and actual receipt history without other lines' data."""
        self.line(line)
        if not 1 <= limit <= 100:
            raise ValueError('Use a page of 1 to 100 events')
        rows = self.db.execute('''SELECT e.seq,e.time,e.kind,e.body FROM events e
            LEFT JOIN work w ON w.id=coalesce(json_extract(e.body,'$.job'),json_extract(e.body,'$.task_id'))
            LEFT JOIN findings v ON e.kind LIKE 'verification.%' AND v.review=json_extract(e.body,'$.case_id')
            LEFT JOIN findings m ON e.kind='memory.revision' AND m.claim=json_extract(e.body,'$.claim_id')
                AND m.revision=json_extract(e.body,'$.revision')
            WHERE (? IS NULL OR e.seq<?) AND coalesce(json_extract(e.body,'$.line'), w.line, v.line, m.line)=?
            ORDER BY e.seq DESC LIMIT ?''', (before, before, line, limit + 1)).fetchall()
        events = [{**dict(r), 'body': json.loads(r['body'])} for r in rows[:limit]]
        return {'events': events, 'next_before': events[-1]['seq'] if len(rows) > limit else None}
