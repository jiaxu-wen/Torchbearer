# Architecture and collaboration

Torchbearer extends an existing agent environment through three connected layers:

| Layer | Responsibility | Public entry |
| :--- | :--- | :--- |
| **Skills** | Research procedures, role behavior, and expected evidence | `.agents/skills/` |
| **MCP services** | Project state and decisions for the coordinator; separately scoped, read-only knowledge for workers | [Project](codex.md) · [Knowledge](../mcp/README.md) |
| **Persistent execution runtime** | SQLite checkpoints, task identity, memory graph, verification and crash recovery | `src/torchbearer/`, `schemas/` |

In the [host-driven workflow](TORCHBEARER.md), the local harness chooses and executes work. The project MCP records branches, task reservations, receipts, evidence, exact claim dependencies, recheck notices and private handovers. Each reservation and each receipt is a separate SQLite transaction. The host can run ready work in parallel in separate contexts. It enforces tool permissions and the identity and isolation of the actual models.

The optional bounded [research runner](reproducibility.md) coordinates model calls, materials, verification and scientific memory. It can use HTTP inference or host commands. The host supplies the model deployments, approved sources and any external computation workers. Agents are identified by role, task context, and model deployment.

---

## Scientific roles under one coordinator

The three roles communicate through the host’s subagent interfaces. The coordinator can replace model deployments while preserving the research line and the identity of each earlier worker.

| Role | Scientific responsibility | Coordinator interaction |
| :--- | :--- | :--- |
| **Coordinator** | Translate objectives and human guidance into assignments | Manage dependencies, literature, budgets and information boundaries |
| **Researcher** | Select questions and methods, derive or compute, interpret evidence, and choose next steps | Request resources, share findings, submit claims and verification requests |
| **Verifier** | Independently derive and then compare selected claims | Receive a scoped brief and staged disclosure; return the frozen account and comparison |

**Optional extension:** a [direction auditor](direction-audit.md) can examine a trace and suggest alternatives or scope changes.

### File and context boundary

The project server can retain versioned file bytes from the project inbox.
A task receives only files explicitly granted by artifact ID. Assignments
carry one request and response template; the coordinator records the host
receipt against the reservation. A [two-stage file handoff](codex.md#sending-an-assignment-outside-the-project)
keeps initial evidence separate from the original argument. Private handovers
collect retained files, claim versions and linked work across dependencies.

### Continuous research & verification loop

- **Ongoing investigation**: The lead researcher exchanges material requests, intermediate findings, and next steps with the coordinator, refining questions as sources and computations arrive.
- **Material requests**: [Source and computation requests](TORCHBEARER.md#material-requests-and-researcher-feedback) are retained with their originating research response. The coordinator assigns acquisition or reuses a completed report. The researcher receives feedback and records how it affects the question. Open requests do not block unrelated tasks.
- **Contribution cards**: Researchers use [contribution cards](contribution-cards.md) to compare precedent questions, evidence, and scientific advances with their own work.
- **Independent verification**: When an important question or mature claim is selected, the verifier derives an independent account in a separate context while the researcher continues investigating. Discrepancies, corrections, and follow-up questions return through the coordinator and are linked in the Scientific Memory Graph.

---

## Access follows the task

Shared research contexts and independent verification contexts maintain strict scope separation:

- **During independent derivation**, the verifier receives the same scientific starting conditions and admissible initial evidence as the researcher. A [different model freezes its independent account before comparison](verification.md).
- **Isolation**: Coordination preserves this boundary across messages, linked records, and tool results.
- **Enforcement**: The host runs each agent in a distinct context and enforces its assigned allowlist across knowledge retrieval, files, and tools.

---

## Direction constraints, intervention, and human assessment

- **Steering & pausing**: Humans provide direction constraints or corrections through the coordinator at any stage. [Project-wide pause](codex.md#pause-the-whole-project-or-recover-it-later) suspends new task reservations and assignment exports while allowing receipts. The host handles active job cancellation.
- **Reviewed export**: The optional `export-reviewed` command checks human approval for each selected claim revision and its prerequisites. See [human review](human-review.md).

---

## Backend integration

`AgentBackend.run(agent, task, materials)` is the inference adapter. It returns one of three outcomes:

- `completed` — retain result and release dependent tasks
- `retryable_failure` — retry safely within the attempt limit
- `unknown` — hold task for receipt-based reconciliation

The host records the model parameter identity, invocation details, and resource policy. The included deterministic backend exercises these contracts for local testing.
