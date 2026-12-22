# Ask for a source or calculation

Include `material_requests` in a research result if a specific missing input
changes the next step. State what can already be concluded in the ordinary
research fields. Give each request an `id` unique in this response (letters,
digits, `_`, `-`) and a `purpose` identifying the question it would settle.
Only dependent claims wait. Work on independent questions in the meantime.

| `kind` | Other required fields (strings) |
|---|---|
| `main` | `source_id` (canonical DOI, repository identifier or stable URL), `title`, `locator` (where to look) |
| `supplementary` | `source_id` for this attachment, `parent_id` for its article, `title`, `locator` |
| `compute` | `inputs` (exact version or artifact IDs and parameters), `observable` (with units), `checks` (acceptance conditions), `resources` (software, memory, compute and time estimate) |

For a required edition add `version` to a paper or supplement. Omit unknown
versions. Use actual identifiers, not guesses. Specify separate requests for
main text and each essential supplement. Technical conclusions need the relevant
full text or data. A search hit is a lead.

Example field for a computation, to be included alongside `understanding`,
`argument`, `alternatives` and `next_action`:

```json
{
  "material_requests": [
    {
      "id": "gap",
      "kind": "compute",
      "inputs": "Periodic nearest-neighbor hopping, unit rate, N=16,32,64,128",
      "observable": "Smallest nonzero decay rate in inverse hopping times",
      "checks": "Check the conserved mode, sign, and finite-size convergence",
      "resources": "CPU, dense real matrices up to 128 by 128, under 1 GiB",
      "purpose": "Discriminate finite-size rounding from a nonzero limiting gap"
    }
  ]
}
```

On receipt, identify the exact source or calculation and its conditions.
Explain which inference it changes, which alternatives remain and how that
changes the next step. Cite the supplied result and relevant file IDs. If the
input is unsuitable, explain why and request the corrected material separately.
