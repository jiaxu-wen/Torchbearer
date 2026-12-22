# Use Torchbearer in your own project

Start with an existing Codex CLI or desktop installation, Git and Python 3.11+.
Use the same operating environment for Python and the Codex workspace. A
Windows project opened in WSL needs the WSL installation. Run the commands in
**your research project**, not in the Torchbearer source checkout.

## Install once

Linux, macOS or WSL:

```bash
python3 -m venv .torchbearer/venv
.torchbearer/venv/bin/python -m pip install 'torchbearer-framework[mcp] @ git+https://github.com/jiaxu-wen/Torchbearer.git@main'
.torchbearer/venv/bin/torchbearer init
```

Windows PowerShell:

```powershell
py -3 -m venv .torchbearer\venv
.\.torchbearer\venv\Scripts\python.exe -m pip install 'torchbearer-framework[mcp] @ git+https://github.com/jiaxu-wen/Torchbearer.git@main'
.\.torchbearer\venv\Scripts\torchbearer.exe init
```

For a local checkout replace the pip requirement with `'/absolute/path/to/Torchbearer[mcp]'`.
One persistent virtual environment can serve several projects: pass an existing
project path to `torchbearer init`. Use `--dry-run` to preview. Initialization
prepares three layers:

| Layer | Project files | Purpose |
|---|---|---|
| MCP | `.codex/config.toml` | Register the trusted project server with absolute interpreter and project paths. No global changes. |
| Skills | `.agents/skills/torchbearer-*/` | Coordinator, researcher, paper retrieval, verifier and optional direction auditor, including local references and scoring guides. |
| Root guidance | `AGENTS.md` + [TORCHBEARER.md](TORCHBEARER.md) | Route new and resumed investigations to the coordinator; define the handoff, evidence, feedback and delivery rules. |

The installer appends to existing agent instructions and adds local exclusions
to `.gitignore`. It refuses conflicting MCP entries and differing bundled files.
Review local edits before `--upgrade`, which replaces bundled Skills and the
workflow guide. A moved environment needs a new MCP entry: remove just the old
`[mcp_servers.torchbearer]` section, then initialize again. Do not commit local
paths or databases; ignore rules do not remove already tracked files.

## Ask a question

Review the generated files. Open this directory as a **trusted** project in a
fresh Codex CLI or desktop session. Look for `torchbearer` in the MCP tool list
and start with a natural-language request such as:

> $torchbearer-coordinate Investigate how periodic boundary conditions change
> the late-time diffusion spectrum on a finite ring. Use analytical derivation,
> open literature and local Python only. No paid services or external compute.
> Preserve failed approaches, verify the central result if an isolated second
> model is available, and give me a private research package.

To continue later, open the same directory and ask:

> $torchbearer-coordinate Resume the ring investigation from project_status.
> Reconcile outstanding jobs, address new evidence, and continue the best route.

The host supplies the signed-in models, source access, computation tools and
permissions. No separate HTTP endpoint, synthetic corpus, prewritten plan or
round count is needed. A session must be running to work. Use your host's own
scheduling when unattended continuation is desired. For isolated verification
provide a different model and a context that cannot access the coordinator's
workspace or tools. With one model, keep provisional findings and open checks.

## Two different MCP servers

The installed **project server** can read all local project records and write
research state. Use it exclusively in trusted coordinator contexts. Never give a
blind verifier the project server or shared filesystem. `take_work` produces a
scoped packet; copy only the packet to the isolated host. When the account is
frozen, send the comparison packet to that same context. If an isolated host
needs a knowledge server, use the [read-only server](../mcp/README.md) in a
separate environment with an explicitly approved corpus. Reload it after a
scope change. Never register both under the same name in one environment.

The private `.torchbearer/project.sqlite` database is created on the first
project operation. Use `project_status` to resume. Inspect graph, trace, impact
and events with the ordinary CLI using `--state .torchbearer/project.sqlite`.
Use separate databases for `research`, external `run` and `demo`.

Official Codex references: [project MCP configuration](https://developers.openai.com/codex/mcp/),
[Skills discovery](https://developers.openai.com/codex/skills/),
[project instructions](https://developers.openai.com/codex/guides/agents-md/).
