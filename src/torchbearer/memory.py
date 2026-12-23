"""Append scientific claims and their typed Scientific Memory Graph relations."""

import json
from .contracts import verification_target
from .graph import ScientificMemoryGraph, claim_at, index_claim, resolve_dependencies
from .research import validate
from .store import Store, canonical

OUTCOMES = {"supported", "conditional", "counterexample", "failed_attempt", "unresolved", "corrected"}


def check_references(claim, dependencies):
    pins = {f"claim:{d['id']}:{d['revision']}" for d in dependencies}
    if set(claim.get('background', [])) & (pins | set(claim['evidence_ids'])):
        raise ValueError('Background cannot be supporting evidence or a premise')
    if any(a.startswith('shared:') and '/claim:' in a for a in claim['evidence_ids']):
        raise ValueError('Shared claims are background; verify a local revision first')
    if any(a.startswith('claim:') and a not in pins for a in claim['evidence_ids']):
        raise ValueError('A claim used as evidence must also be pinned in premises')
    if len({d['id'] for d in dependencies}) != len(dependencies):
        raise ValueError('Use one revision per premise')
    if any(d['id'] == claim['id'] for d in dependencies):
        raise ValueError('A revision cannot rely on its own superseded claim')


def check_verdict(store, claim):
    case_id = claim['verification']['agent']
    if case_id is None:
        if claim['outcome'] == 'supported':
            raise ValueError('Supported findings require an independent comparison')
        return
    case = store.db.execute('SELECT * FROM cases WHERE id=?', (case_id,)).fetchone()
    if not case or case['state'] != 'complete' or not case['frozen_artifact']:
        raise ValueError('Reference a completed independent-verification case')
    if case['target_claim'] != canonical(verification_target(claim)):
        raise ValueError('The verification case must target this exact claim version, statement and evidence')
    report = json.loads(case['comparison'] or '{}')
    validate('comparison', report)
    verdict = report['verdict']
    expected = 'failed_attempt' if verdict == 'counterexample' else verdict
    if claim['outcome'] != expected:
        raise ValueError('The recorded outcome must match the independent verdict')


def trusted_premises(store, pins, *, current=True):
    """Check every ancestor, including historical records written before the gate."""
    pending, seen, records = list(pins), set(), []
    while pending:
        pin = pending.pop()
        key = pin['id'], pin['revision']
        if key in seen:
            continue
        seen.add(key)
        claim = claim_at(store, *key)
        if current and claim_at(store, key[0])['revision'] != key[1]:
            raise ValueError(f'Superseded premise: {key}')
        if claim['outcome'] != 'supported' or 'resolved_dependencies' not in claim:
            raise ValueError(f'Use a current, independently supported premise: {key}')
        check_verdict(store, claim)
        check_references(claim, claim['resolved_dependencies'])
        pending.extend(claim['resolved_dependencies'])
        records.append(claim)
    return records


def record_claim(store: Store, claim: dict):
    with store.transaction():
        _record_claim(store, claim)


def _record_claim(store, claim):
    claim = json.loads(canonical(claim))
    required = {"id", "revision", "statement", "assumptions", "outcome", "evidence_ids", "topic_ids", "depends_on", "verification"}
    if required - claim.keys():
        raise ValueError(f"Missing fields: {sorted(required - claim.keys())}")
    if claim["outcome"] not in OUTCOMES or type(claim["revision"]) is not int or claim["revision"] < 1:
        raise ValueError("Invalid outcome or revision")
    for key in ["assumptions", "evidence_ids", "topic_ids", "depends_on"]:
        if not isinstance(claim[key], list):
            raise ValueError(f"{key} must be a list")
    if not isinstance(claim["id"], str) or not claim["id"].strip() or not isinstance(claim["statement"], str) or not claim["statement"].strip():
        raise ValueError("A claim needs a scientific statement")
    for key in ["assumptions", "evidence_ids", "topic_ids"]:
        if any(not isinstance(x, str) or not x.strip() for x in claim[key]) or len(set(claim[key])) != len(claim[key]):
            raise ValueError(f"{key} must contain distinct nonempty strings")
    verification = claim["verification"]
    if not isinstance(verification, dict) or set(verification) != {"agent", "human"} or verification["human"] is not None:
        raise ValueError("Human assessments enter through the authenticated human-review gateway")
    if claim["outcome"] == "failed_attempt" and not claim.get("failure_reason"):
        raise ValueError("Preserve what failed and why the attempt remains informative")
    previous = store.db.execute("SELECT MAX(revision) FROM claims WHERE id=?", (claim["id"],)).fetchone()[0]
    if claim["revision"] != (previous or 0) + 1:
        raise ValueError("Append the next revision; never replace retained scientific records")
    for artifact_id in claim["evidence_ids"]:
        store.get_artifact(artifact_id)
    claim['resolved_dependencies'] = resolve_dependencies(store, claim["depends_on"])
    check_references(claim, claim['resolved_dependencies'])
    check_verdict(store, claim)
    # A premise may change during a live check. Keep the frozen result as
    # history; Project.retain flags it immediately and all reuse gates reject it.
    trusted_premises(store, claim['resolved_dependencies'], current=verification['agent'] is None)
    ScientificMemoryGraph(store)
    store.db.execute("INSERT INTO claims VALUES(?,?,?)", (claim["id"], claim["revision"], canonical(claim)))
    index_claim(store, claim)
    store.event("memory.revision", claim_id=claim["id"], revision=claim["revision"], outcome=claim["outcome"])
