# MATRIX

### A research program for Generational Artificial Life—and, eventually, Artificial Emerging Intelligence

[![Scientific Reproducibility & Audit CI](https://github.com/psycho-prince/Matrix/actions/workflows/reproduce.yml/badge.svg)](https://github.com/psycho-prince/Matrix/actions/workflows/reproduce.yml)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

**What if an intelligent system could outlive any one model, remember what mattered, question what it inherited, and pass forward what it learned?**

Matrix is a research codebase for studying that question. Its central project is **Generational Artificial Life (GAL)**: computational populations whose abilities depend on how information is learned, retained, changed, and transmitted as environments shift.

The long-range vision is **Artificial Emerging Intelligence (AEI)**: intelligence that becomes more capable through the interaction of learning, memory, adaptation, and continuity across generations. AEI is the aspiration guiding this work—not a capability this repository has established. Today, Matrix is a set of simulations, experiments, evaluation tools, and manuscripts for testing small, precise parts of that larger idea.

> **The research direction:** move from models that answer in isolation toward systems whose knowledge has a history—and make every claim about that history testable.

---

## The idea

An agent's answer is only one moment. A learning system also has a past: evidence it encountered, beliefs it revised, knowledge it retained, and information it chose to pass on. GAL treats these processes as experimental variables.

```mermaid
flowchart LR
    E[Changing environment] --> L[Learning and experience]
    L --> M[Memory and selection]
    M --> I[Inheritance into successors]
    I --> C[Cumulative capability]
    C --> E
    V[Verification and evaluation] -. measures .-> L
    V -. audits .-> M
    V -. tests .-> C
```

The research asks whether durable, selective inheritance can help agents preserve useful knowledge while remaining able to adapt. It also asks when inherited information becomes a burden: a population can retain too much, forget too quickly, transmit errors, or appear to improve because the experiment leaked its answers.

These are empirical questions. Memory, lineage, and adaptation are not evidence of consciousness, subjective experience, or general intelligence by themselves.

## What Matrix contains

| Area | What it investigates | Where to start |
|---|---|---|
| **GAL simulations** | Agent populations, environmental change, retention, inheritance, and spatial interaction | [`gal/`](gal/), [`gal2/`](gal2/), [`experiments/`](experiments/) |
| **GAL × Qwen** | Generational memory and inheritance strategies evaluated with language-model tasks | [`gal_qwen/`](gal_qwen/) |
| **Leakage-resistant evaluation** | Separate model-facing questions from evaluator-only answers; validate datasets and audit prompts before inference | [`gal_qwen/datasets/`](gal_qwen/datasets/) |
| **AEI foundation** | Provider-independent records for knowledge, evidence, capability, lineage, and auditable state transitions; the foundation itself makes no model calls | [`aei_foundation/`](aei_foundation/), [`aei_foundation/docs/`](aei_foundation/docs/) |
| **Research manuscripts** | Methods, hypotheses, results, limitations, and reproduction scripts | [`manuscripts/`](manuscripts/) |
| **Analysis and audits** | Statistical checks, scientific-claim review, and experiment analysis | [`analysis/`](analysis/), [`docs/`](docs/) |
| **Interactive simulator** | Browser-based exploration of selected GAL dynamics | [Live dashboard](https://psycho-prince.github.io/Matrix/) · [`web_dashboard/`](web_dashboard/) |

### The language-model experiment

The GAL × Qwen work compares distinct memory conditions, including no persistence, static retrieval, naive copying, verified inheritance, and adaptive inheritance. The experiment is designed to ask whether the *way* knowledge is carried forward changes performance—not merely whether a model can answer a question after seeing its answer.

The repository contains several stages of this work. The Protocol 2.1 v3 pipeline keeps model tasks separate from the scoring oracle, validates deterministic datasets, audits for answer leakage, and stops before inference if a hard gate fails. The corrected Protocol 2.2 track adds explicit budget and reporting machinery in [`gal_qwen/experiments/v4_corrected/`](gal_qwen/experiments/v4_corrected/). The GAL 2.3 track has a documented preflight and prior-art review; its proposed 60-seed confirmatory run was marked **NO-GO as designed** in [`research/GAL_23_GO_NO_GO_DECISION.md`](research/GAL_23_GO_NO_GO_DECISION.md). These safeguards and reports support scrutiny; they do not by themselves establish that GAL outperforms a baseline.

The separate AEI foundation package turns part of the long-range vision into software contracts: claims need evidence, capability claims need evaluation records, and lineage changes are auditable. It is a deterministic bookkeeping and validation layer, not an autonomous agent, and it does not establish emergent intelligence.

## Try it

### 1. Set up the Python environment

```bash
git clone https://github.com/psycho-prince/Matrix.git
cd Matrix
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install numpy scipy matplotlib pytest ollama tokenizers
```

The repository includes CPU-based simulations and tests. The language-model experiments additionally require [Ollama](https://ollama.com/) running locally and a model compatible with the selected runner. The default smoke test requests `qwen3:4b`; the corrected Protocol 2.1 v3 runner requests `qwen3:4b-gal`. Change the model in the command or runner to match the model you have installed.

### 2. Run the software checks

```bash
python -m pytest -q
```

Tests check implementation behavior and data contracts. A passing test suite is a software-quality signal; it is not a scientific replication or evidence of emergent intelligence.

### 3. Generate and audit a dataset without loading a model

```bash
python - <<'PY'
from gal_qwen.datasets.generator_v3 import generate_protocol_2_1_v3
from gal_qwen.datasets.validation_v3 import validate_dataset
from gal_qwen.datasets.leakage_auditor_v3 import detect_leakage_v3

dataset = generate_protocol_2_1_v3(seed=7300)
errors = validate_dataset(dataset)
findings = detect_leakage_v3(
    dataset["acquisition"], dataset["verification"],
    dataset["evaluation"], dataset["model_tasks"],
)
actual_leaks = [item for item in findings if item["leakage_type"] == "actual"]
print(f"validation_errors={len(errors)} actual_leaks={len(actual_leaks)}")
if errors or actual_leaks:
    raise SystemExit(1)
PY
```

### 4. Run a local inference smoke test

After Ollama is running and the requested model is installed:

```bash
python -m gal_qwen.smoke_test
```

This checks model availability and a single exact-response inference. It does not run the multi-arm study.

### 5. Run an audited five-arm seed

```bash
python gal_qwen/experiments/five_arm_runner_v3_corrected.py 7300
```

This invokes local inference and writes records under `gal_qwen/experiments/results/`. A single seed is a development run, not a statistical conclusion. Use preregistered multi-seed designs for confirmatory claims, and report all failed or incomplete runs.

### 6. Ask an installed Hermes skill to inspect the repository (optional)

Matrix includes a small wrapper for invoking an already-installed Hermes skill. The skill and its model/provider configuration come from your Hermes installation:

```bash
python scripts/run_agent_skill.py --skill gal-qwen-val --dry-run
python scripts/run_agent_skill.py --skill gal-qwen-val
```

The first command prints the proposed invocation. The second starts the skill-enabled agent. Model inference depends on your local configuration and available hardware.

## A path from GAL toward AEI

AEI is most useful as a research direction when translated into observable abilities. Matrix aims to build toward a sequence of increasingly demanding tests:

1. **Learn:** acquire information from experience and solve tasks the system has not already been shown.
2. **Remember:** preserve useful knowledge beyond the episode in which it was acquired.
3. **Verify:** distinguish supported claims from uncertain, contradictory, or inherited claims.
4. **Adapt:** revise memory when the environment changes, while retaining knowledge that remains useful.
5. **Transmit:** pass selected knowledge to successors with traceable provenance and measurable effects.
6. **Accumulate:** demonstrate reliable improvement across generations under matched data, memory, and compute budgets.
7. **Generalize:** transfer capabilities to new environments, task families, and evaluation settings without relying on leaked answers or a single benchmark.

Each step needs its own controls, baselines, replication, and failure analysis. Completing these tests would establish evidence about specific system capabilities. It would not automatically settle broader questions about intelligence, agency, or experience.

## Scientific standards

The project is strongest when it makes its limits visible. The repository includes negative and qualified results as well as proposed mechanisms. For claims about an experiment, inspect the protocol, analysis code, raw per-run records, and relevant audit notes together.

- **Keep claims proportional to evidence.** Simulation results describe the simulated conditions. Manuscripts in the repository are research manuscripts or preprints unless publication status is independently documented.
- **Compare fairly.** Match task exposure and resource budgets, report the model and environment, and use preregistered seeds for confirmatory analyses.
- **Protect the evaluation boundary.** Keep answers in evaluator-only data, validate evidence references, audit model-facing prompts, and fail closed on detected leakage.
- **Report failures.** Infrastructure errors, empty responses, invalid outputs, and incorrect answers are different outcomes and should remain distinguishable.
- **Treat audits as part of the research.** See [`docs/SCIENTIFIC_CLAIM_AUDIT_2026-11-02.md`](docs/SCIENTIFIC_CLAIM_AUDIT_2026-11-02.md) and [`GDPT_MATHEMATICAL_FEASIBILITY_AUDIT.md`](GDPT_MATHEMATICAL_FEASIBILITY_AUDIT.md) for documented limitations and open issues.
- **Do not infer consciousness from capability.** Matrix does not claim that current agents are conscious or that the present results demonstrate AEI.

## Research library

- [`docs/philosophical-foundations.md`](docs/philosophical-foundations.md) — long-range questions and the distinction between empirical findings and philosophical hypotheses.
- [`aei_foundation/docs/KNOWLEDGE_LIFECYCLE.md`](aei_foundation/docs/KNOWLEDGE_LIFECYCLE.md) — evidence-aware claim states and knowledge transitions.
- [`aei_foundation/docs/CAPABILITY_LIFECYCLE.md`](aei_foundation/docs/CAPABILITY_LIFECYCLE.md) — standards for proposing, demonstrating, reproducing, and invalidating capability claims.
- [`aei_foundation/docs/GENERATION_MODEL.md`](aei_foundation/docs/GENERATION_MODEL.md) — generation snapshots, inheritance, and lineage integrity.
- [`manuscripts/journal_consolidated/`](manuscripts/journal_consolidated/) — consolidated manuscript materials.
- [`manuscripts/paper1/`](manuscripts/paper1/) — capacity and inheritance dynamics.
- [`manuscripts/paper2/`](manuscripts/paper2/) — lossy transmission and retention.
- [`manuscripts/paper3/`](manuscripts/paper3/) — memory economics under environmental change.
- [`manuscripts/paper4/`](manuscripts/paper4/) — generational parameter transmission and continual-learning experiments.

Reproduction scripts are maintained alongside the manuscripts. For example:

```bash
./manuscripts/paper1/reproduce.sh
./manuscripts/paper2/reproduce_paper2.sh
./manuscripts/paper3/reproduce_paper3.sh
./manuscripts/paper4/reproduce_paper4.sh
```

Review each script's requirements and outputs before running it; different research tracks may use different environments and datasets.

## Contributing

Useful contributions include reproducible experiments, stronger baselines, clearer provenance, independent audits, and tests that expose where a hypothesis fails. See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).

When adding a result, include enough information for someone else to trace it: source code, configuration, random seeds, model and environment versions, raw outputs, analysis steps, and known limitations.

## License and citation

Matrix is released under the [Apache License 2.0](LICENSE). Citation metadata is available in [`CITATION.cff`](CITATION.cff).

---

**The horizon is an intelligence that can inherit without becoming trapped by its inheritance. The work begins with smaller questions—and the discipline to let evidence decide how far the horizon moves.**
