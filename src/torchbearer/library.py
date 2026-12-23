"""Host-configured, read-only views over exact records in independent projects."""

from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
from types import SimpleNamespace

from .knowledge import source_identity
from .memory import trusted_premises


class Library:
    def __init__(self, config):
        self.config = Path(config)

    def aliases(self):
        if not self.config.exists():
            return {}
        if self.config.is_symlink():
            raise ValueError('Use an operator-owned regular library configuration')
        mapping = json.loads(self.config.read_text(encoding='utf-8')).get('source_aliases', {})
        result = {}
        for alias, canonical in mapping.items():
            alias, canonical = source_identity(alias), source_identity(canonical)
            if not alias or not canonical or alias in result:
                raise ValueError('Conflicting or missing source identity')
            result[alias] = canonical
        if set(result).intersection(result.values()):
            raise ValueError('Use direct source aliases, not chains or cycles')
        return result

    def records(self, selected=None):
        # Re-read grants and source status on every call. Worker input cannot name a database.
        if self.config.is_symlink():
            raise ValueError('Use an operator-owned regular library configuration')
        sources = json.loads(self.config.read_text(encoding='utf-8'))['projects']
        for name, entry in sources.items():
            path = Path(entry['database'])
            grants = entry['allowed_record_ids']
            if (not re.fullmatch('[A-Za-z0-9_-]+', name) or not path.is_absolute() or path.is_symlink()
                    or not isinstance(grants, list) or not all(isinstance(v, str) for v in grants)):
                raise ValueError('Use a project alias, absolute database and explicit record list')
            ids = [key for key in dict.fromkeys(grants) if selected is None or selected == name + '/' + key]
            if not ids:
                continue
            with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
                db.row_factory = sqlite3.Row
                db.execute('PRAGMA query_only=ON')
                db.execute('BEGIN')
                if not db.execute("SELECT 1 FROM controls WHERE key='host_project'").fetchone():
                    raise ValueError('Select a host-managed research project')
                for key in ids:
                    row = self._record(db, name, key)
                    if row:
                        yield row

    @staticmethod
    def _record(db, name, key):
        identity = name + '/' + key
        if match := re.fullmatch(r'claim:([\w-]+):([1-9]\d*)', key):
            pin = {'id': match[1], 'revision': int(match[2])}
            try:
                record = trusted_premises(SimpleNamespace(db=db), [pin])[0]
            except (KeyError, ValueError):
                return None  # Never substitute a newer revision for an approved one.
            content = {k: record[k] for k in ('statement', 'assumptions', 'domain_of_validity', 'topic_ids') if k in record}
            return {'id': identity, 'kind': 'claim', 'source_id': name + '/' + pin['id'],
                    'revision': pin['revision'], 'title': record['statement'], 'content': content}
        if not key.endswith(':result'):
            raise ValueError('Allow exact claim revisions or completed scientific reports')
        row = db.execute("""SELECT result,json_extract(spec,'$.kind') kind FROM tasks
            WHERE id=? AND state='completed'""", (key[:-7],)).fetchone()
        if not row or row['kind'] not in ('literature', 'compute', 'research', 'comparison', 'blind_derivation'):
            return None
        data = json.loads(row['result'])
        literature = row['kind'] == 'literature'
        return {'id': identity, 'kind': row['kind'], 'content': data,
                'source_id': source_identity(data['source_id']) if literature else identity,
                'revision': data['version'] if literature else 1, 'title': data.get('title', identity)}

    def read(self, record_id):
        for record in self.records(record_id):
            return record
        raise PermissionError('Record unavailable in the current scope')

    def search(self, query, limit=10):
        if type(limit) is not int or not 1 <= limit <= 50:
            raise ValueError('Choose an integer limit between 1 and 50')
        terms = query.casefold().split()
        hits = []
        for row in self.records():
            text = json.dumps(row, ensure_ascii=False).casefold()
            if all(term in text for term in terms):
                hits.append({k: v for k, v in row.items() if k != 'content'})
                if len(hits) == limit:
                    break
        return hits
