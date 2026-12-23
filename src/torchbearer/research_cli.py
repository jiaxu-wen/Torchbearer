"""Reconcile legacy runner receipts only. Start investigations with torchbearer init and the project MCP."""

import argparse
import json
from pathlib import Path

from .coordinator import Coordinator
from .research import validate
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
    runtime.reconcile(task_id, attempt=receipt['attempt'], evidence=receipt['evidence'], completed=receipt.get('completed'),
                      definitely_not_executed=receipt.get('definitely_not_executed') is True)
    return {'reconciled': task_id}


def main(argv):
    parser = argparse.ArgumentParser(prog='torchbearer research', description=__doc__)
    parser.add_argument('--state', required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--recover-stopped', action='store_true', help='Confirm all prior owners have stopped')
    action.add_argument('--receipt', help='Reconcile one held task from an operator receipt')
    args = parser.parse_args(argv)
    if not Path(args.state).is_file():
        parser.error('Select an existing legacy research database')
    store = Store(args.state)
    try:
        output = recover(store, args.receipt)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))
    finally:
        store.close()
    print(json.dumps(output, indent=2, ensure_ascii=False))
