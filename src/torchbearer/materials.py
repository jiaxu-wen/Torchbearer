"""Researcher requests, host acquisition, explicit reuse and delivery receipts."""

import json

from .project_files import identifier
from .research import text


SCHEMA = '''
CREATE TABLE IF NOT EXISTS material_requests (
    id TEXT PRIMARY KEY REFERENCES artifacts(id), line TEXT NOT NULL REFERENCES lines(id),
    requester TEXT NOT NULL REFERENCES work(id), kind TEXT NOT NULL, state TEXT NOT NULL,
    supplier TEXT REFERENCES work(id), reason TEXT, notice INTEGER UNIQUE REFERENCES notices(seq));
CREATE UNIQUE INDEX IF NOT EXISTS one_assignment ON material_requests(supplier) WHERE state='assigned';
'''

FIELDS = {
    'main': ('title', 'source_id', 'locator'),
    'supplementary': ('title', 'source_id', 'parent_id', 'locator'),
    'compute': ('inputs', 'observable', 'checks', 'resources'),
}


def requests(project, line, active_only=False):
    rows = project.db.execute('''SELECT r.*,a.body,n.resolved_by FROM material_requests r
        JOIN artifacts a ON a.id=r.id LEFT JOIN notices n ON n.seq=r.notice
        WHERE (? IS NULL OR r.line=?) AND (?=0 OR (r.state<>'withdrawn' AND n.resolved_by IS NULL))
        ORDER BY r.rowid''', (line, line, active_only))
    return [{**dict(row), 'body': json.loads(row['body']),
             'state': 'acknowledged' if row['resolved_by'] else row['state']} for row in rows]


def register(project, line, job, items):
    if not isinstance(items, list):
        raise ValueError('Supply material_requests as a list')
    opened = []
    for item in items:
        if not isinstance(item, dict) or not text(item.get('kind')) or item['kind'] not in FIELDS:
            raise ValueError('Request main, supplementary or compute material')
        kind = item['kind']
        required = ('purpose', *FIELDS[kind])
        if not all(text(item.get(field)) for field in required):
            raise ValueError(f'{kind} requires: ' + ', '.join(required))
        if 'version' in item and not text(item['version']):
            raise ValueError('Provide a nonempty version or omit it')
        key = f"request:{job}:{identifier(item.get('id'))}"
        if key in opened:
            raise ValueError('Use a distinct request ID within each research response')
        project.store.put_artifact(key, item, visibility='restricted', origin=job)
        project.db.execute("INSERT INTO material_requests(id,line,requester,kind,state) VALUES(?,?,?,?,'open')",
                           (key, line, job, kind))
        project.store.event('material.requested', line=line, job=job, request=key)
        opened.append(key)
    return opened


def available(project, key):
    row = project.db.execute('SELECT * FROM material_requests WHERE id=?', (key,)).fetchone()
    if not row or row['state'] not in ('open', 'awaiting_user'):
        raise ValueError('Select an open request; reconcile or withdraw any assigned acquisition first')
    return row


def worker_kind(row):
    return 'compute' if row['kind'] == 'compute' else 'literature'


def assign(project, key, line, job, kind):
    row = available(project, key)
    if row['line'] != line or worker_kind(row) != kind:
        raise ValueError('The acquisition must match the request line and material type')
    project.db.execute("UPDATE material_requests SET state='assigned',supplier=?,reason=NULL WHERE id=?", (job, key))
    project.store.event('material.assigned', line=line, job=job, request=key)


def unassign(project, job, reason):
    row = project.db.execute("SELECT * FROM material_requests WHERE supplier=? AND state='assigned'", (job,)).fetchone()
    if row:
        project.db.execute("UPDATE material_requests SET state='open',supplier=NULL,reason=? WHERE id=?", (reason, row['id']))
        project.store.event('material.reopened', line=row['line'], job=job, request=row['id'], reason=reason)


def deliver(project, row, supplier, reason):
    key, line = row['id'], row['line']
    work = project.work(supplier)
    if work['state'] != 'completed' or work['spec']['kind'] != worker_kind(row):
        raise ValueError('Supply a completed acquisition of the requested kind')
    details = project.store.get_artifact(key)['content']
    result = work['result']
    if row['kind'] == 'compute':
        fields = ('observable', 'inputs')
    elif row['kind'] == 'supplementary':
        fields = ('source_id', 'parent_id', 'version')
    else:
        fields = ('source_id', 'version')
    for field in fields:
        if field in details and details[field] != result.get(field):
            raise ValueError(f'Acquisition must match the requested {field}')
    if row['kind'] == 'main' and result.get('parent_id'):
        raise ValueError('A supplement cannot fulfill a main-text request')
    artifact = supplier + ':result'
    seq = project.notice(line, 'material', {'request': key, 'artifact': artifact,
                                            'purpose': details['purpose'], 'reason': reason})
    project.db.execute("UPDATE material_requests SET state='delivered',supplier=?,reason=?,notice=? WHERE id=?",
                       (supplier, reason, seq, key))
    project.store.event('material.delivered', line=line, request=key, supplier=supplier, notice=seq, reason=reason)
    return {'request': key, 'artifact': artifact, 'feedback': seq}


def finish(project, job):
    row = project.db.execute("SELECT * FROM material_requests WHERE supplier=? AND state='assigned'", (job,)).fetchone()
    if row:
        return deliver(project, row, job, 'Assigned acquisition completed')


def decide(project, request, action, reason, supplier):
    row = available(project, request)
    if not text(reason):
        raise ValueError('Record the acquisition evidence or scientific reason')
    if action == 'reuse' and supplier:
        return deliver(project, row, supplier, reason)
    if action not in ('awaiting_user', 'withdrawn') or supplier is not None:
        raise ValueError('Choose reuse with a completed supplier job, awaiting_user, or withdrawn')
    project.db.execute('UPDATE material_requests SET state=?,reason=? WHERE id=?', (action, reason, request))
    project.store.event('material.' + action, line=row['line'], request=request, reason=reason)
    return {'request': request, 'state': action}
