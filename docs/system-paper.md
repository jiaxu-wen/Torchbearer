# Autonomous theoretical research with persistent memory and blinded verification

**Jiaxu Wen, Mingzhe Liu and Chang-Kui Duan** · Manuscript dated 22 December 2026

This guide maps the paper to the public reference framework. The graph counts and evaluation results below are reported in the manuscript. The paper's accompanying files contain the anonymized claim–topic memberships, network statistics and manuscript evaluation data. Installing the framework creates a separate research workspace.

## Architecture and workflow (Fig. 1)

| Paper | Reference implementation |
|---|---|
| Research Skills | [Role procedures](../.agents/skills/) cover source analysis, derivation, independent verification and claim recording. The host runs the agents. |
| MCP knowledge services | [Scoped read-only retrieval](../mcp/README.md) for workers; the [coordinator's project server](../src/torchbearer/project_mcp.py) manages assignments and writes. |
| Persistent execution runtime | [SQLite state](../src/torchbearer/store.py), [task handoffs](../src/torchbearer/project.py), [scientific memory](scientific-memory.md) and [recovery](codex.md). |

A coordinator manages two agent roles: researchers and independent verifiers. Researchers choose questions, models and methods within the scientific scope. They request literature and computations, then report progress, changes to assumptions and next actions. Human scientists can introduce a conjecture, redirect work or request another check through the coordinator at any stage.

For an important question or mature claim, [pin the shared starting conditions](TORCHBEARER.md#dispatch-through-the-host) before research. A distinct model rederives the result in isolation. The same verifier sees the original argument only after the independent account is frozen. The coordinator returns discrepancies to the researcher; both accounts remain available for inspection. The [optional direction audit](direction-audit.md) is an extension outside the three core roles and the evaluation below.

## Scientific Memory Graph

From 29 September to 19 December 2026 the research index accumulated **13,069 distinct claim IDs**, **592 topics** and **17,494 claim–topic memberships**. Of these claims, **3,077** belonged to multiple topics. Revision counts are separate from claim identities.

In Fig. 2, two topics share an edge if they share a claim ID. Edge weight counts shared IDs, node size counts claims, and colour encodes the fraction shared. The 784 edges connect 274 topics in 15 components; the largest contains 231 topics. Another 318 topics are isolated.

**Figure 2 data:** [claim–topic memberships](../paper/data/memory_memberships.csv), [topics](../paper/data/memory_topics.csv), [weighted edges](../paper/data/memory_edges.csv) and [network statistics](../paper/data/memory_network_stats.json). Anonymized IDs are consistent across tables. Count shared claim IDs once per topic pair; keep isolated topics in the node set.

## Six featured studies (§5)

The paper illustrates the workflow with six open preprints (references 25–30). The [108-work catalogue](https://jiaxu-wen.github.io/Torchbearer/catalogue/) has a broader scope.

1. [The spatial cost of passive quantum storage in three dimensions](https://doi.org/10.5281/zenodo.25376492)
2. [A trace of heat flattens the quantum communication threshold](https://doi.org/10.5281/zenodo.25404300)
3. [Time crystals outliving quantum memory: Sharp locality thresholds for entanglement loss](https://doi.org/10.5281/zenodo.25404304)
4. [Quantum information transmission via hydrodynamic sound](https://doi.org/10.5281/zenodo.25404302)
5. [Two Hawking quanta can veto a soft purifier](https://doi.org/10.5281/zenodo.25404308)
6. [Unused quantum information as a certificate of causal order](https://doi.org/10.5281/zenodo.25404310)

At the manuscript date, complete line-by-line human verification and formal peer review were still outstanding for these preprints. Human scientists assess physical significance, audit derivations before journal publication and take responsibility for published claims. Formal proofs can supplement the mathematical checks.

## Paired evaluation (§6, Fig. 4 and Methods)

**Figure 4 data:** [15 questions](../paper/data/figure4_problems.csv), [60 anonymized scores](../paper/data/figure4_raw.csv) and [group summaries](../paper/data/figure4_means.csv). Pair by `pair_id`; `memory_graph` and `independent_verification` encode the two interventions (0 off, 1 on). These are 30-point experiment data.

The paper evaluates 15 problems in condensed matter, gravitation and cosmology, nonequilibrium statistical physics, quantum information, and foundations of quantum theory and fields. The unit of analysis is the **problem**, with four manuscripts per problem (60 in total).

1. **Fix the inputs.** Use one initial brief per problem and the same researcher model in every condition. The study used GPT-6.3 Astra for coordination and research, GPT-6.2 Sol for independent verification, and Codex with SQLite and scoped read-only MCP knowledge services.
2. **Vary memory (M).** Generate two unverified drafts, one without access to prior research memory and one with access. Use one frozen snapshot for both M+ conditions. Exclude prior conclusions and intermediate derivations for all 15 target problems, retaining related work from the same subfields. Isolate the evaluation outputs from that snapshot.
3. **Vary verification (V) within each draft.** Apply [blinded verification](verification.md) to the corresponding V− draft. Revise only for substantive discrepancies; otherwise retain that draft unchanged. Verification triggered revisions in 11/15 pairs without memory and 13/15 with memory.
4. **Blind the evaluator.** Remove configuration labels, randomize manuscript order within each problem and present all four side by side to the same evaluator, Gemini 4 Neon, from a separate model family. Apply [Appendix A](manuscript-review-rubric.md): originality, physical significance and reliability each range from 0 to 10 in half-point steps. The catalogue's [V2.1 contribution score](theory-scoring-rubric.md) uses a separate 100-point scale.

| Condition | Total / 30, mean ± sample SD | Reliability = 0 |
|---|---:|---:|
| M−V− · baseline | 23.37 ± 4.91 | 3/15 |
| M+V− · memory | 25.60 ± 3.61 | 1/15 |
| M−V+ · verification | 25.83 ± 2.25 | 0/15 |
| M+V+ · both | 26.87 ± 2.14 | 0/15 |

The full system gained **3.50 points** over baseline (95% bootstrap CI +1.60 to +5.53; Holm-adjusted P = 0.010; 12 wins, 2 ties, 1 loss). The Friedman statistic for total score was 21.05 (P = 0.00010). No total or dimension score decreased across the 30 matched verification comparisons.

For each problem, average each factor's two within-level differences to estimate its main effect. The interaction is the verification gain with memory minus that without memory. Reported mean effects on total score: memory +1.63 (raw P = 0.016), verification +1.87 (raw P = 0.00012), interaction −1.20 (raw P = 0.36).

Use exact two-sided Wilcoxon signed ranks, dropping zero differences, averaging tied ranks and enumerating all sign assignments. Apply Holm correction separately to the five total-score contrasts (each intervention versus baseline and both versus each single intervention) and the three full-versus-baseline dimensions. Use unadjusted P values for factorial effects. Resample whole problems 10,000 times for percentile intervals.

**Example (Appendix B).** In the generalized second law problem, matching separate marginals did not restore cross-region correlations, and the draft lacked a bound on late-time backreaction. The revision retained the mean-field inequality, withdrew the unconditional counterexample and left the general question open. Reliability rose from 0 to 9 and total score from 15 to 25.

Memory retrieval and independent derivation cost additional tokens and runtime. Different models can still share errors. The [host workflow](reproducibility.md) and [validation record](validation.md) describe separate framework exercises.
