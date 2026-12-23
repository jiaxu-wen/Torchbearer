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

## Missing inputs

Ask the coordinator “Which papers, supplements or calculations are still
needed, and what decisions depend on them?” It can list open requests and
ones awaiting your help. If a source is missing, provide an authorized copy
and its version. The coordinator can route it to the pending request, retain
the exact evidence and send it back for interpretation. Follow the same
[request workflow](TORCHBEARER.md#material-requests-and-researcher-feedback)
for external computation. A delivered report stays in the feedback list until
research addresses it.

## Pause the whole project or recover it later

After the first project MCP operation, the operator can suspend reservations
and assignment exports on every branch. From the project root, run:

```bash
.torchbearer/venv/bin/torchbearer control --pause "Wait for revised compute limits"
# Once the new limits have been communicated and applied:
.torchbearer/venv/bin/torchbearer control --resume
```

On Windows use `.\.torchbearer\venv\Scripts\torchbearer.exe` instead. The command
lists active or uncertain jobs. Monitor or cancel those through the host;
existing assignments are not recalled. Resuming enables dispatch without
launching jobs or overriding individual line pauses.

In a fresh session ask the coordinator for `project_status(compact=true)`.
It shows unfinished tasks, dependency blockers, feedback and the latest
scientific choices per line. Ask for `line_history` to recover a previous
receipt or decision; the full status also lists finished jobs.

## Upgrading to 0.7

From 0.6, upgrade the installed package, review bundled file changes, run
`torchbearer init --upgrade` and reopen the project. Existing data stays in
place. Before using older conclusions as premises, check `usable_as_premise`.
Unverified, incomplete or outdated records need fresh review. See the
[legacy plan migration](reproducibility.md#migrating-the-former-plan-runner)
and [optional cross-project configuration](../mcp/README.md#live-scoped-cross-project-memory).

### Earlier 0.5.x installations

Upgrade the package in the same environment with `pip install --upgrade` using
the requirement above. Review local changes, run `torchbearer init --upgrade`
and reopen the project. New `record_finding` calls require `domain_of_validity`.
For new checks, set `starting_conditions` and optional `initial_files` at
`queue_work` time instead of writing `brief` and `brief_files` after research.
Existing records keep their original provenance. For older jobs without pinned
inputs, issue a fresh research assignment before starting a new blind check.
See the [dispatch example](TORCHBEARER.md#dispatch-through-the-host).

## Sending an assignment outside the project

Ask the coordinator to retain the needed files, reserve the job and use
`export_assignment`. For a blind check, review `starting_conditions` and
`initial_files` before the original research assignment. Keep the proof and other evidence for
comparison. Review document contents and metadata before transferring them.

1. Move **only the assignment ZIP** to the designated isolated environment.
   Extract into a fresh directory outside the coordinator workspace. Do not
   run `torchbearer init` there. Use a host without inherited project tools,
   files or conversation history and the declared distinct verifier model.
2. Open the directory and ask: “Follow AGENTS.md. Read packet.json and return
   response.json using response.template.json.” Keep this session for comparison.
3. Put the response in the coordinator's `.torchbearer/inbox/LINE/`. Ask the
   coordinator to record the actual execution receipt with `report_work` and
   `response_file`. A response from a different assignment or retry is rejected.
4. After the account is retained, the coordinator can export the comparison.
   Open those newly supplied files in the same isolated verifier session,
   preserving the original response. Return the new response as above.

The host can automate these transfers if it enforces the same boundaries.
A separate directory alone does not enforce isolation. A `package_line` ZIP
is the coordinator's private research archive; never use it as an assignment.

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
Keep legacy databases, external `run` and `demo` separate.

Official Codex references: [project MCP configuration](https://developers.openai.com/codex/mcp/),
[Skills discovery](https://developers.openai.com/codex/skills/),
[project instructions](https://developers.openai.com/codex/guides/agents-md/).
