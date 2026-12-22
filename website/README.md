# Torchbearer Research Catalogue (GitHub Pages)

This directory builds the bilingual static website published at `/Torchbearer/` (English) and `/Torchbearer/zh/` (Chinese).

## Catalogue overview

- **108 public works**: 34 retained studies from the earlier catalogue plus 74 qualifying recent results from the December 15 release (`src/data/recent-works.json`). The [system paper](../docs/system-paper.md) features six preprints and reports a separate 60-manuscript evaluation.
- **Catalogue scores**: [V2.1 contribution scoring (100 points)](../docs/theory-scoring-rubric.md) · [中文细则](../docs/theory-scoring-rubric.zh.md). The [30-point manuscript rubric](../docs/manuscript-review-rubric.md) applies to the system paper experiment only.
- **Inclusion threshold**: Only works scoring **≥ 50** on internal evaluation are published (the recent batch uses unrounded V2.1 scores **≥ 55**). Exact scores, versions, source paths, and the 8 five-point histogram bins (`40–80`) are recorded in `release-audit/2026-12-15-release.json`.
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
| `verification` | `human_verified` (displayed as *Human-reviewed* / *有人类审阅*) or `unverified` (no badge) |

- **Figures**: Keep English labels inside SVG files so one figure serves both languages; translate `figureAlt` and `figureCaption` inside `work.zh` (or `src/data/mechanism-figures.json`).
- **Taxonomy**: `src/data/taxonomy.json` groups works by **Field** and **Research area** (sorted by descending count). Works in two areas resolve to the same canonical `/work/TB-Wxxx/` URL. Legacy routes are preserved in `src/data/legacy-work-links.json` and `src/data/legacy-archives.json`.

## Collaboration & deployment

- **Contact & theme**: Every page header includes the project email (`wenjiaxu@mail.ustc.edu.cn`, overridable via `PUBLIC_COLLABORATION_EMAIL`), a light/dark theme toggle, and a language switcher that preserves your current study and filter state.
- **GitHub Pages CI**: Pushing changes under `website/` to `main` triggers `.github/workflows/torchbearer-pages.yml`, which builds `website/dist` and deploys automatically.
