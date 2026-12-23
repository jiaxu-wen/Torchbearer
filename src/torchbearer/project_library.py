"""Project-local retrieval and private research handover bundles."""

import json
from pathlib import Path
import re
import tempfile
import zipfile

from .graph import ScientificMemoryGraph, claim_at
from .knowledge import source_identity
from .memory import trusted_premises
from .project_files import identifier, inbox_file, private_dir, write_file
from .store import now


def search(project, query, limit, topics=()):
    if not 1 <= limit <= 50:
        raise ValueError('Choose a limit between 1 and 50')
    terms = set(re.findall(r'\w+', query.casefold()))
    stale = {(v['id'], v['revision']) for v in project.stale()}
    matches = []
    rows = project.db.execute('''WITH latest AS (SELECT id,MAX(revision) rev FROM claims GROUP BY id),
        entries(aid,line,kind) AS (
            SELECT 'claim:' || f.claim || ':' || f.revision, f.line, 'claim' FROM findings f
            JOIN latest l ON l.id=f.claim AND l.rev=f.revision
            UNION ALL SELECT artifact,line,'file' FROM retained_files
            UNION ALL SELECT w.id || ':result',w.line,json_extract(t.spec,'$.kind') FROM work w
            JOIN tasks t ON t.id=w.id WHERE t.state='completed'
                AND json_extract(t.spec,'$.kind') IN ('literature','compute','research','manuscript'))
        SELECT a.id,a.body,e.line,e.kind FROM entries e JOIN artifacts a ON a.id=e.aid
        ORDER BY a.rowid DESC''')
    for row in rows:
        body = json.loads(row['body'])
        if topics and (row['kind'] != 'claim' or not set(topics).issubset(body['topic_ids'])):
            continue
        match = {'artifact': row['id'], 'kind': row['kind'], 'line': row['line']}
        if row['kind'] == 'claim':
            cid, rev = body['id'], body['revision']
            match.update(id=cid, revision=rev, outcome=body['outcome'], needs_recheck=(cid, rev) in stale,
                         topics=body['topic_ids'], verification=body['verification']['agent'])
        elif row['kind'] == 'literature':
            match.update(source_id=source_identity(body['source_id']), version=body['version'])
        summary = next((body[key] for key in ('statement', 'title', 'interpretation', 'understanding', 'filename') if body.get(key)), '')
        summary = str(summary)
        match['summary'] = summary[:500]
        content = (row['id'] + ' ' + row['body']).casefold()
        score = sum((term in content) + 2 * (term in summary.casefold()) for term in terms)
        if not terms or score:
            matches.append((score, match))
    results = [m for _, m in sorted(matches, key=lambda pair: -pair[0])[:limit]]
    for match in results:
        if match['kind'] == 'claim':
            try:
                trusted_premises(project.store, [match])
                match['usable_as_premise'] = True
            except (ValueError, KeyError):
                match['usable_as_premise'] = False
    return results


def contribution_card(project, source_id, library=None, include_shared=False):
    """Project a single living card from immutable readings and exact claim references."""
    aliases = library.aliases() if library else {}
    def identity(value):
        key = source_identity(value)
        return aliases.get(key, key)
    key = identity(source_id)
    readings = {}
    for row in project.db.execute("""SELECT w.id,w.line,t.result FROM work w JOIN tasks t USING(id)
            WHERE t.state='completed' AND json_extract(t.spec,'$.kind')='literature' ORDER BY w.rowid"""):
        result = json.loads(row['result'])
        if identity(result['source_id']) == key:
            aid = row['id'] + ':result'
            readings[aid] = {'artifact': aid, 'line': row['line'], 'reading': result, 'claims': []}
    if include_shared and library and library.config.exists():
        for row in library.records():
            if row['kind'] == 'literature' and identity(row['source_id']) == key:
                aid = 'shared:' + row['id']
                readings[aid] = {'shared_id': row['id'], 'reading': row['content'], 'claims': []}
                project.store.event('library.card', source_id=key, revision=row['revision'], record_id=row['id'])
    if not readings:
        raise ValueError('No completed readings for this paper')
    for row in project.db.execute("""SELECT c.id,c.revision,e.value AS artifact
            FROM claims c, json_each(c.body,'$.evidence_ids') e
            WHERE e.value IN (SELECT value FROM json_each(?)) ORDER BY c.id,c.revision""",
            (json.dumps(list(readings)),)):
        readings[row['artifact']]['claims'].append({'id': row['id'], 'revision': row['revision']})
    return {'source_id': key, 'readings': list(readings.values())}


