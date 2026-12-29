# Repository integrity and research-status audit

**Audit baseline:** `main` at `e5ad62b1e81a55bab14a7883c9e1a9d93e7c0abb`  
**Prepared:** 2026-12-30  
**Purpose:** Make the repository's current research and reproducibility status explicit without changing experimental data or scientific conclusions.

## Scope and evidence standard

This document records a static repository review of the branch structure, selected source files, workflows, reports, manuscripts and reproduction scripts. It is not a fresh execution of every experiment, a complete binary-artifact inspection, or an independent scientific replication. Green CI applies only to the paths and tests actually invoked by that workflow.

No experiment was launched and no raw data were modified for this audit.

## Branch topology

The repository contains multiple materially divergent workstreams. They must not be merged wholesale into `main`:

| Branch | Primary scope | Integration note |
|---|---|---|
| `main` | Native GAL, legacy manuscripts, baseline CI | Current default baseline; does not contain the complete newer GAL2 or GAL-Qwen v4 work |
| `research/gal-protocol-2.1-audit` | GAL-Qwen v4, GAL 2.2/2.3 reports, AEI Foundation | Contains newer protocol/reporting work; its README references `gal2/`, which is not present on that branch |
| `research/gal-2.1-memory-grounded-learning` | GAL2 implementation and memory-grounded benchmark | Divergent branch; must be integrated only through reviewed, scoped changes |
| `research/gal-2.0-core` | Earlier GAL2 core | Historical implementation baseline; a passing run here does not validate GAL2.1 |
| `research/gal-native-reproduction` | Native confirmatory reproduction | Separate evidence and artifact lineage; inspect artifacts before claiming independent reproduction |
| `research/canonical-split-mnist-baselines` | Paper 4 continual-learning protocol | Separate protocol workstream |
| `research/cmb-*` | CMB analysis | Separate project; not covered by the GAL scientific assessment |
| `audit/gal2-independent-review-2026-11-09` | GAL2 independent review material | Preserve as audit history |
| `fix/gal2-memory-isolation-lineage` | GAL2 memory-isolation fix | Review and port targeted changes, not the entire branch |

A branch name is not a release or a scientific validation status. Before integration, record the exact source commit, changed paths, test evidence and research impact.

## Main-branch engineering coverage

The current `.github/workflows/quality.yml` compiles `gal`, `experiments`, `analysis` and `tests`, runs `pytest tests/`, and invokes `analysis/independent_validation.py`. It does not test code that exists only on other branches, including the GAL-Qwen v4, GAL2.1 and AEI work. Therefore, the current green result must not be described as validation of those components.

A known branch-specific issue from the prior review: the main-branch GAL-Qwen v3 runner imports `gal_qwen.datasets.validation_v3`, while that module is supplied on `research/gal-protocol-2.1-audit`. Do not cherry-pick only the runner or claim it is executable on main without resolving the import and its dependencies.

## Research status and claim boundaries

### Native GAL / Paper 1

The committed paired-seed evidence reports Generation-10 means of approximately 0.8842 for B-copy and 0.8467 for C-full. The design uses fixed parent-to-child identity mapping and a stationary five-task environment; it is not a population-evolution experiment with fitness-based parent selection, nor does it establish held-out generalization. Describe the result as a bounded computational comparison under the implemented conditions.

### Paper 2

The Markdown reassessment withdraws the earlier +85.4% lossy-transmission advantage because it is not supported by the currently committed raw summary. The LaTeX/PDF artifacts were previously identified as stale relative to that reassessment. Treat the earlier claim as withdrawn until source, raw data, analysis and compiled output are reconciled. Do not submit a stale PDF as the corrected manuscript.

### GAL 2.2 / GAL-Qwen v4

The protocol-branch audit reports a 10-seed pilot plus a 30-seed confirmatory extension (40 seeds / 1,200 evaluations) and no arithmetic discrepancies in its independent ledger check. This is an audit of recorded outputs and calculations, not a fresh independent model replication. The central E versus D+ governance contrast is inconclusive in the confirmatory analysis (reported p approximately 0.508). The defensible conclusion is narrow and benchmark-specific: the tested adaptive external-memory update outperformed the tested static/frozen-memory condition; superiority over raw successor observations was not established.

### GAL 2.3

The current recorded decision is **NO-GO**. The five-seed preflight is exploratory and does not support the proposed ancestry/lineage claim. Keep the experiment blocked until the design has a documented operational treatment, falsifiable estimands, counterexample tests, exact token-budget controls and a reviewed analysis plan. No replacement experiment is authorized by this audit.

### GAL2 and AEI Foundation

GAL2 memory-grounded benchmark code uses a deterministic symbolic executor with a correct rulebook supplied in parent memory. It tests retrieval/composition of inherited records, not autonomous discovery of new rules. Software tests can establish isolation and API invariants; they do not establish memory-caused reasoning or emergent intelligence. AEI Foundation is infrastructure; proposed collective-intelligence functionality must remain labelled proposed until implemented and evaluated.

### Paper 3 — Memory Economics

The Markdown and LaTeX manuscript versions were previously found to disagree on at least one hypervolatile retention value. The provenance result (85.6%) and the multi-regime phase diagram and 90-seed audit are separate configurations, not one unified reproduction. Reconcile each result to an exact script, configuration, seed set and artifact before presenting a combined claim. Do not silently select one conflicting value.

### Paper 4

The Split-MNIST work is a protocol, not a completed result paper. The previously reviewed implementation has fairness and accounting questions: the EWC penalty uses the latest Fisher/anchor rather than cumulative all-task consolidation, and auxiliary state (including GEM reference gradients) is not consistently included in the advertised memory budget. State the implemented variants precisely and measure all auxiliary memory before making a fair budget comparison.

### GDPT

The feasibility audit supports standard observational-equivalence and finite-memory arguments, but multi-generation recurrence depends on additional assumptions and an adequate recursively sufficient summary has not been established. Treat this as conditional theory, not a completed novel theorem.

## Publication-readiness order

1. GAL 2.2 / GAL-Qwen v4: strongest completed empirical evidence package, with narrow claims and the inconclusive E vs D+ result retained.
2. Paper 3: promising research question; reconcile manuscript values and reproduce configurations.
3. Native GAL / Paper 1: bounded paired-seed result; retain design limitations.
4. AEI Foundation: possible software/framework contribution, not evidence of emergent intelligence.
5. Paper 4: protocol only; resolve fairness and memory-accounting issues and run the registered evaluation before results claims.
6. GDPT: conditional theory requiring additional proof.
7. Paper 2: withdrawn claim and stale artifact reconciliation required.
8. GAL 2.3: NO-GO pending design review.

## Required integration and release controls

- Keep GAL, GAL-Qwen, GAL2, AEI and CMB provenance separate until an explicit integration plan exists.
- Add branch-specific CI on each workstream branch; do not infer coverage from main's workflow.
- Every manuscript PDF must be traceably built from its current source and declared toolchain.
- Every reported number must map to a named run/configuration, raw artifact, analysis script and code revision.
- Hashes establish integrity relative to a recorded digest; they do not establish scientific correctness or independent verification.
- Record whether a check is a unit test, arithmetic audit, reproduction, or independent replication. These are not interchangeable.
- Do not launch experiments or alter preregistration without explicit researcher authorization.

## Audit limitations

This document is a status and integration guide, not a substitute for running all tests or re-reading every source file. The 413.9 MB native-GAL Actions artifact was not independently downloaded and parsed during this review. Provider failures reported for the external Hermes P/Q assessment remain unresolved; no completed P/Q result is asserted here. CMB scientific validity was outside scope.
