"""CLI for a host-approved research plan and explicit recovery operations."""

import argparse
import json
from pathlib import Path

from .command_backend import CommandBackend
from .coordinator import Coordinator
from .inference import ChatBackend
from .knowledge import ReadOnlyKnowledge
from .research import Investigation, Waiting, validate
from .runtime import Runtime
from .store import Store


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def recover(store, receipt_path):
    # Receipt handling never dispatches a worker.
    if not store.db.execute("SELECT 1 FROM controls WHERE key='research_runner'").fetchone():
        raise ValueError('Select a research database')
    runtime = Runtime(Coordinator(store), None)
    if not receipt_path:
        return {'held': runtime.recover_interrupted(confirmed_stopped=True)}
    receipt = read(receipt_path)
    task_id = receipt['task']
    row = store.db.execute('SELECT spec FROM tasks WHERE id=? AND state=\'held\'', (task_id,)).fetchone()
    if not row:
        raise ValueError('Identify a held task')
    if 'completed' in receipt:
        validate(json.loads(row['spec'])['kind'], receipt['completed'])
    runtime.reconcile(task_id, evidence=receipt['evidence'], completed=receipt.get('completed'),
                      definitely_not_executed=receipt.get('definitely_not_executed') is True)
    return {'reconciled': task_id}


def main(argv):
    parser = argparse.ArgumentParser(prog='torchbearer research', description=__doc__)
    parser.add_argument('--state', required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--plan', help='Approved research question and sources (JSON)')
    action.add_argument('--recover-stopped', action='store_true', help='Confirm all prior owners have stopped')
    action.add_argument('--receipt', help='Reconcile one held task from an operator receipt')
    action.add_argument('--pause', help='Pause dispatch with a reason')
    action.add_argument('--resume', action='store_true', help='Allow dispatch again without launching work')
    parser.add_argument('--agents', help='Model identities (JSON)')
    parser.add_argument('--backend-config', help='Use trusted command workers instead of HTTP')
    parser.add_argument('--resource-config', help='Command backend with a trusted materials worker')
    parser.add_argument('--corpus', help='Local records in the knowledge service format')
    parser.add_argument('--scope', help='Explicit list of records approved for both research and blind verification')
    parser.add_argument('--guidance', help='Researcher instructions keyed by future round number')
    parser.add_argument('--audit-traces', help='Version-2 direction traces keyed by round number')
    parser.add_argument('--supplies', help='JSON object keyed by material request task ID')
    parser.add_argument('--rounds', type=int, default=1, help='Target revision count, including completed rounds')
    parser.add_argument('--max-steps', type=int, default=8, help='Dispatch budget for this invocation')
    args = parser.parse_args(argv)
    if args.pause is not None and not args.pause.strip():
        parser.error('Supply a pause reason')
    if args.plan and not args.agents:
        parser.error('--plan requires --agents')
    if not args.plan and not Path(args.state).is_file():
        parser.error('Select an existing project database')
    store = Store(args.state)
    try:
        if store.db.execute("SELECT 1 FROM controls WHERE key='host_project'").fetchone():
            parser.error('Resume this project with the project MCP in your host')
        if store.is_demo:
            parser.error('Research requires project state, not a demo database')
        if args.recover_stopped or args.receipt:
            output = recover(store, args.receipt)
        elif args.pause:
            Coordinator(store).guide(args.pause, pause=True)
            output = {'paused': True}
        elif args.resume:
            Coordinator(store).resume()
            output = {'paused': False}
        else:
            agents = read(args.agents)
            if not isinstance(agents, dict) or set(agents) - {'researcher', 'verifier', 'auditor'}:
                raise ValueError('Invalid role configuration')
            if args.backend_config:
                provider = CommandBackend.from_file(args.backend_config)
                if set(agents) - provider.commands.keys():
                    raise ValueError('Every configured role requires a command')
            else:
                provider = ChatBackend(agents)
            plan = read(args.plan)
            if not isinstance(plan, dict) or not isinstance(plan.get('sources', []), list):
                parser.error('Provide a plan object with an optional list of sources')
            if bool(args.corpus) != bool(args.scope):
                parser.error('Provide both --corpus and --scope')
            if args.corpus:
                allowed = read(args.scope)['allowed_record_ids']
                if not isinstance(allowed, list) or not all(isinstance(i, str) for i in allowed):
                    raise ValueError('Scope requires an array of record IDs')
                knowledge = ReadOnlyKnowledge(args.corpus, allowed)
                plan.setdefault('sources', []).extend(knowledge.read(key) for key in allowed)
            resources = CommandBackend.from_file(args.resource_config) if args.resource_config else None
            if resources and set(resources.commands) != {'materials'}:
                parser.error('Configure only the materials worker in --resource-config')
            if args.audit_traces and 'auditor' not in agents:
                parser.error('--audit-traces requires an auditor')
            inputs = [read(path) if path else {} for path in (args.supplies, args.guidance, args.audit_traces)]
            if not all(isinstance(data, dict) for data in inputs):
                parser.error('Supplies, guidance and traces require JSON objects')
            study = Investigation(store, plan, agents, provider, args.max_steps, resources)
            output = study.run(args.rounds, *inputs)
    except Waiting as wait:
        output = wait.args[0]
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))
    finally:
        store.close()
    print(json.dumps(output, indent=2, ensure_ascii=False))
    if output.get('state') in {'held', 'failed', 'running'}:
        raise SystemExit(1)