def topics(project, query, limit, offset):
    if not 1 <= limit <= 100 or offset < 0:
        raise ValueError('Use a page of 1 to 100 topics at a nonnegative offset')
    rows = project.db.execute('''WITH latest AS (SELECT id, MAX(revision) revision FROM claims GROUP BY id)
        SELECT t.value topic, COUNT(*) claims, COUNT(DISTINCT f.line) lines FROM claims c
        JOIN latest l USING(id,revision) JOIN findings f ON f.claim=c.id AND f.revision=c.revision,
        json_each(c.body,'$.topic_ids') t WHERE instr(lower(t.value), lower(?))>0
        GROUP BY t.value ORDER BY t.value LIMIT ? OFFSET ?''', (query, limit + 1, offset)).fetchall()
    return {'topics': [dict(r) for r in rows[:limit]], 'next_offset': offset + limit if len(rows) > limit else None}


def trace(project, claim_id, revision, view, depth, limit):
    if not 1 <= limit <= 200:
        raise ValueError('Use a node limit from 1 to 200')
    graph = ScientificMemoryGraph(project.store)
    if view == 'evidence':
        return graph.evidence_trace(claim_id, revision, max_depth=depth, max_nodes=limit)
    if view == 'impact' and revision is not None:
        return graph.affected_by(claim_id, revision, max_depth=depth, max_nodes=limit)
    raise ValueError('Choose evidence or impact; impact requires an exact revision')


def manuscript_basis(project, materials, stale=None):
    """Derive the main claim set only from revisions explicitly sent to the author."""
    selected = [key for key in materials if key.startswith('claim:') and key.count(':') == 2]
    if not selected:
        raise ValueError('Provide exact claim:ID:REVISION artifacts to the manuscript author')
    if stale is None:
        stale = {(r['id'], r['revision']) for r in project.stale()}
    basis = {}
    issues = []
    for key in selected:
        _, cid, revision = key.split(':')
        current = claim_at(project.store, cid)
        if str(current['revision']) != revision:
            issues.append(f"{key} superseded by revision {current['revision']}")
        elif (cid, current['revision']) in stale:
            issues.append(f'{key} depends on a superseded premise')
        else:
            trusted_premises(project.store, [{'id': cid, 'revision': current['revision']}])
            basis[key] = current
    if issues:
        raise ValueError('Update the manuscript with current evidence: ' + '; '.join(issues))
    return basis


