"""Opt-in metadata discovery and version-pinned open preprint acquisition."""

from http.client import HTTPSConnection
import json
import re
from urllib.parse import urlencode

from .knowledge import source_identity
from .project_files import identifier, private_dir, retain_file
from .store import now


def fetch(host, path, maximum):
    connection = HTTPSConnection(host, timeout=25)
    try:
        connection.request('GET', path, headers={'User-Agent': 'Torchbearer/0.7 (research reference framework)'})
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError(f'{host}: HTTP {response.status}; use an authorized local copy if unavailable')
        body = response.read(maximum + 1)
        if len(body) > maximum:
            raise ValueError('Response exceeds the acquisition limit')
        return body
    finally:
        connection.close()


def crossref(query, limit):
    if not query.strip() or len(query) > 512 or not 1 <= limit <= 20:
        raise ValueError('Use a public bibliographic query and 1–20 results')
    path = '/works?' + urlencode({'query.bibliographic': query, 'rows': limit, 'select': 'DOI,title,indexed,URL'})
    items = json.loads(fetch('api.crossref.org', path, 2_000_000))['message']['items']
    return [{'kind': 'metadata', 'source_id': source_identity(item['DOI']),
             'title': (item.get('title') or [''])[0], 'url': item.get('URL'),
             'revision': item['indexed']['date-time']} for item in items if item.get('indexed', {}).get('date-time')]


def arxiv_pdf(version):
    if not re.fullmatch(r'(?:\d{4}\.\d{4,5}|[a-zA-Z][a-zA-Z.-]*/\d{7})v[1-9]\d*', version):
        raise ValueError('Supply a versioned arXiv ID such as 1706.03762v1')
    data = fetch('arxiv.org', '/pdf/' + version, 64 * 1024 * 1024)
    if not data.startswith(b'%PDF-'):
        raise ValueError('No PDF returned; use an authorized local copy')
    return data


def save_pdf(project, root, line, file_id, version, data):
    project.line(line, active=True)
    inbox = private_dir(root, 'inbox') / identifier(line)
    if inbox.is_symlink():
        raise ValueError('Use a private inbox')
    inbox.mkdir(mode=0o700, exist_ok=True)
    path = inbox / (identifier(file_id) + '.pdf')
    with path.open('xb') as stream:
        stream.write(data)
    try:
        result = retain_file(project, root, line, file_id, path.name, 'https://arxiv.org/pdf/' + version)
    finally:
        path.unlink()
    project.store.event('literature.retrieved', line=line, source_id=source_identity(version),
                        revision=version, artifact=result['artifact'], retrieved=now())
    return {**result, 'source_id': source_identity(version), 'revision': version}
