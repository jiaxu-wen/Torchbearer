"""Install Torchbearer into a Codex project, never into global Codex settings."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import tomllib


ENTRY = '''<!-- torchbearer:begin -->
## Torchbearer research

For a new or resumed Torchbearer investigation, use `$torchbearer-coordinate`
and read `TORCHBEARER.md` at the project root. Check project_status before
starting work. The project MCP and database are coordinator-only; independent
verifiers receive a separate, isolated brief outside this workspace.
<!-- torchbearer:end -->'''


def assets():
    package = Path(__file__).resolve().parent
    if (package / 'skills').is_dir():
        skills, guides = package / 'skills', package / 'guides'
    else:  # source checkout / editable install
        skills = package.parents[1] / '.agents/skills'
        guides = package.parents[1] / 'docs'
    for name in ('coordinate', 'research', 'verify', 'audit', 'paper-research'):
        folder = skills / ('torchbearer-' + name)
        references = {
            'research': ('contribution-cards.md', 'material-requests.md', 'computation.md', 'manuscript.md'),
            'paper-research': ('contribution-cards.md',),
            'audit': ('audit-trace.schema.json', 'audit_trace.json'),
        }.get(name, ())
        for item in [folder / 'SKILL.md', folder / 'agents/openai.yaml',
                     *(folder / 'references' / ref for ref in references)]:
            yield Path('.agents/skills') / item.relative_to(skills), item
    yield (Path('.agents/skills/torchbearer-coordinate/references/contribution-cards.md'),
           skills / 'torchbearer-research/references/contribution-cards.md')
    yield Path('TORCHBEARER.md'), guides / 'TORCHBEARER.md'
    for name in ('theory-scoring-rubric.md', 'theory-scoring-rubric.zh.md',
                 'theory-calibration-20261217-bands.md', 'theory-calibration-20261217-bands.csv',
                 'direction-audit.md', 'manuscript-review-rubric.md'):
        yield Path('.agents/skills/torchbearer-coordinate/references') / name, guides / name


def destination(root, relative):
    target = root / relative
    part = root
    for name in Path(relative).parts:
        part = part / name
        if part.is_symlink():
            raise ValueError(f'Refusing symbolic link: {part}')
        if part != target and part.exists() and not part.is_dir():
            raise ValueError(f'Expected directory: {part}')
    return target


def plan(root, upgrade):
    changes = {}
    conflicts = []
    for relative, source in assets():
        path = destination(root, relative)
        content = source.read_text(encoding='utf-8')
        if path.exists():
            if path.read_text(encoding='utf-8') == content:
                continue
            if not upgrade:
                conflicts.append(str(relative))
                continue
        changes[path] = content
    if conflicts:
        raise ValueError('Existing files differ; review before --upgrade: ' + ', '.join(conflicts))

    config = destination(root, '.codex/config.toml')
    current = config.read_text(encoding='utf-8') if config.exists() else ''
    settings = tomllib.loads(current).get('mcp_servers', {})
    args = ['-I', '-m', 'torchbearer.project_mcp', '--root', str(root)]
    spec = {'command': sys.executable, 'args': args}
    if 'torchbearer' in settings:
        if any(settings['torchbearer'].get(k) != v for k, v in spec.items()) or settings['torchbearer'].get('enabled') is False:
            raise ValueError('Conflicting or disabled [mcp_servers.torchbearer]; edit the project config first')
    else:
        addition = '[mcp_servers.torchbearer]\n' + ''.join(
            f'{k} = {json.dumps(v, ensure_ascii=False)}\n' for k, v in spec.items())
        changes[config] = current + ('\n\n' if current else '') + addition
        tomllib.loads(changes[config])
    agents = destination(root, 'AGENTS.md')
    body = agents.read_text(encoding='utf-8') if agents.exists() else ''
    if '<!-- torchbearer:begin -->' not in body:
        changes[agents] = body + ('\n\n' if body else '') + ENTRY + '\n'
    elif '<!-- torchbearer:end -->' not in body:
        raise ValueError('Incomplete Torchbearer entry in AGENTS.md')
    ignore = destination(root, '.gitignore')
    body = ignore.read_text(encoding='utf-8') if ignore.exists() else ''
    missing = [p for p in ('.torchbearer/', '.codex/config.toml') if p not in body.splitlines()]
    if missing:
        changes[ignore] = body + ('\n' if body else '') + '\n'.join(missing) + '\n'
    destination(root, '.torchbearer/project.sqlite')
    return changes


def main(argv):
    parser = argparse.ArgumentParser(prog='torchbearer init', description=__doc__)
    parser.add_argument('directory', type=Path, nargs='?', default=Path.cwd())
    parser.add_argument('--dry-run', action='store_true', help='List planned writes only')
    parser.add_argument('--upgrade', action='store_true', help='Replace differing bundled skills and TORCHBEARER.md')
    args = parser.parse_args(argv)
    root = args.directory.resolve()
    if not root.is_dir() or root == Path.home() or root == root.parent:
        parser.error('Choose an existing project directory, not home or a filesystem root')
    if importlib.util.find_spec('mcp') is None or sys.prefix == sys.base_prefix:
        parser.error('Use a persistent virtual environment with torchbearer-framework[mcp] installed')
    try:
        changes = plan(root, args.upgrade)
        for path, content in changes.items():
            print(path.relative_to(root))
            if args.dry_run:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode='w', encoding='utf-8') as f:
                f.write(content)
            os.replace(f.name, path)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if not args.dry_run:
        print(f'Open {root} as a trusted Codex project in a fresh session. Ask $torchbearer-coordinate to start a study.')
