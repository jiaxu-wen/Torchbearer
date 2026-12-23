# Reference implementation validation

## Project MCP coverage in 0.7

The installed-wheel CI step [e2e_project.py](../tests/e2e_project.py) uses
`init` and the generated stdio configuration in two disposable projects.
It exercises isolated synthetic handoffs, post-freeze premise disclosure,
private packaging, source cards, scoped sharing, restart, transitive
invalidation and refusal of stale manuscripts. It makes no model calls.

## Host-driven acceptance run (23 December 2026, UTC+8)

A fresh Linux project installed the public Git revision `8a025c6` (0.5.1)
with Python 3.12.3 and MCP 1.30.0. `torchbearer init` installed five Skills,
the project configuration and both root guides. The coordinator used an
MCP SDK client to launch the generated stdio command, discovered 19 tools,
and handed an exported assignment to a real Codex research worker. This
exercised the generated configuration, not automatic tool discovery in a
new desktop window.

The question was to optimize one-step contraction of a symmetric random walk
on a finite ring. The run included these observations:

- The project resumed after a process restart with an active job preserved.
  The pause and resume commands reported the same outstanding job.
- The researcher requested a computation. The coordinator restored the program
  from project evidence, reran it for 12 ring sizes, and returned the report.
  Maximum absolute discrepancies from the analytical optimum were 1.52e-10
  in the move probability and 7.88e-11 in the contraction factor.
- A rejected verifier invocation left revision 1 unresolved. For revision 2 a
  different model received only the question and role instructions, with no
  tools. After the account was frozen, the coordinator continued that message
  history with the original argument. The verdict was `supported` for the
  analytical claim. The coordinator, rather than the verifier, ran the program.
- The coordinator applied corrections to the auxiliary discussion, including
  the range of the asymptotic comparison. It retrieved the claim through two
  topics and inspected its graph links to evidence and verification.

During this run, `line_history` omitted case events that carried only a
case ID. A local 0.5.2 wheel restored these events on the same database.
The recorded sequence was open (48), freeze (53), disclose (54), complete
(59). The old manuscript was flagged as superseded. The final private ZIP
included this timeline, the independent account, comparison, revision-2
manuscript evidence map, program and both output tables. No open work,
feedback, material requests or stale premises remained on the completed line.

The earlier CI workflow covered the original runner and scoped read-only
server. The host-driven run above was separate from CI.

## Earlier reference implementation checks

The review fixes were tested on 26 November 2026 (UTC+8) using a newly built
wheel in two fresh environments with Python 3.12.14:

| Installation | Result |
|---|---|
| Core wheel, tests launched from the repository root | 49 passed; the optional MCP test skipped |
| Wheel with MCP 1.30.0, tests launched outside the checkout | All 50 passed |
| Installed CLI and MCP end-to-end script | Demo, restart, graph, external worker and scoped stdio checks passed |

Nine new regressions cover verification-stage task assignment, exact claim and
prerequisite binding, faithful empty-result recovery, integer execution budgets
and migration of existing case tables. The stdio test additionally checks the
advertised search range and strict input types.

### Earlier CI and client checks

Before the review fixes, the
[isolated GitHub Actions workflow](https://github.com/jiaxu-wen/Torchbearer/actions/workflows/isolated-e2e.yml)
passed its initial 41 tests and installed CLI/MCP smoke test on 26 November 2026
(UTC+8), using Python 3.12.16 and MCP 1.30.0. A fresh hosted Linux runner built the
wheel, installed it non-editably in a separate virtual environment, and ran from
a copied test directory without `src/`. Python imported `torchbearer` from that
environment's `site-packages`.

Client discovery was checked separately using a newly installed wheel with
Python 3.12.14 and MCP 1.30.0. Real Codex CLI `0.172.0-alpha.2` app-server requests
confirmed:

- `skills/list` discovered all five repository Skills, enabled, with their
  `agents/openai.yaml` metadata and no discovery errors.
- `mcpServerStatus/list` connected to the installed server and discovered
  `search_records` and `read_record`, with no tool-discovery error.

These process-local checks covered Skill and MCP discovery without model
inference. Claude Code client execution remains untested in this review.
Subsequent CI runs appear in the
[workflow history](https://github.com/jiaxu-wen/Torchbearer/actions/workflows/isolated-e2e.yml).

## Test coverage

The suite covers task dependencies, material access, declared model identities,
independent derivation before disclosure to the same verifier, retained reports,
claim revisions, pause/resume, bounded retries and interruption recovery. Graph
and human-review tests exercise evidence tracing, exact prerequisite revisions,
review objections and release eligibility. Process tests cover nonzero exits,
timeouts, malformed responses and abrupt runtime-owner death; ambiguous outcomes
remain held for reconciliation.

The installed-package smoke test runs the synthetic research/verification demo,
checks restart behavior, traces evidence, rejects unreviewed release, traverses
the memory graph and dispatches an external JSON worker. Its real MCP stdio
session reads allowed records and rejects the hidden original argument.

The workflow tests the core-only installation from the repository root before
installing MCP. SDK detection checks the installed distribution to distinguish
it from the repository's `mcp/` directory. Protocol tests check the advertised
`limit` range of 1–50 and reject booleans, strings and out-of-range limits through
the actual stdio interface.

The tests exercise the protocol with synthetic scientific and human-review
fixtures. Live-model research performance remains a separate evaluation using
the deployment's model workers, persistent contexts, tool scopes and scientific
data.

## Reproduce both installation paths

Run these POSIX-shell commands from the repository root. Each environment is
new, and the full integration test runs outside the source checkout:

```bash
check_root="$(mktemp -d)"
python -m venv "$check_root/build-env"
"$check_root/build-env/bin/python" -m pip install build
"$check_root/build-env/bin/python" -m build --wheel --outdir "$check_root/wheels"

# Basic installation: run from the checkout, where mcp/ is present.
python -m venv "$check_root/core-env"
"$check_root/core-env/bin/python" -m pip install --no-deps "$check_root"/wheels/*.whl
unset PYTHONPATH
"$check_root/core-env/bin/python" -m unittest discover -s tests -v

# Integration installation: use the wheel and optional protocol dependencies.
python -m venv "$check_root/check-env"
"$check_root/check-env/bin/python" -m pip install "$check_root"/wheels/*.whl 'mcp>=1.12,<2' PyYAML
mkdir -p "$check_root/check-data"
cp -R tests examples .agents mcp "$check_root/check-data/"
cd "$check_root/check-data"
"$check_root/check-env/bin/python" -I -c 'import pathlib, sys, torchbearer; assert pathlib.Path(torchbearer.__file__).resolve().is_relative_to(pathlib.Path(sys.prefix))'
"$check_root/check-env/bin/python" -I -m unittest discover -s tests -v
"$check_root/check-env/bin/python" -I tests/e2e_installed.py
"$check_root/check-env/bin/python" -I tests/e2e_project.py
```

The basic installation skips the optional MCP test. The integration installation
must execute it. See [command-backend.md](command-backend.md) and
[MCP setup](../mcp/README.md) for worker and client configuration.
