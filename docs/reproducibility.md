# Running a bounded model-driven study

This runner performs a bounded investigation. For the system paper's paired memory and verification conditions, see the [evaluation protocol](system-paper.md).

For Codex CLI or desktop, use the [project installer](codex.md) instead.

The [`research` coordinator](../src/torchbearer/research.py) schedules the work, [workers](../src/torchbearer/inference.py) supply scientific arguments, and SQLite holds the task history, independent accounts and claim revisions. The arithmetic `demo` uses synthetic results in a separate database.

## From question to reviewed argument

Install the package from the repository root with Python 3.11 or later (`python -m pip install .`). Start with a finite-size transport question and edit the model declarations:

```bash
mkdir -p .torchbearer
cp config/agents.example.json .torchbearer/agents.json
```

Set `provider`, `model` and `parameter_id` for each role. Use the model identifiers served by your deployments and different parameter sets for the researcher and verifier. The coordinator checks declared identities; the operator binds them to the actual endpoints. Use a new database for different deployments. Keep credentials outside JSON and version control.

**HTTP transport.** Set full POST URLs. For example, with two separate local inference servers:

```bash
export TORCHBEARER_RESEARCHER_URL=http://127.0.0.1:8001/v1/chat/completions
export TORCHBEARER_VERIFIER_URL=http://127.0.0.1:8002/v1/chat/completions
```

Remote endpoints require HTTPS. If needed, inject `TORCHBEARER_RESEARCHER_KEY` and `TORCHBEARER_VERIFIER_KEY` as bearer credentials through the host. The client sends `model`, `messages` and `stream: false`, and reads a JSON object encoded as text in `choices[0].message.content`. Use stateless deployments with no conversation history shared between requests. The comparison reconstructs the verifier's initial messages and frozen answer before appending the original argument.

**Command transport.** Alternatively pass `--backend-config commands.json` with [protocol-1 commands](command-backend.md) keyed by `researcher`, `verifier` and optionally `auditor`. The goal of each task specifies the response fields. Return them under `content`. Start an isolated verifier context per `task.case_id` and restore that same context for comparison. Commands run with the host's permissions and environment; isolate worker processes and limit their access to the material supplied on stdin.

Run from the repository root:

```bash
torchbearer research --state .torchbearer/research.sqlite \
  --plan examples/diffusion.json --agents .torchbearer/agents.json \
  --rounds 1 --max-steps 5
```

A complete round normally requires three calls: an argument, an independent derivation and a comparison. Each audit, material job, follow-up or retry consumes another dispatch. `--max-steps` bounds dispatches for this invocation; `--rounds` is the total target revision count. Repeat with `--rounds 2` to send the previous argument, comparison and any audit back to the researcher. An unchanged completed round reuses stored results. A `complete` response means the procedure finished; read `comparison.verdict` and `reasons` for the scientific outcome. A counterexample records the proposed statement as a failed attempt with the verifier’s reason.

```bash
torchbearer status --state .torchbearer/research.sqlite
torchbearer trace --state .torchbearer/research.sqlite --claim ring-diffusion
torchbearer impact --state .torchbearer/research.sqlite --claim ring-diffusion --revision 1
```

Use one active coordinator per database. Plans bind their ID to an immutable question, sources, topic labels, prerequisites and agent definitions. To investigate another question, choose a new ID. To reuse a prior result in the same database, add `"depends_on": [{"id":"ring-diffusion","revision":1}]`. The researcher receives the pinned record. The graph retains its revision even if the premise changes later.

## Materials and direction

- **Common brief.** Only include information suitable for independent derivation in the question and `sources`. To attach selected records from a [knowledge corpus](../mcp/README.md), supply both `--corpus records.json` and `--scope scope.json` with `allowed_record_ids`. Those records become part of the common brief. Preserve the inputs on restart. Keep the author's argument and provisional findings outside the brief.
- **Material requests.** A blocked researcher returns `{"request":"..."}`. A `material_requested` response identifies the task. Provide a JSON object such as `{"study:ring-diffusion:r1:research:0":"Source identifier, version, location, method and result ..."}` using `--supplies replies.json`. The coordinator retains the request and reply and gives them to the researcher, not to the blinded verifier.
- **Automatic preparation.** `--resource-config config/ring-materials.example.json` assigns requests to a [fixed numerical worker](../examples/ring_worker.py) for the example's three-site check. It runs only on request. Replace it with a trusted `materials` command for your literature or computation service. It receives the request and returns `response` and `provenance` strings. Treat the request as data, never as executable instructions. Use manual replies for work outside the worker's scope.
- **Direction.** To guide an unstarted round, pass `--guidance notes.json` with e.g. `{"2":"Check the order of limits at fixed circumference."}`. The verifier still receives only the original brief. For an optional direction review, add an `auditor` object to the agents file before starting; configure `TORCHBEARER_AUDITOR_URL` and optional `TORCHBEARER_AUDITOR_KEY` or the matching command. `--audit-traces windows.json` accepts a mapping from round number to a [version-2 trace](../examples/audit_trace.json). The coordinator attaches the computed [scorecard](direction-audit.md) to the auditor's evidence. Without a trace the auditor reviews the reported arguments and comparisons qualitatively.

## Pause, resume and recovery

```bash
torchbearer research --state .torchbearer/research.sqlite --pause 'Review new source'
torchbearer research --state .torchbearer/research.sqlite --resume
```

Pause blocks the next dispatch, not an already running process. After resuming or reaching a dispatch budget, repeat the plan command. Never mix generic `run` dispatch with a live investigation. A held task requires a receipt; inspect `status` and the provider's records. Only after confirming all earlier owners have stopped, use `--recover-stopped` to move interrupted `running` tasks to `held`.

Use `torchbearer research --state .torchbearer/research.sqlite --receipt receipt.json` with the task ID and a non-secret evidence reference. Supply **either** a verified `completed` result matching the requested fields **or** `definitely_not_executed: true` when the provider confirms no execution. An ambiguous timeout is not proof of non-execution. Example receipt shape:

```json
{"task":"study:ring-diffusion:r1:derive","evidence":"provider receipt reference","completed":{"account":"Retained derivation ...","scope":"Checked assumptions ..."}}
```

## Reproduction scope

The source covers orchestration, HTTP and command dispatch, evidence routing, independent comparison, optional direction review, graph storage and recovery. Operators supply deployed models, licensed source texts, computing resources and access controls. Replaying the procedure with other deployments yields new scientific work. The example does not reconstruct the private sessions or the model outputs behind the historical catalogue.
