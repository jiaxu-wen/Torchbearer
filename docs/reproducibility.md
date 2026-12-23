# Reproducing a research workflow

Start a new study through the [project MCP](codex.md). The host supplies models,
permissions, compute and scheduling. The project stores the scientific state.
For the historical paired experiment and its data see [the system paper](system-paper.md).

## Example: a periodic walk

1. In the initialized workspace ask `$torchbearer-coordinate` to investigate the
   decay of Fourier modes on a finite periodic ring using analytical derivation
   and local computation. Set the resource bounds in `start_line`.
2. Queue a `research` job using the [pinned inputs](TORCHBEARER.md#dispatch-through-the-host).
   Record the host context via `take_work` and the observed receipt via `report_work`.
   If the researcher requests a numerical check, retain the program and outputs,
   supply the report as feedback and record the researcher's interpretation.
3. Use `record_finding` with a validity domain, exact premises, evidence and a
   different verifier deployment. Transfer only the blind assignment packet to a
   fresh isolated host. Retain its independent derivation, then send the comparison
   packet to that same context. With no second deployment, retain an unresolved finding.
4. Route the comparison back to research. Register corrections as new revisions.
   Use `trace_claim` and `line_history` to inspect the evidence and disclosure
   order. A manuscript basis needs independent support for every premise.
5. Resume from `project_status` and export the private `package_line` archive.
   The [validation record](validation.md) describes an earlier live ring exercise.

## Migrating the former plan runner

From 0.7, `research --plan` and the standalone HTTP scheduler are retired.
Move the question, definitions, assumptions and approved initial files into a
new host assignment. Preserve old databases separately: inspect `status`,
`events`, `graph`, `trace` and `impact` with `--state PATH`. Never copy the old
state over the project MCP database or promote a historical report to a new check.

For old `research_runner` databases only, first confirm all original owners
have stopped. `torchbearer research --state PATH --recover-stopped` marks
interrupted invocations held. Reconcile an individual held attempt with
`torchbearer research --state PATH --receipt receipt.json`. For example:

```json
{"task":"study:ring:r1:research:0","attempt":1,"evidence":"provider receipt reference","definitely_not_executed":true}
```

For a confirmed completion replace `definitely_not_executed` with `completed`
containing the original typed result. Neither operation launches an agent.
