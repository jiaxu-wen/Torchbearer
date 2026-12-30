# Torchbearer Publications (GitHub Pages)

This directory builds the bilingual static website published at `/Torchbearer/` (English) and `/Torchbearer/zh/` (Chinese).

## Research archive

- **108 public works**: 34 retained studies from the earlier catalogue plus 74 qualifying recent results from the December 15 release (`src/data/recent-works.json`). The [system paper](../docs/system-paper.md) features six preprints and reports a separate 60-manuscript evaluation.
- **Catalogue scores**: [V2.1 contribution scoring (100 points)](../docs/theory-scoring-rubric.md) · [中文细则](../docs/theory-scoring-rubric.zh.md). The [30-point manuscript rubric](../docs/manuscript-review-rubric.md) applies to the system paper experiment only.
- **Inclusion threshold**: In the archive, only works scoring **≥ 50** on internal evaluation were selected (the recent batch uses unrounded V2.1 scores **≥ 55**). Exact scores, versions, source paths, and the 8 five-point histogram bins (`40–80`) are recorded in `release-audit/2026-12-15-release.json`.
- **Unified SVG figures**: All 108 works use clean, scalable 2D vector diagrams (`1200×800` SVG) under `public/figures/`.

## Local development & validation

Requires **Node.js 24+** and `npm`:

```sh
cd website
npm ci
node scripts/validate-catalogue.mjs
npm run build
npm run preview
```

Open the local Astro URL at `/Torchbearer/`. Use `npm run dev` for live editing; `npm run build` outputs the static site to `dist/` with build-time KaTeX math rendering.

## Publications

The English and Chinese homepages list public preprints. The earlier `/publications/` links remain available in both languages. The footer links to the separate research catalogue at `/Torchbearer/catalogue/` or `/Torchbearer/zh/catalogue/`. Each paper has a stable path based on its Zenodo parent ID. The version DOI, date, PDFs and summary refer to the same release. Full texts stay on Zenodo.

The `system` section appears on About, while the other sections appear on Publications. All papers retain their individual pages and sitemap entries.

Revised papers show both the first Zenodo publication date (linked to the first version DOI) and the date of the displayed version. The refresh groups public versions by parent ID and uses Zenodo's version index 1 for the first release. A v1.0.0 entry displays its date only once.

For a new paper, add its **parent** ID to `SECTIONS` in `scripts/refresh-publications.py`. For a revision, leave the ID unchanged. From `website/`, run `python3 scripts/refresh-publications.py` (requires Beautiful Soup 4), review the changes to `src/data/publications.json` against the public records, then build and commit the snapshot. The refresh reads anonymous metadata only; the site build does not call Zenodo. The bilingual navigation, citation metadata and `sitemap.xml` are generated at build time.

## Record structure & editing rules

Each work is a self-contained bilingual record (`en` at top level, `zh` inside `work.zh`):

| Field | Purpose |
| :--- | :--- |
| `title`, `summary` | Study title and plain-language abstract |
| `context`, `interpretation` | Ordered arrays of paragraphs for Introduction and Physical Significance (supports `[1]` or `[1,2]` citations) |
| `methodsText`, `conditions` | Model/methods prose and explicit boundary assumptions (`Scope & Assumptions`) |
| `equation`, `symbols` | LaTeX display equation (rendered via KaTeX) and notation guide |
| `publicDetails` | Optional `{ heading, text }` blocks for specific result discussions |
| `references` | Shared bibliography list (`https://` URLs, retaining original publication titles) |
| `verification` | `human_verified` (displayed as *Human-reviewed* / *已人工审阅*) or `unverified` (no badge) |

- **Figures**: Keep English labels inside SVG files so one figure serves both languages; translate `figureAlt` and `figureCaption` inside `work.zh` (or `src/data/mechanism-figures.json`).
- **Taxonomy**: `src/data/taxonomy.json` groups works by **Field** and **Research area** (sorted by descending count). Works in two areas resolve to the same canonical `/work/TB-Wxxx/` URL. Legacy routes are preserved in `src/data/legacy-work-links.json` and `src/data/legacy-archives.json`.

The homepage lists the Zenodo research preprints. For each published αXiv link in `src/data/alphaxiv.json`, key the entry by Zenodo parent ID. Use `url` for an edition of the same work and include the independent `title` for a related paper. Archive cross-links in `src/lib/publications.js` also use parent IDs; only add a link when the research correspondence is established.

## Collaboration & deployment

- **Contact & theme**: Every page header includes the project email (`wenjiaxu@mail.ustc.edu.cn`, overridable via `PUBLIC_COLLABORATION_EMAIL`), a light/dark theme toggle, and a language switcher that preserves your current study and filter state.
- **GitHub Pages CI**: Pushing changes under `website/` to `main` triggers `.github/workflows/torchbearer-pages.yml`, which builds `website/dist` and deploys automatically.
