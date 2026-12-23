"""Scientific packet instructions and legacy receipt field validation."""

DERIVE = """Independently solve the stated problem from the approved brief. Give a checkable
derivation or counterexample, limits and unresolved steps. Return account and scope (strings)."""
COMPARE = """Compare the original with your frozen independent account. State the exact scope,
discrepancies, corrections and missing evidence. Return verdict (supported, conditional,
counterexample or unresolved), reasons and next_action (strings). Use supported only when the
entire statement follows under its stated conditions and the premises and evidence are sufficient.
Return unresolved if a missing argument or attachment prevents checking a decisive step. Identify any counterexample explicitly."""


def text(value):
    return isinstance(value, str) and bool(value.strip())


def validate(kind, body):
    if not isinstance(body, dict):
        raise ValueError('Expected a JSON object')
    fields = {'research': ('statement', 'argument', 'next_action'),
              'blind_derivation': ('account', 'scope'),
              'comparison': ('verdict', 'reasons', 'next_action'),
              'material': ('response', 'provenance'),
              'audit': ('recommendation', 'basis')}
    if kind == 'research' and set(body) == {'request'} and text(body['request']):
        return
    if not all(text(body.get(key)) for key in fields[kind]):
        raise ValueError(f'{kind} requires nonempty strings: {fields[kind]}')
    if kind == 'research':
        items = body.get('assumptions')
        if not isinstance(items, list) or not all(map(text, items)) or len(set(items)) != len(items):
            raise ValueError('Expected distinct assumptions')
    if kind == 'comparison' and body['verdict'] not in ('supported', 'conditional', 'counterexample', 'unresolved'):
        raise ValueError('Invalid comparison verdict')
