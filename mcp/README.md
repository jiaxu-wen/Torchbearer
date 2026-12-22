# Torchbearer MCP servers

**Working in your own Codex project?** [Install the project server, Skills and root guides](../docs/codex.md) with `torchbearer init`. It provides the trusted coordinator with project state, memory, task handoffs and packaging over stdio. Never expose this server to blind verifiers.

## Separate read-only knowledge server

The Torchbearer MCP server exposes two read-only tools over a prepared corpus:

- `search_records` — searches only within the configured allowlist of record IDs.
- `read_record` — fetches a single allowed claim, literature card, or scientific brief (rejects out-of-scope IDs).

## Quick start

```bash
python -m pip install '.[mcp]'
torchbearer-mcp --corpus examples/corpus.json --scope examples/verifier_scope.json
```

> **Note:** `python -m torchbearer.mcp_server` is an equivalent entry point. When launching from another working directory, pass absolute paths for `--corpus` and `--scope`.

This implementation uses the official Python MCP SDK v1 (`mcp<2`; see [SDK docs](https://py.sdk.modelcontextprotocol.io/v1/)). Tool contracts are defined in [`tool_contracts.json`](tool_contracts.json).

---

## Codex setup for a standalone read-only corpus

Codex automatically discovers all five Skills in `.agents/skills/` (`$torchbearer-coordinate`, `$torchbearer-research`, `$torchbearer-paper-research`, `$torchbearer-verify`, `$torchbearer-audit`).

Register the local MCP server from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install '.[mcp]'

codex mcp add torchbearer-knowledge -- "$PWD/.venv/bin/python" -m torchbearer.mcp_server \
  --corpus "$PWD/examples/corpus.json" \
  --scope "$PWD/examples/verifier_scope.json"
codex mcp list
```

- Check the connection inside Codex with `/mcp`.
- Alternatively, merge [`codex.example.toml`](codex.example.toml) into `~/.codex/config.toml` or `.codex/config.toml` with absolute paths.
- On Windows, point to `.venv\Scripts\python.exe` and use absolute corpus/scope paths.

---

## Claude Code setup (optional)

Copy the portable Skill directories into `.claude/skills/` (ignored by Git; `.agents/skills/` remains the canonical source):

```bash
mkdir -p .claude/skills
cp -R .agents/skills/torchbearer-* .claude/skills/
```

Register the stdio MCP server:

```bash
claude mcp add --transport stdio --scope local torchbearer -- "$PWD/.venv/bin/python" -m torchbearer.mcp_server \
  --corpus "$PWD/examples/corpus.json" \
  --scope "$PWD/examples/verifier_scope.json"
claude mcp list
```

Invoke roles with slash commands (e.g., `/torchbearer-research`) and inspect the server with `/mcp`. Alternatively, merge [`claude.example.json`](claude.example.json) into `.mcp.json`.

---

## Verification scope isolation

The example files (`examples/corpus.json`, `examples/verifier_scope.json`) are **synthetic** read-only fixtures. Keep production corpora, credentials, and scope files outside version control.

1. Start a **separate scoped server and context** for each independent verifier, limited to the coordinator's approved brief.
2. Freeze the verifier's independent account before releasing the original argument.
3. Deliver the comparison packet to the **same verifier context** by restarting its scoped server with the approved comparison records.

**Smoke check**: Confirm the server exposes exactly `search_records` and `read_record`, reads `toy:brief` and `toy:reference`, and blocks `toy:original`. See `tests/test_framework.py` for automated stdio tests.

---

## Data contract

Give each edition a unique immutable `id`, a stable `source_id`, an exact
`revision`, `kind`, `title` and `text`. For example, `paper-42-v2` and
`paper-42-v3` can share a DOI while granting access only to `paper-42-v2`.
For a single edition the source defaults to `id`; `version` is accepted as
an alias for `revision`. Unversioned scoped records must be updated before
use. Both tools return the normalized source ID and revision. Capture stderr
in the trusted host for timestamped access records without queries or body
text. The host prepares the corpus and enforces filesystem isolation.

**References**: [Codex Skills](https://developers.openai.com/codex/skills) · [Codex MCP](https://developers.openai.com/codex/mcp) · [Agent Skills Spec](https://agentskills.io/specification) · [Claude Code Skills](https://code.claude.com/docs/en/skills) · [Claude Code MCP](https://code.claude.com/docs/en/mcp)
