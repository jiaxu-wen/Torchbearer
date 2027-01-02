"""Refresh the reviewed list of Zenodo preprints. No token or PDF requests."""
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

# Long-lived Zenodo parent IDs, ordered within each section. New works are opt-in.
SECTIONS = [
    ('system', 'Torchbearer system', '研究系统', ['25589657']),
    ('anderson', 'Localization and transport', '局域化与输运',
     ['25890110', '25826502', '25825272', '25566512', '25671979', '25632275', '25632294']),
    ('quantum', 'Quantum information and dynamics', '量子信息与动力学',
     ['25899844', '25897990', '25895594', '25895784', '25895428', '25889975', '25863626', '25863174', '25863516', '25826492', '25819095', '25816663', '25813618', '25658925', '25658993', '25376491', '25404303', '25404299', '25404301',
      '25662404', '25404309', '25672072']),
    ('many-body', 'Many-body physics and hydrodynamics', '多体物理与流体力学',
     ['25897987', '25894551', '25894566', '25894572', '25888755', '25863518', '25818440', '25821474', '25855940', '25821410', '25821338', '25821076', '25819037', '25819013', '25818837', '25818823', '25818757', '25818738', '25818718', '25818657', '25519922', '25672677', '25706249']),
    ('gravity', 'Gravitation and quantum fields', '引力与量子场',
     ['25897674', '25897976', '25897985', '25895592', '25894569', '25866288', '25863068', '25863286', '25867123', '25863202', '25863517', '25826566', '25825833', '25818787', '25818775', '25818698', '25818629', '25818537', '25672074', '25672244', '25694649', '25689450', '25693674', '25404307']),
    ('chiral', 'Chiral matter', '手征物质', ['25897983', '25895590', '25895423', '25566514', '25566509']),
]
OUT = Path(__file__).resolve().parents[1] / 'src/data/publications.json'


def records():
    query = ('metadata.creators.person_or_org.identifiers.identifier:"0009-0001-5017-5453"'
             ' AND metadata.resource_type.id:publication-preprint')
    page = 1
    while True:
        params = urlencode({'q': query, 'size': 25, 'page': page, 'allversions': 'true',
                            'sort': 'mostrecent'})
        req = Request('https://zenodo.org/api/records?' + params,
                      headers={'Accept': 'application/vnd.inveniordm.v1+json'})
        with urlopen(req, timeout=35) as response:
            hits = json.load(response)['hits']
        yield from hits['hits']
        if page * 25 >= hits['total']:
            break
        page += 1


def publication(record, first):
    meta = record['metadata']
    files = record['files']['entries']
    if not (record['versions']['is_latest'] and record['access']['status'] == 'open'
            and 'Preprint.pdf' in files):
        raise ValueError(f"Check visibility and files: {record['id']}")
    paragraphs = []
    for tag in BeautifulSoup(meta['description'], 'html.parser').find_all('p'):
        text = ' '.join(tag.get_text().split())
        if text.startswith(('Version ', 'Files.', 'Proof guide.')):
            break
        if text:
            paragraphs.append(text)
    if not paragraphs or not paragraphs[0].startswith(('Result.', 'Results.')):
        raise ValueError(f"Review abstract format: {record['id']}")
    authors = [creator['person_or_org'] for creator in meta['creators']]
    return {
        'parent': record['parent']['id'], 'record': record['id'],
        'title': meta['title'],
        'authors': [f"{a['given_name']} {a['family_name']}" for a in authors],
        'date': meta['publication_date'], 'version': meta['version'],
        'firstDate': first['metadata']['publication_date'],
        'firstDoi': first['pids']['doi']['identifier'],
        'doi': record['pids']['doi']['identifier'],
        'conceptDoi': record['parent']['pids']['doi']['identifier'],
        'abstract': paragraphs,
        'pdfs': sorted((key for key in files if key.endswith('.pdf')),
                       key=lambda key: (key != 'Preprint.pdf', key != 'Supplement.pdf', key)),
    }


def refresh(items):
    latest, first = {}, {}
    for item in items:
        parent = item['parent']['id']
        if item['versions']['index'] == 1:
            first[parent] = item
        if item['versions']['is_latest']:
            latest[parent] = item
    sections = [{'id': key, 'en': en, 'zh': zh,
                 'papers': [publication(latest[parent], first[parent]) for parent in parents]}
                for key, en, zh, parents in SECTIONS]
    OUT.write_text(json.dumps(sections, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    refresh(records())
