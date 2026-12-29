# Matrix: Generational Artificial Life (GAL)

[![Scientific Reproducibility & Audit CI](https://github.com/psycho-prince/Matrix/actions/workflows/reproduce.yml/badge.svg)](https://github.com/psycho-prince/Matrix/actions/workflows/reproduce.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)

This repository contains software, simulations, research records and manuscripts related to Generational Artificial Life (GAL). It includes multiple research workstreams at different stages of implementation and validation. **A passing workflow or a recorded data hash is not, by itself, evidence that a scientific claim is correct or independently replicated.**

**Author:** Prince T Philip

## Repository status and research boundaries

The research code is distributed across several intentionally distinct branches. In particular, the newer GAL-Qwen v4 / GAL 2.2 / GAL 2.3 / AEI work and the GAL2.1 implementation are not all present on `main`. Do not assume that the default branch contains every current research component.

See [Repository integrity and research-status audit](docs/REPOSITORY_INTEGRITY_AUDIT_2026-12-30.md) for the branch map, evidence boundaries, known inconsistencies, publication-readiness assessment and integration controls.

## Interactive dashboard

The interactive simulator is available at:

https://psycho-prince.github.io/Matrix/

Run the local dashboard:

```bash
python3 web_dashboard/serve.py
```

Then open `http://localhost:8080`.

## Manuscripts and research workstreams

The manuscript folders contain research at different maturity levels. Read the current source and its caveats before relying on a compiled PDF.

- **Paper 1 — Native GAL paired-seed comparison:** a bounded computational comparison of inheritance conditions under the implemented simulation. It is not evidence of open-ended population evolution or held-out generalization.
- **Paper 2 — Lossy transmission reassessment:** the earlier +85.4% lossy-transmission advantage is withdrawn because it is not supported by the currently committed raw summary. The Markdown reassessment must be reconciled with stale LaTeX/PDF artifacts before submission.
- **Paper 3 — Memory Economics:** studies retention, learning rate and capacity under environmental volatility. Conflicting manuscript values and distinct experiment configurations require reconciliation before a unified result is claimed.
- **Paper 4 — Continual learning / Split-MNIST:** a protocol and implementation workstream. Treat it as a protocol, not a completed results paper, until the evaluation and memory-accounting issues are resolved.
- **GAL-Qwen v4 / GAL 2.2:** the strongest completed newer empirical package is on `research/gal-protocol-2.1-audit`. Its conclusions are benchmark- and model-specific; the central E versus D+ governance contrast is inconclusive.
- **GAL 2.3:** currently recorded as **NO-GO**. Do not interpret exploratory preflight results as confirmatory evidence or launch a replacement run without explicit authorization.
- **GAL2 / AEI Foundation:** separate implementation and infrastructure workstreams. A symbolic memory benchmark or passing software tests do not establish autonomous discovery or emergent intelligence.
- **GDPT:** conditional theoretical work; do not present it as a completed novel theorem without closing the stated proof obligations.
- **CMB:** a separate research workstream and outside the scope of the GAL status summary.

## Reproduction and quality checks

The main-branch Python quality workflow compiles and tests the paths explicitly listed in `.github/workflows/quality.yml`. It does not automatically validate components that exist only on other branches.

From the repository root, the main-branch checks can be run with:

```bash
python -m pip install numpy scipy matplotlib pytest
python -m compileall -q gal experiments analysis tests
python -m pytest -q tests/
python analysis/independent_validation.py
```

Individual manuscript reproduction scripts may use different dependencies and configurations. Inspect each script and its documentation before running it. A script completing successfully does not automatically establish that a manuscript's claims match the generated outputs.

## Evidence and integrity policy

- Preserve raw experimental data and historical audit records.
- Report the exact branch/commit, configuration, seed set and artifact behind each numerical claim.
- Distinguish unit testing, arithmetic/ledger audit, reproduction and independent replication.
- Do not describe a hash as scientific verification; it checks integrity against a recorded digest.
- Do not combine results from distinct experiment configurations without explicit justification.
- Do not launch expensive experiments or change preregistered research designs without explicit authorization.

## License

Apache License 2.0. See [LICENSE](LICENSE).
