# Persistent operation and backend integration

For a [host-driven project](codex.md), start with `project_status` and use the [handoff and recovery protocol](TORCHBEARER.md). The host owns the execution handles. The backend operations below are for the separate programmatic runner.

The coordinator routes tasks and materials across researchers, verifiers, and optional direction auditors through a SQLite-backed runtime. The [example configuration](../config/agents.example.json) enables research and verification. To add [direction reviews](direction-audit.md), configure an `auditor` as described in [the research guide](reproducibility.md).

SQLite persists agent identities, material grants, verification state, claim revisions, and an append-only event log—so completed work remains intact across restarts.

---

## Dispatch and crash recovery

`Runtime.tick` selects an eligible task, records dispatch before invoking its backend, and commits the outcome in a transaction. `Runtime.run(max_steps=...)` advances eligible work within an explicit dispatch budget.

| Backend result | Runtime action |
| :--- | :--- |
| `completed` | Retain the result and release dependent tasks |
| `retryable_failure` | Retry a confirmed non-execution or idempotent operation within the attempt limit |
| `unknown` | Hold the task for receipt-based reconciliation |

### Recovery rules

- **Interrupted runs**: After confirming an earlier owner has stopped, call `recover_interrupted(confirmed_stopped=True)`. Running tasks move to `held` until reconciled via `reconcile`.
- **Retry safety**: A `retryable_failure` must provide `retry_basis` (`confirmed_not_executed` or `idempotent_operation`) and a `receipt`. Failures without retry-safety evidence are placed on hold.
- **Scaling workers**: The reference scheduler dispatches serially; production hosts may run concurrent workers behind the coordinator while preserving task identity, access scope, and receipt semantics.

---

## Connect an agent environment

Use [`CommandBackend`](command-backend.md) for a host-owned worker process, or implement `AgentBackend.run(agent, task, materials)` directly:

1. Bind the declared model deployment and its parameter identity.
2. Create or resume the assigned agent context, respecting the current verification stage.
3. Supply the task and permitted materials with matching tool scopes.
4. Execute the agent within the deployment's computation and resource budget.
5. Retain the returned artifact and classify the invocation outcome.

> **Context rule**: Reuse a verifier's context for comparison only *after* its independent account is frozen. Always start a new independent check in an unexposed context.

---

## Direction constraints and intervention

- `Coordinator.guide` appends human guidance to the control record and can pause new dispatches.
- `resume` re-enables task dispatch after review.
- Scientific messages follow the same material-scope rules as other task inputs.

---

## Scientific sources

The coordinator requests source material through an acquisition adapter (open repositories, authorized publisher access, institutional services, or user-provided files):

- Retain DOI or canonical identity, publication version, acquisition provenance, and evidence locations.
- Use metadata and abstracts for discovery; ground technical claims in the relevant full text.
- The included MCP service reads a pre-built corpus; acquisition and conversion belong to the host adapter.

---

## Scientific graph and publication state

The same SQLite database stores typed Scientific Memory Graph nodes and edges:

- `torchbearer trace` — inspect evidence chains for a claim.
- `torchbearer impact` — identify downstream claims affected by a revised premise.
- `torchbearer release-status` — list prerequisites still awaiting human assessment.
- `torchbearer export-reviewed` — export an eligible, human-reviewed scientific-result packet.

See [scientific-memory.md](scientific-memory.md) and [human-review.md](human-review.md) for details.