def bundle(project, root, line, manuscript, files):
    identifier(line)
    status = project.status(line)
    status.pop('latest_guidance', None)  # Operator messages stay with the coordinator.
    basis = {}
    if manuscript:
        w = project.work(manuscript)
        if w['line'] != line or w['state'] != 'completed' or w['spec']['kind'] != 'manuscript':
            raise ValueError('Select a completed manuscript task from this line')
        basis = manuscript_basis(project, w['spec']['artifact_ids'])
    else:
        w = None
    records, artifacts, reviews, receipts = {}, {}, {}, {}
    pending = [(r[0], r[1]) for r in project.db.execute('''SELECT f.claim,f.revision FROM findings f
        JOIN claims c ON c.id=f.claim AND c.revision=f.revision WHERE f.line=?''', (line,))]
    todo = [j['id'] + ':result' for j in status['jobs'] if j['state'] == 'completed']
    for request in status['material_requests']:
        todo.append(request['id'])
        if request['state'] in ('delivered', 'acknowledged'):
            todo.append(request['supplier'] + ':result')
    while pending or todo:
        if pending:
            cid, rev = pending.pop()
            aid = f'claim:{cid}:{rev}'
            if aid in records:
                continue
            claim = records[aid] = claim_at(project.store, cid, rev)
            pending.extend((d['id'], d['revision']) for d in claim['resolved_dependencies'])
            todo.extend(claim['evidence_ids'])
            todo.extend(claim.get('background', []))
            case = claim['verification']['agent']
            if case:
                review = project.db.execute('SELECT * FROM cases WHERE id=?', (case,)).fetchone()
                reviews[case] = {'researcher': review['researcher'], 'verifier': review['verifier'],
                                 'comparison': json.loads(review['comparison']), 'original': review['original'],
                                 'account': review['frozen_artifact'], 'brief': json.loads(review['brief']),
                                 'derivation_task': review['derivation_task'], 'comparison_task': review['comparison_task'],
                                 'timeline': []}
                todo.extend([review['original'], review['frozen_artifact'], *json.loads(review['brief']),
                             review['derivation_task'] + ':result', review['comparison_task'] + ':result'])
            continue
        aid = todo.pop()
        if aid in artifacts:
            continue
        item = artifacts[aid] = project.store.get_artifact(aid)
        if aid.startswith('claim:') and aid.count(':') == 2:
            pending.append((item['content']['id'], item['content']['revision']))
        job = item['origin']
        if job and aid == job + ':result' and job not in receipts:
            source = project.work(job)
            receipts[job] = {k: source[k] for k in ('line', 'spec', 'attempts', 'receipt', 'updated_at')}
            receipts[job]['agent'] = json.loads(project.db.execute('SELECT spec FROM agents WHERE id=?',
                                                    (source['spec']['agent_id'],)).fetchone()[0])
            outputs = [r[0] for r in project.db.execute('SELECT artifact FROM work_files WHERE job=?', (job,))]
            receipts[job]['files'] = outputs
            todo.extend(outputs)
            todo.extend(source['spec']['artifact_ids'])
            todo.extend(dep + ':result' for dep in source['spec']['depends_on'])
    # Only milestones for cases actually referenced by these exact revisions.
    # Use event sequence, not wall time, to establish the disclosure order.
    if reviews:
        for event in project.db.execute("""SELECT seq,time,kind,json_extract(body,'$.case_id') AS review_id,
                                           json_extract(body,'$.software_version') AS software_version
                                           FROM events WHERE kind LIKE 'verification.%' ORDER BY seq"""):
            case = event['review_id']
            if case in reviews:
                milestone = {k: event[k] for k in ('seq', 'time', 'kind')}
                if event['software_version']:
                    milestone['software_version'] = event['software_version']
                reviews[case]['timeline'].append(milestone)
    retained = {row[0]: 'evidence/' + row[0].split(':', 1)[1] + '/' + artifacts[row[0]]['content']['filename']
                for row in project.db.execute('SELECT artifact FROM retained_files') if row[0] in artifacts}
    package = {'manuscript_job': manuscript, 'manuscript_claims': list(basis),
               'retained_files': retained, 'created_at': now(), 'status': status, 'claims': records, 'evidence': artifacts,
               'verification': reviews, 'work': receipts, 'files': files,
               'feedback_history': [dict(r) for r in project.db.execute('SELECT * FROM notices WHERE line=?', (line,))]}
    output = private_dir(root, 'deliveries')
    inputs = {name: inbox_file(root, line, name) for name in files}
    with tempfile.NamedTemporaryFile(dir=output, prefix=line + '-', suffix='.tmp', delete=False) as temp:
        target = Path(temp.name)
    try:
        with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('research.json', json.dumps(package, ensure_ascii=False, indent=2))
            z.writestr('README.md', '# ' + status['lines'][0]['question'] + '\n\n' +
                       status['lines'][0]['decision'] + '\n\nPrivate working archive. See research.json for exact '
                       'versions, receipts, open work, feedback, failures and independent comparisons.\n')
            if w:
                z.writestr('manuscript-evidence.json', json.dumps(basis, ensure_ascii=False, indent=2))
                z.writestr('manuscript.md', w['result']['manuscript'])
                z.writestr('reproduction.md', w['result']['reproduction'])
            for aid, name in retained.items():
                write_file(project, z, aid, name)
            for name, src in inputs.items():
                z.write(src, 'attachments/' + name)
        final = target.with_suffix('.zip')
        target.replace(final)
    finally:
        target.unlink(missing_ok=True)
    return {'private_archive': str(final.relative_to(root)), 'manuscript_claims': list(basis),
            'claims': len(records), 'files': list(inputs), 'retained_files': retained,
            'pending_feedback': status['feedback'], 'stale_dependencies': status['stale_dependencies']}
