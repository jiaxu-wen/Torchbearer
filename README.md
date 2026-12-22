<div align="center">

# 🔥 Torchbearer

**Autonomous theoretical research with persistent memory and blinded verification**

*基于持久记忆与盲核验的自主理论研究*

[![Explore the Research Catalogue](https://img.shields.io/badge/Research%20Catalogue-108%20Works%20(EN)-204e99?style=flat-square)](https://jiaxu-wen.github.io/Torchbearer/)
[![浏览中文成果目录](https://img.shields.io/badge/成果目录-108%20项研究%20(中文)-3d7a74?style=flat-square)](https://jiaxu-wen.github.io/Torchbearer/zh/)

[Research Cycle](#research-cycle) · [Quick Start](#quick-start) · [Repository Layout](#repository-layout) · [Documentation](#documentation)

</div>

**Torchbearer** is a reference framework for autonomous theoretical research. A coordinator manages researchers and independent verifiers through an existing agent host. Research Skills, scoped MCP knowledge services and a persistent execution runtime connect their work to a **Scientific Memory Graph**.

[System paper: workflow, six studies and paired evaluation](docs/system-paper.md) · Jiaxu Wen, Mingzhe Liu and Chang-Kui Duan · 22 December 2026

The public [research catalogue](https://jiaxu-wen.github.io/Torchbearer/) ([中文版](https://jiaxu-wen.github.io/Torchbearer/zh/)) showcases **108 theoretical physics works** across condensed matter, quantum many-body physics, quantum optics, quantum information, statistical physics, particle physics, and gravitation.

---

## Research cycle

<p align="center">
  <img src="assets/research-cycle.svg" alt="Continuous research driven by exchanges between the lead researcher and coordinator, with independent checks of selected claims feeding back into investigation and scientific memory" width="100%">
</p>

1. **Coordinator (`torchbearer-coordinate`)** — Translates human guidance into assignments, manages dependencies, sources and computing budgets, and keeps restricted contexts separate.
2. **Researcher (`torchbearer-research`)** — Chooses questions, models and methods, examines primary sources, derives and computes, then reports progress and next steps.
3. **Independent verifier (`torchbearer-verify`)** — Starts from the same definitions, assumptions and admissible initial evidence in isolation, using different model weights. After freezing the independent derivation, the same verifier sees the original argument and reports discrepancies for correction.

The **Scientific Memory Graph** retains claim revisions, validity domains, evidence, failed paths and assessments. When a premise changes, dependent claims are flagged for re-examination. Human scientists guide research at any stage and verify derivations before journal publication. [Direction audit](docs/direction-audit.md) is an optional extension.

---

## Quick start

### Use your existing Codex CLI or desktop app

In **your own research project**, with Python 3.11+ and Git:

```bash
python3 -m venv .torchbearer/venv
.torchbearer/venv/bin/python -m pip install 'torchbearer-framework[mcp] @ git+https://github.com/jiaxu-wen/Torchbearer.git@main'
.torchbearer/venv/bin/torchbearer init
```

`init` registers a **project MCP server**, installs **five Skills**, and adds
**AGENTS.md + TORCHBEARER.md** to the project root. Reopen the trusted project
in Codex and ask, for example:

> $torchbearer-coordinate Investigate the diffusion spectrum on a finite ring.
> Use local tools, compare the closest precedents and deliver a research package.

Codex runs the agents and tools. Torchbearer retains research lines, resource
requests, receipts, claims, independent comparisons and downstream corrections.
Retain papers, code and computation outputs once; send [scoped assignment
packets](docs/codex.md#sending-an-assignment-outside-the-project) to workers
and collect evidence in a private research archive. The project MCP is for the coordinator only. Independent checks require a
separate isolated context with different model parameters.

[Windows / Linux setup and resumption](docs/codex.md) · [Research protocol](docs/TORCHBEARER.md)

### Try the arithmetic demo

The built-in arithmetic demo runs locally with synthetic agents and **needs no API key**.

```bash
git clone https://github.com/jiaxu-wen/Torchbearer.git
cd Torchbearer
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install .

torchbearer demo --state .torchbearer/demo.sqlite
torchbearer status --state .torchbearer/demo.sqlite
```

The demo runs two research tasks and a two-stage verification, retaining a supported claim and a failed attempt. Re-running reuses completed work. Use a fresh path for the first demo after upgrading: unmarked databases are treated as project data. See [`examples/graph_demo.py`](examples/graph_demo.py) for evidence tracing and revision impact.

### Alternative: run a bounded investigation with configured endpoints

Configure two distinct models using the [deployment guide](docs/reproducibility.md), then run:

```bash
torchbearer research --plan examples/diffusion.json --agents .torchbearer/agents.json \
  --state .torchbearer/research.sqlite --rounds 1 --max-steps 5
```

The coordinator sends the question to a researcher and a separate verifier. It freezes the independent derivation before revealing the researcher's argument for comparison. Increase `--rounds` to feed the findings back into the next revision. The same command resumes interrupted work from SQLite. [Material requests, optional audits and recovery](docs/reproducibility.md#materials-and-direction).

### Use individual Skills

- **Codex**: Open this repository in Codex; it automatically discovers all five Skills in `.agents/skills/` (`$torchbearer-coordinate`, `$torchbearer-research`, `$torchbearer-paper-research`, `$torchbearer-verify`, `$torchbearer-audit`).
- **Claude Code**: Copy `.agents/skills/torchbearer-*` into `.claude/skills/` and invoke them via slash commands (e.g., `/torchbearer-research`).

### Install the scoped MCP knowledge service

```bash
python -m pip install '.[mcp]'
```

See [MCP & Agent Setup](mcp/README.md) to register the stdio server with per-role access scopes.

### Connect custom model workers

- **CLI / JSON workers**: Use the [command backend](docs/command-backend.md) to wrap external agent processes.
- **Python workers**: Implement `AgentBackend.run(agent, task, materials)`. The runtime persists task state in SQLite for restart and recovery.

---

## Repository layout

| Directory | Contents |
| :--- | :--- |
| `src/torchbearer/` | Core Python runtime, coordinator, memory graph, verification workflow, and CLI |
| `website/` | Bilingual Astro static site powering the 108-work GitHub Pages catalogue |
| `.agents/skills/` | Five portable Agent Skills (`coordinate`, `research`, `paper-research`, `verify`, `audit`) |
| `mcp/` | Scoped read-only MCP knowledge server and client configuration examples |
| `docs/` | Architecture, operations, verification, memory graph, and validation guides |
| `schemas/` | JSON schemas for records, audit traces, and the memory graph |
| `examples/` & `tests/` | Runnable demos, synthetic corpus fixtures, and end-to-end test suite |

---

## Scientific memory & validation

- **Research snapshot (19 December 2026)**: the paper reports **13,069 claim identifiers**, **592 topics** and **17,494 memberships**, with 3,077 claims shared across topics. New installations start with an empty project database.
- **[Paired study](docs/system-paper.md)**: across 15 problems and 60 anonymized manuscripts, the mean score rose from **23.37/30** at baseline to **26.87/30** with memory and blinded verification. The catalogue uses a separate 100-point scale.
- **Automated validation**: [Isolated end-to-end CI](https://github.com/jiaxu-wen/Torchbearer/actions/workflows/isolated-e2e.yml) builds a clean wheel and tests the CLI, restart recovery, external workers, and MCP stdio. Details are in the [validation report](docs/validation.md).

---

## Documentation

| Topic | Guides |
| :--- | :--- |
| System & runtime | [Codex setup](docs/codex.md) · [Local protocol](docs/TORCHBEARER.md) · [Bounded runner](docs/reproducibility.md) · [Architecture](docs/architecture.md) · [Operations & recovery](docs/operations.md) · [Command workers](docs/command-backend.md) |
| Research & review | [Independent verification](docs/verification.md) · [Optional direction audit](docs/direction-audit.md) · [Human review](docs/human-review.md) |
| Knowledge & attribution | [Scientific memory](docs/scientific-memory.md) · [Contribution cards](docs/contribution-cards.md) |
| System paper experiment | [Protocol and reported results](docs/system-paper.md) · [30-point manuscript rubric](docs/manuscript-review-rubric.md) · Originality, physical significance and reliability (10 points each) |
| Research catalogue | [100-point contribution rubric (V2.1)](docs/theory-scoring-rubric.md) · [百分制评分细则](docs/theory-scoring-rubric.zh.md) · [31-paper calibration table](docs/theory-calibration-20261217-bands.md) · Originality, physical value, transferability and external testability |
| Integration & website | [Skills & MCP setup](mcp/README.md) · [Pages catalogue guide](website/README.md) · [Validation report](docs/validation.md) |

---

## Why Torchbearer?

Civilization is sustained by a flame passed from one generation to the next: the knowledge we inherit, the questions we ask, and the understanding we leave behind.

Perhaps artificial intelligence — a new kind of intelligence built on silicon rather than carbon — can help carry that flame, preserve what has been learned, and illuminate paths not yet explored. We chose the name **Torchbearer** to express the hope that human and artificial intelligence can work together to carry knowledge forward.

<div align="center">

**Torchbearer** · *Carry the flame of knowledge forward.*

</div>
