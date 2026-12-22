"""Project-local retrieval and private research handover bundles."""

import json
from pathlib import Path
import re
import tempfile
import zipfile

from .graph import claim_at
from .project import identifier
from .store import now


def search(project, query, limit):
    if not 1 <= limit <= 50:
        raise ValueError('Choose a limit between 1 and 50')
    terms = set(re.findall(r'\w+', query.casefold()))
    stale = {(v['id'], v['revision']) for v in project.stale()}
    matches = []
    rows = project.db.execute('''SELECT a.id,a.body,w.line,json_extract(t.spec,'$.kind') kind
        FROM artifacts a LEFT JOIN work w ON w.id=a.origin LEFT JOIN tasks t ON t.id=w.id
        WHERE a.id LIKE 'claim:%' OR (a.id LIKE '%:result' AND t.state='completed'
        AND json_extract(t.spec,'$.kind') IN ('literature','compute','research','manuscript'))
        ORDER BY a.rowid DESC''')
    for row in rows:
        body = json.loads(row['body'])
        is_claim = row['id'].startswith('claim:')
        match = {'artifact': row['id'], 'kind': 'claim' if is_claim else row['kind'], 'line': row['line']}
        if is_claim:
            cid, rev = body['id'], body['revision']
            if claim_at(project.store, cid)['revision'] != rev:
                continue
            match.update(id=cid, revision=rev, outcome=body['outcome'], needs_recheck=(cid, rev) in stale,
                         line=project.db.execute('SELECT line FROM findings WHERE claim=? AND revision=?', (cid, rev)).fetchone()[0])
        summary = next((body[key] for key in ('statement', 'title', 'interpretation', 'understanding') if body.get(key)), '')
        summary = str(summary)
        match['summary'] = summary[:500]
        content = row['body'].casefold()
        score = sum((term in content) + 2 * (term in summary.casefold()) for term in terms)
        if not terms or score:
            matches.append((score, match))
    return [m for _, m in sorted(matches, key=lambda pair: -pair[0])[:limit]]


def private_dir(root, name):
    directory = root / '.torchbearer' / name
    if directory.is_symlink() or directory.parent.is_symlink():
        raise ValueError('Use a private project directory, not a symbolic link')
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    return directory


def bundle(project, root, line, manuscript, files):
    identifier(line)
    status = project.status(line)
    if manuscript:
        w = project.work(manuscript)
        if w['line'] != line or w['state'] != 'completed' or w['spec']['kind'] != 'manuscript':
            raise ValueError('Select a completed manuscript task from this line')
    else:
        w = None
    records, artifacts, reviews, receipts = {}, {}, {}, {}
    pending = [(r[0], r[1]) for r in project.db.execute('''SELECT f.claim,f.revision FROM findings f
        JOIN claims c ON c.id=f.claim AND c.revision=f.revision WHERE f.line=?''', (line,))]
    todo = [j['id'] + ':result' for j in status['jobs'] if j['state'] == 'completed']
    while pending or todo:
        if pending:
            cid, rev = pending.pop()
            aid = f'claim:{cid}:{rev}'
            if aid in records:
                continue
            claim = records[aid] = claim_at(project.store, cid, rev)
            pending.extend((d['id'], d['revision']) for d in claim['resolved_dependencies'])
            todo.extend(claim['evidence_ids'])
            case = claim['verification']['agent']
            if case:
                review = project.db.execute('SELECT * FROM cases WHERE id=?', (case,)).fetchone()
                reviews[case] = {'researcher': review['researcher'], 'verifier': review['verifier'],
                                 'comparison': json.loads(review['comparison']), 'original': review['original'],
                                 'account': review['frozen_artifact'], 'brief': json.loads(review['brief'])}
                todo.extend([review['original'], review['frozen_artifact'], *json.loads(review['brief']),
                             review['comparison_task'] + ':result'])
            continue
        aid = todo.pop()
        if aid in artifacts:
            continue
        item = artifacts[aid] = project.store.get_artifact(aid)
        if aid.startswith('claim:'):
            pending.append((item['content']['id'], item['content']['revision']))
        job = item['origin']
        if job not in receipts and project.db.execute('SELECT 1 FROM work WHERE id=?', (job,)).fetchone():
            source = project.work(job)
            receipts[job] = {k: source[k] for k in ('line', 'spec', 'attempts', 'receipt', 'updated_at')}
            receipts[job]['agent'] = json.loads(project.db.execute('SELECT spec FROM agents WHERE id=?',
                                                    (source['spec']['agent_id'],)).fetchone()[0])
            todo.extend(source['spec']['artifact_ids'])
            todo.extend(dep + ':result' for dep in source['spec']['depends_on'])
    package = {'created_at': now(), 'status': status, 'claims': records, 'evidence': artifacts,
               'verification': reviews, 'work': receipts, 'files': files,
               'feedback_history': [dict(r) for r in project.db.execute('SELECT * FROM notices WHERE line=?', (line,))]}
    output = private_dir(root, 'deliveries')
    inbox = private_dir(root, 'inbox') / line
    if inbox.is_symlink():
        raise ValueError('Use a real inbox directory')
    inputs = {}
    for name in files:
        path = Path(name)
        if (not name or path.is_absolute() or '\\' in name or ':' in name or '..' in path.parts
                or path.as_posix() != name or any(part.startswith('.') for part in path.parts)):
            raise ValueError('Use explicit relative filenames below the line inbox')
        src = inbox / path
        if not src.is_file() or src.resolve() != src or src.stat().st_nlink != 1:
            raise ValueError('Only regular, unlinked line attachments are accepted: ' + name)
        inputs[name] = src
    with tempfile.NamedTemporaryFile(dir=output, prefix=line + '-', suffix='.tmp', delete=False) as temp:
        target = Path(temp.name)
    try:
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('research.json', json.dumps(package, ensure_ascii=False, indent=2))
            z.writestr('README.md', '# ' + status['lines'][0]['question'] + '\n\n' +
                       status['lines'][0]['decision'] + '\n\nPrivate working archive. See research.json for exact '
                       'versions, receipts, open work, feedback, failures and independent comparisons.\n')
            if w:
                z.writestr('manuscript.md', w['result']['manuscript'])
                z.writestr('reproduction.md', w['result']['reproduction'])
            for name, src in inputs.items():
                z.write(src, 'attachments/' + name)
        final = target.with_suffix('.zip')
        target.replace(final)
    finally:
        target.unlink(missing_ok=True)
    return {'private_archive': str(final.relative_to(root)), 'claims': len(records), 'files': list(inputs),
            'pending_feedback': status['feedback'], 'stale_dependencies': status['stale_dependencies']}
