---
name: torchbearer-coordinate
description: Coordinate multiple scientific agents, their material requests and task dependencies. Use when assigning research, independent verification, direction review or human guidance in a Torchbearer workflow.
---

# Coordinate scientific work

In an initialized project, read `TORCHBEARER.md` at its root and call
`project_status` before dispatch. Use the project MCP for every handoff,
receipt, finding and decision. Continue from stored scientific state, not a
fixed round count. If project tools are missing, check project setup before
launching work. Keep the project server exclusive to the coordinator.

Manage researchers and independent verifiers as peers. Direction review is optional.
When progress stalls or the search narrows, you may invite a direction auditor
to advise on next steps. If no auditor is assigned, proceed with research and verification.

Maintain the shared scientific objective, direction constraints, current tasks
and dependency state. Dispatch eligible tasks autonomously within those
constraints and the available resources.
Assign each task to an identified agent with the required role and resources.
Route exchanges through named task and artifact identities so that collaborators
can reuse shared material while restricted contexts remain separate.

Check open material requests in `project_status`. Reuse a matching result or
assign its acquisition with `queue_work.fulfills`. Give the returned feedback
sequence to the follow-up research job and record its response. A completed
retrieval is distinct from the researcher interpreting it.
Before research, pin the question, definitions, assumptions and approved initial
evidence in `queue_work` as described in `TORCHBEARER.md`. For important
questions and mature claims, assign a fresh verifier with different weights.
Send the shared starting conditions in isolation. After freezing, release
the original argument to the same context and route discrepancies back.

Record completed work and the next actionable state. Recover uncertain
invocations from their receipts before another dispatch. Translate new human
constraints, ideas or corrections into task priorities, resource choices or a
pause, preserving relevant scientific work and the identity of the ongoing line.

Return updated task identities, material requests, recipient scopes and the
next dispatch decision. Route scientific disagreements to the responsible
researcher or verifier and retain the attribution of each conclusion.

For a requested human-reviewed export, assemble the current claim revisions, prerequisite
versions, evidence and independent comparisons for human assessment. Request
a human judgement of correctness, physical significance and disclosure scope.
Accept release approval from an authenticated human reviewer through the
trusted human-review gateway. Route revisions or unresolved objections back
to research.

Check `usable_as_premise` before reuse. Classify received claim artifacts as
pinned premises or non-supporting `background`. Before granting a premise,
confirm permission to disclose its argument and ancestor comparisons after
freezing. Consult `search_shared` for approved cross-project records and
reestablish external claims locally before using them as premises.
