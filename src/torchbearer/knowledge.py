"""Read-only knowledge access with a host-supplied record allowlist."""

import json
import re
from pathlib import Path


def source_identity(value: str) -> str:
    """Group familiar resolver URLs without merging unrelated repository IDs."""
    key = value.strip()
    doi = re.sub(r'^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)', '', key, flags=re.I)
    if re.fullmatch(r'10\.\d{4,9}/\S+', doi):
        return 'doi:' + doi.casefold()
    arxiv = re.fullmatch(r'(?:arxiv:\s*|https?://arxiv\.org/(?:abs|pdf)/)?'
                         r'(\d{4}\.\d{4,5}|[a-z.-]+/\d{7})(?:v\d+)?(?:\.pdf)?', key, re.I)
    return 'arxiv:' + arxiv[1].casefold() if arxiv else key


class ReadOnlyKnowledge:
    def __init__(self, corpus_path: str | Path, allowed_ids: list[str]):
        corpus = json.loads(Path(corpus_path).read_text(encoding="utf-8"))
        self.records = {r["id"]: r for r in corpus["records"]}
        if len(self.records) != len(corpus["records"]):
            raise ValueError("Corpus IDs must be unique")
        self.allowed = frozenset(allowed_ids)
        if self.allowed - self.records.keys():
            raise ValueError("The scope refers to unknown records")

        for key in self.allowed:
            row = self.records[key]
            source = row.get('source_id', key)
            revision = row.get('revision', row.get('version'))
            if not isinstance(source, str) or not source.strip():
                raise ValueError('Supply a stable source_id or record id')
            if not ((isinstance(revision, str) and revision.strip()) or (type(revision) is int and revision > 0)):
                raise ValueError('Pin an exact revision for each scoped knowledge record')
            row.update(source_id=source_identity(source), revision=revision)

    def search(self, query: str, limit: int = 10) -> list[dict]:
        if type(limit) is not int or not 1 <= limit <= 50:
            raise ValueError("Use an integer limit from 1 to 50")
        words = query.casefold().split()
        output = []
        for key in sorted(self.allowed):
            row = self.records[key]
            searchable = ' '.join((row['source_id'], row.get('title', ''), row.get('text', ''))).casefold()
            if all(word in searchable for word in words):
                output.append({"id": key, "title": row.get("title", ""), "kind": row["kind"],
                               "source_id": row["source_id"], "revision": row["revision"]})
        return output[:limit]

    def read(self, record_id: str) -> dict:
        if record_id not in self.allowed:
            raise PermissionError("Record is outside this agent's supplied scope")
        return self.records[record_id].copy()
