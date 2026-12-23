"""Installed, isolated project MCP protocol exercise. No network or model calls."""

from contextlib import asynccontextmanager
import asyncio
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import zipfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


BIN = Path(sys.executable).parent
START = {'problem': 'Double one', 'definitions': 'Integer addition', 'assumptions': ['Exact arithmetic']}
REPORT = {'understanding': 'Integer addition', 'argument': 'One plus one is two',
          'alternatives': 'Count tokens', 'next_action': 'Check independently'}


def worker(name, model='author'):
    return dict(id=name, provider='fixture', model=model, parameter_id='weights-' + model)


def install(root):
    root.mkdir()
    subprocess.run([str(BIN / 'torchbearer'), 'init'], cwd=root, check=True)
    assert (root / 'TORCHBEARER.md').is_file() and (root / 'AGENTS.md').is_file()
    assert len(list(root.glob('.agents/skills/*/SKILL.md'))) == 5
    return tomllib.loads((root / '.codex/config.toml').read_text())['mcp_servers']['torchbearer']


@asynccontextmanager
async def connect(config):
    async with stdio_client(StdioServerParameters(**config)) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            await client.initialize()
            async def call(name, *, reject=False, **args):
                response = await client.call_tool(name, args)
                assert bool(response.isError) == reject, (name, response.content)
                if not reject:
                    # Bare dict returns can arrive as JSON text on the v1 transport.
                    if response.structuredContent is not None:
                        return response.structuredContent
                    assert len(response.content) == 1 and response.content[0].type == 'text'
                    return json.loads(response.content[0].text)
            yield call


async def complete(call, job, context, result, **options):
    await call('take_work', job=job, context=context)
    return await call('report_work', job=job, attempt=1, context=context, receipt='fixture-' + job,
                      status='completed', result=result, **options)


async def study(call, cid, prior=None):
    job = 'author-' + cid
    artifacts = [] if not prior else ['claim:' + prior + ':1']
    await call('queue_work', line='ring', job=job, kind='research', goal='Derive', worker=worker('r'),
               starting_conditions=START, materials=artifacts)
    await complete(call, job, 'author', REPORT)
    params = dict(source=job, claim_id=cid, revision=1, statement='1+1=2', assumptions=START['assumptions'],
                  topics=['arithmetic'], domain_of_validity='integers', verifier=worker('v-' + cid, 'verifier'))
    if prior:
        await call('record_finding', reject=True, **params)
        params['premises'] = [{'id': prior, 'revision': 1}]
    check = await call('record_finding', **params)
    derive, context = check['derivation'], 'isolated-' + cid
    packet = await call('take_work', job=derive, context=context)
    assert packet['packet']['materials'] == [START]
    await call('take_work', job=f'check:{cid}:1:compare', context=context, reject=True)
    result = await call('report_work', job=derive, attempt=1, context=context, receipt='independent',
                        status='completed', result={'account': 'Count two tokens', 'scope': 'Integers'})
    compare = result['comparison']
    await call('take_work', job=compare, context='different', reject=True)
    packet = await call('take_work', job=compare, context=context)
    if prior:
        basis = packet['packet']['materials'][-1]['premises'][0]
        assert basis['claim']['id'] == prior and basis['argument'] == REPORT['argument']
    result = await call('report_work', job=compare, context=context, attempt=1, receipt='comparison',
                        status='completed', result={'verdict': 'supported', 'reasons': 'Two tokens', 'next_action': 'Record'})
    assert result['claim']['outcome'] == 'supported'


async def main(root):
    first, other = root / 'first', root / 'second'
    cfg = install(first)
    cfg2 = install(other)
    async with connect(cfg) as call:
        await call('start_line', line='ring', question='Double one', constraints='Local fixtures only')
        await study(call, 'base')
        await study(call, 'child', 'base')
        await study(call, 'end', 'child')
        await call('queue_work', line='ring', job='draft', kind='manuscript', goal='Write',
                   worker=worker('r'), materials=['claim:end:1'])
        await complete(call, 'draft', 'author', dict.fromkeys(('title','manuscript','attribution','limitations','reproduction'), 'Draft'))
        archive = await call('package_line', line='ring', manuscript='draft')
        with zipfile.ZipFile(first / archive['private_archive']) as z:
            assert len(json.loads(z.read('research.json'))['verification']) == 3
        await call('queue_work', line='ring', job='paper', kind='literature', goal='Read', worker=worker('r'))
        await complete(call, 'paper', 'author', dict(source_id='https://doi.org/10.1234/demo', title='Example',
            version='v1', provenance='Fixture', full_text_location='Local', passage_location='p1', problem='Sum',
            contribution='Count', relation='Background'))
        await call('record_finding', reject=True, source='author-base', claim_id='orphan', revision=1,
                   statement='Claim', assumptions=[], topics=['toy'], domain_of_validity='Integers', evidence=['claim:base:1'])
    library = other / '.torchbearer/library.json'
    library.parent.mkdir(exist_ok=True)
    library.write_text(json.dumps({'projects': {'alpha': {'database': str(first / '.torchbearer/project.sqlite'),
                                      'allowed_record_ids': ['claim:end:1', 'paper:result']}}}))
    async with connect(cfg2) as read:
        card = await read('read_contribution_card', source_id='doi:10.1234/demo', include_shared=True)
        assert card['readings'][0]['reading']['version'] == 'v1'
        await read('read_shared', record_id='alpha/claim:base:1', reject=True)
        await read('read_shared', record_id='alpha/claim:end:1')
        async with connect(cfg) as call:
            await call('record_finding', source='author-base', claim_id='base', revision=2, statement='Reopen',
                       assumptions=[], topics=['toy'], domain_of_validity='Integers')
            status = await call('project_status', compact=True)
            assert {r['id'] for r in status['stale_dependencies']} == {'child', 'end'}
            await call('package_line', line='ring', manuscript='draft', reject=True)
            await call('queue_work', line='ring', job='new', kind='manuscript', goal='Write',
                       worker=worker('r'), materials=['claim:base:2'], reject=True)
        await read('read_shared', record_id='alpha/claim:end:1', reject=True)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        asyncio.run(main(Path(tmp)))
