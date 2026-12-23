# Independent derivation and comparison

Verifiers and researchers work as peers under one coordinator. Independent verification can proceed without a direction audit.
They support ongoing research by checking important questions and mature claims
selected for scientific memory. The coordinator assigns a verifier whose
declared model parameter identity differs from that of the researcher.
Separate contexts and model parameters support an independent account. The
coordinator returns the comparison's corrections, additional conditions and
new questions to the researcher, who continues the investigation.

## Scientific starting conditions

At `queue_work`, the coordinator fixes `starting_conditions` (problem,
physical definitions and assumptions) and the approved `initial_files`.
The project MCP grants these immutable inputs to the researcher, then reuses
them for blind derivation. The verifier receives no author conclusions,
intermediate lemmas, code, proof, self-critique or links to these materials.
The coordinator checks content and metadata before granting initial evidence.
Changed assumptions require a new assignment. Additional author feedback,
results and files do not expand the blind packet.

The host applies the same scope to source links and every knowledge service
available to the verifier.

## Two stages, one verifier

1. **Independent derivation.** The verifier constructs its own argument, performs
   relevant checks and records resolved and unresolved parts. The account is
   retained as an immutable artifact with a content hash.
2. **Comparison.** After the account is frozen, the coordinator releases the
   originating argument to the same verifier. The comparison identifies
   agreement, discrepancies, additional assumptions, corrections and the scope
   actually checked. The comparison includes the exact statements, assumptions,
   domains, arguments and verification reports of pinned premises and their
   ancestors. Selecting those premises authorizes this disclosure. Supply
   required attachments separately as evidence. A decisive missing input
   leaves the verdict unresolved.

The independent account is retained alongside the comparison. A verifier that
has already seen the originating argument performs a direct or nonblinded
review, recorded under that identity. Contributions made while jointly building
an argument are also recorded separately from independent verification.

## Inspect the handoff

In the project MCP, use `line_history` to inspect a case by `case_id`. Read
its milestones in ascending event sequence: `verification.opened`,
`verification.frozen`, `verification.disclosed`, `verification.completed`.
`memory.revision` identifies the claim version that retained the comparison.
A withdrawn case can end before disclosure. In a private `package_line` ZIP,
`research.json` records the ordered `timeline` and both task IDs under each
referenced `verification` entry. The IDs link to `work` for host receipts.

## Reference implementation

`Coordinator.begin_verification` checks role and model identities, researcher
access to every initial input and any prior verifier access to the original.
The independent task must carry the complete ordered brief. Each case binds its
derivation and comparison tasks to their respective stages. While the case is
`deriving`, material routing and task dispatch enforce its allowlist. `freeze`
retains the assigned task's completed account; `comparison_task` releases the
original and assigns the comparison in one transaction. `close_comparison`
accepts that assigned comparison after it completes.

To associate the check with a scientific claim, pass the intended claim as
`target_claim` when opening the case:

```python
coordinator.begin_verification(
    case_id, researcher_id, verifier_id, brief_ids, original_id,
    target_claim=claim,
)
```

The target fixes the claim's identity, revision, statement, assumptions, domain and
software version when recorded, evidence IDs and prerequisite revisions. `record_claim` matches those fields before
creating a `verified_by` relation. The claim may name the independent account
that this case will produce as `<case_id>:independent-account`. Cases used only
to exercise the protocol can omit `target_claim`; recording a scientific
verification association requires it. Agent checks and human assessments retain
their separate records.

The deployment adapter supplies a stable `parameter_id`, including the model
revision or checkpoint where available. Aliases, prompt changes and random seeds
retain that deployment's parameter identity.

## Source

Kim, E. M., Garg, A., Peng, K. & Garg, N. *Correlated Errors in Large Language Models*. Proceedings of ICML
2025, PMLR 267, 30038–30066. https://proceedings.mlr.press/v267/kim25e.html

The framework uses model diversity as a selection rule; error correlations must
be measured for any empirical claim about improved verification accuracy.

## Human scientific review

For a reviewed export, human researchers assess the final argument and its physical interpretation
using the independent comparison, then record an exact-version assessment and
disclosure decision through the host gateway. See
[human-review.md](human-review.md).
