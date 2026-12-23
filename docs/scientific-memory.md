# Scientific Memory Graph

Scientific Memory Graph connects scientific statements to the arguments,
calculations, independent checks and human assessments on which they depend.
The unit is an exact claim revision. A stable claim identity groups its successive
revisions; topics offer several ways to find the same record.

The [system paper](system-paper.md#scientific-memory-graph) reports the
historical research graph. Each new project starts with an empty database.
New project findings carry `domain_of_validity` and the framework version
at registration. Verification events record the version at each stage.
Use compute `environment` for tool versions and cite the exact literature
reading by artifact ID. Earlier records retain their original fields.

## Nodes and relations

| Node | Retained information |
|---|---|
| Claim | Stable scientific-statement identity |
| Claim revision | Statement, assumptions, validity domain, outcome, software version and pinned prerequisites |
| Evidence | Immutable artifact identity, digest and origin |
| Verification | Independent-account digest, responsible agents and comparison |
| Topic | Research question or thematic view |
| Human review | Exact-version correctness assessment, physical interpretation and disclosure decision |

| Directed relation | Meaning |
|---|---|
| Revision → claim: `revision_of` | Identify the statement to which a revision belongs |
| New revision → older revision: `supersedes` | Retain the preceding statement and evidence |
| Revision → evidence: `supported_by` | Locate the basis of a scientific statement |
| Revision → prerequisite revision: `depends_on` | Record the exact scientific premise used |
| Revision → topic: `in_topic` | Make one record available through several topics |
| Revision → evidence: `background_only` | Non-supporting references for comparison or correction |
| Revision → verification: `verified_by` | Attach the completed independent comparison |
| Verification → evidence | Distinguish `independent_account` from `original_argument` |
| Revision → human review: `reviewed_by` | Attach the final human scientific assessment |

Topic links support navigation; dependency links identify scientific premises.
Retained assumptions help an agent assess whether a relation applies to a new
problem.

[Literature contribution cards](contribution-cards.md) preserve the scientific
content and evidence of external papers, together with their relation to current
research. Cards remain source records with their own identities; internal claim
revisions record what the project derives from or adds to those sources.

## Write and revise

`record_claim` stores the claim and graph relations in one transaction. It
checks evidence artifacts, matches completed verification cases to their assigned
claim targets, resolves prerequisite identities to exact revisions, and appends
the next revision. Set `target_claim` when opening a case as described in
[independent verification](verification.md). A dependency may explicitly specify `{"id": "lemma", "revision": 2}`;
a bare identity is pinned to its current revision on insertion.

The `outcome` can represent a supported or conditional statement, a counterexample,
an informative failure, an unresolved question or a correction. A failed attempt
retains the conditions tested and the obstruction encountered. It remains
searchable alongside successful work. Each revision retains its dependency
links, preserving the basis of downstream arguments.

### Reuse policy

Only `supported` with a matching completed independent verdict can serve as an
established premise. The same rule applies to each ancestor and to manuscript
bases. A counterexample to a proposed claim records a failed attempt. Recheck
conditional results as explicit restricted statements. A stale comparison
remains in the historical record; it cannot authorize reuse. Human approval
for a reviewed export is an additional requirement.

Do not cite `claim:ID:REVISION` as evidence without the corresponding dependency.
Declare non-supporting references as `background`. In `find_memory`, consult
`usable_as_premise` as well as `needs_recheck`, including on legacy records.
[Live scoped retrieval](../mcp/README.md#live-scoped-cross-project-memory) exposes
approved cross-project statements and literature readings to other projects.

## Read the graph

In an initialized project the coordinator can use MCP directly:

- `browse_topics(query, limit, offset)` lists topic names and counts of current
  claims and originating research lines. Follow `next_offset` for more.
- `find_memory(query="", topics=["transport", "symmetry"])` intersects the
  two topic sets and returns the latest revisions with verification and
  recheck status. Omit `topics` to include papers, calculations and files.
- `trace_claim(claim_id, revision)` follows evidence and verification;
  `view="impact"` follows dependent claims in reverse. Inspect `truncated`
  before assuming the returned subgraph covers the question.

Drafting jobs receive exact claim artifacts through `queue_work.materials`.
A change in a claim or a transitive premise prevents selecting that draft as
`manuscript.md` until the author updates it against current evidence. The
private archive retains earlier results and includes `manuscript-evidence.json`
for the selected draft. The link is between the assignment and the supplied
claims; the author checks how each statement is used in the text.

`ScientificMemoryGraph` provides:

- `evidence_trace`: follow prerequisites, supporting evidence and checks from a
  specific statement, returning the actual records that support it;
- `affected_by`: follow dependencies in reverse to find arguments that may need
  reassessment after a prerequisite changes;
- `shared_claims`: find latest revisions indexed in two topics without storing
  separate copies;
- `traverse`: inspect typed relations within explicit depth and node bounds.

Traversal reports when bounds truncate its output. Typed node and edge tables
share the SQLite database with scientific records. Queries return provenance
for scientific assessment.

```bash
python examples/graph_demo.py --state .torchbearer/graph.sqlite
torchbearer graph --state .torchbearer/graph.sqlite
torchbearer trace --state .torchbearer/graph.sqlite --claim downstream-result
torchbearer impact --state .torchbearer/graph.sqlite --claim shared-lemma --revision 1
```

These commands are host/coordinator operations. Worker-facing graph access must
pass `allowed_node_ids` to `snapshot` or `traverse`; both nodes and edges are
filtered by that scope. The host must keep original arguments and linked
verification evidence outside a blinded verifier's node allowlist. The trusted
host owns human-review and graph state.

## Reviewed export

Agent checks and human assessments are separate node types. Claims remain
available for internal investigation before human review. The `export-reviewed` command
requires a human assessment of correctness, physical meaning and disclosure for
the exact claim revision and its prerequisite closure. See
[human-review.md](human-review.md). The formats are described in
`schemas/records.schema.json` and `schemas/memory-graph.schema.json`.
