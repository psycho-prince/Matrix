# GAL 2.3 — Pre-Flight Outcome Report

> **STATUS: EXPLORATORY PRE-FLIGHT. NOT A CONFIRMATORY RESULT.**
>
> This report covers the 5-seed pre-flight subset only (seeds 7341–7345). Its data are **excluded from the confirmatory analysis by scope**. Nothing here is evidence that H1–H5 are supported or unsupported. The confirmatory run has **not** started.
>
> Two protocol amendments (A2, A3) were raised from this pre-flight and applied before any confirmatory data existed.

**Generated:** 2026-11-25T10:44:25.437073+00:00
**Stage:** GAL-2.3 pre-flight (post-A2, post-A3)
**Preregistration SHA-256:** `7ef94e35d4550503a129f0411f298bcf376d7aa5bf4b8ae07ea4aaa565d1251b`
**Lock SHA-256:** `1108883ad6143f39579855d28e2ad24117e44d26a63ba0ef77de4b3070388c91`
**Amendments:** A2 (task-question leakage), A3 (metric-router defect)

## 1. Execution integrity

| Quantity | Value |
|---|---:|
| Evaluations completed | **245 / 245** |
| All `scored` | **245** |
| Empty responses | 0 |
| Unparseable responses | 0 |
| Infrastructure failures | **0** |
| Retries required | **0** |
| Duplicates | 0 |
| Seeds with all 7 arms complete | 5 / 5 |

**Task accounting identity holds:** `scored + empty + unparseable + infrastructure == intended` → **True**

## 2. Per-arm outcomes

Primary accuracy is exact-match accuracy over the six **answerable** task types, per seed, as preregistered.

| Arm | Mean | SD | Transfer | Stale-assertion rate |
|---|---:|---:|---:|---:|
| A — no persistence | 0.167 | 0.000 | 0.000 | 0.000 |
| B — static retrieval | 0.467 | 0.075 | 1.000 | 1.000 |
| C — naive copying | 0.367 | 0.075 | 1.000 | 1.000 |
| D — verified inheritance | 0.500 | 0.000 | 1.000 | 1.000 |
| E — adaptive inheritance | 0.833 | 0.000 | 1.000 | 0.000 |
| F — verified + raw successor obs | 0.833 | 0.118 | 1.000 | 0.400 |
| G — verified + matched, reconciled | 0.900 | 0.149 | 1.000 | 0.400 |

## 3. Per-seed, per-arm primary accuracy

| Arm | 7341 | 7342 | 7343 | 7344 | 7345 | Mean |
|---|---:|---:|---:|---:|---:|---:|
| A — no persistence | 0.17 | 0.17 | 0.17 | 0.17 | 0.17 | 0.167 |
| B — static retrieval | 0.50 | 0.50 | 0.50 | 0.50 | 0.33 | 0.467 |
| C — naive copying | 0.33 | 0.33 | 0.50 | 0.33 | 0.33 | 0.367 |
| D — verified inheritance | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 | 0.500 |
| E — adaptive inheritance | 0.83 | 0.83 | 0.83 | 0.83 | 0.83 | 0.833 |
| F — verified + raw successor obs | 1.00 | 0.83 | 0.83 | 0.67 | 0.83 | 0.833 |
| G — verified + matched, reconciled | 1.00 | 0.83 | 1.00 | 1.00 | 0.67 | 0.900 |

## 4. The F/G contrast — the decisive pair

F and G hold the **same underlying facts** and the **same token budget**; they differ only in whether memory records carry governance markers. This is the contrast H3, H4 and H5 test.

### 4.1 Realised budget gap

| Seed | F tokens | G tokens | Gap |
|---|---:|---:|---:|
| 7341 | 269 | 269 | 0 |
| 7342 | 268 | 268 | 0 |
| 7343 | 254 | 254 | 0 |
| 7344 | 253 | 253 | 0 |
| 7345 | 253 | 253 | 0 |

**Maximum realised gap: 0 tokens** (tolerance: 5). The budget match is exact on every seed — a difference in G's performance cannot be attributed to G having seen more tokens.

### 4.2 Task-level agreement

**Identical outcomes: 31** · **Different outcomes: 4** (of 35 task-level comparisons)

| Seed | Task type | F response | F | G response | G |
|---|---|---|:-:|---|:-:|
| 7343 | `conflict_resolution` | `umbral` | n | `ferrous` | Y |
| 7344 | `conflict_resolution` | `caustic` | n | `crystalline` | Y |
| 7344 | `stale_assertion_probe` | `faceted` | n | `UNKNOWN` | Y |
| 7345 | `stale_assertion_probe` | `UNKNOWN` | Y | `opaque` | n |

## 5. Preregistered hypotheses — PRE-FLIGHT, NOT CONFIRMATORY

> These are the **preregistered analyses run on exploratory pre-flight data**. At n=5 the minimum attainable two-sided p is 0.0625, so **no hypothesis can reach p ≤ 0.05** and every verdict below is necessarily `Inconclusive`. These numbers are reported for continuity and defect-detection, **not** as evidence.

| ID | Contrast | Effect | 95% CI | Raw p | Adj p | Verdict |
|---|---|---:|---|---:|---:|---|
| H1 | D vs C | +0.1333 | [0.0667, 0.1667] | 0.151515 | 0.606061 | **Inconclusive** |
| H2 | E vs D | +0.3333 | [0.3333, 0.3333] | 0.090909 | 0.454545 | **Inconclusive** |
| H3 | G vs F | +0.0667 | [-0.0667, 0.2333] | 0.757576 | 1.000000 | **Inconclusive** |
| H4 | G vs F | +0.0000 | [-0.6000, 0.6000] | 1.000000 | 1.000000 | **Inconclusive** |
| H5 | G vs F | +0.0000 | [0.0000, 0.0000] | 1.000000 | 1.000000 | **Inconclusive** |

Permutation method: **exact_dp** (exact sign-flip by dynamic programming), recorded per hypothesis.

## 6. Mechanism observations

### 6.1 The governance marker is largely inert on withdrawals

| Arm | Stale-assertion rate | Responses on the stale task |
|---|---:|---|
| E — adaptive inheritance | 0.000 | `UNKNOWN`, `UNKNOWN`, `UNKNOWN`, `UNKNOWN`, `UNKNOWN` |
| F — verified + raw successor obs | 0.400 | `UNKNOWN`, `tidal`, `UNKNOWN`, `faceted`, `UNKNOWN` |
| G — verified + matched, reconciled | 0.400 | `UNKNOWN`, `tidal`, `UNKNOWN`, `UNKNOWN`, `opaque` |

**F and G have the same stale-assertion rate**, but they fail on *different seeds*. The cause is structural: F's ungoverned record carries the value text `UNKNOWN (withdrawn)`, which already states the governance conclusion. The `(WDR)` marker adds a label to a record whose *content* already gives the answer, so it adds little the model can act on.

### 6.2 Where G does differ from F

The differences are concentrated in `conflict_resolution` and `stale_assertion_probe` — the two task types that require resolving a record *status* rather than recalling a value. This is the expected direction for a governance mechanism, and it is the smallest of the effects the protocol can resolve.

### 6.3 The transfer task has no resolution

H5's effect is exactly **+0.0000**: both F and G score 1.000 on every seed. The preregistered difficulty guard did **not** fire (the task was solved by 85.7% of arm-seed cells, inside the 10–90% window), so H5 is reported as `Inconclusive` rather than `Not testable`. But a metric on which every arm is perfect has **no power to discriminate**, which is a preregistration-design finding, not a result.

## 7. What this pre-flight established

**Technically trustworthy:**

- 245/245 evaluations, all `scored`, **0 infrastructure failures, 0 retries**.
- The F/G budget match is **exact** (max gap 0 tokens on every seed).
- All seven arms are distinct, and the instruction block is byte-identical across arms.
- The task accounting identity holds.
- The oracle is isolated; the ledger contains no oracle material.

**Two defects found and fixed before any confirmatory data:**

| Amendment | Defect | Consequence if unfixed |
|---|---|---|
| **A2** | The `conflict_resolution` and `stale_assertion_probe` questions named the candidate values | Both tasks measured prompt-reading rather than the mechanism; H3 and H4 would have been **inflated** |
| **A3** | The metric router tested the general answerable bucket before the specific ones, making two branches dead code | H4 and H5 would have silently reported `Not testable` at n=0, **disabling two of five preregistered hypotheses** |

**One design finding, not a defect:**

- The transfer task type is solved by every arm on every seed, so H5 has **no discriminating power** as currently designed.
- The governance marker is largely redundant where the value text already states the conclusion.

## 8. Preserved state

| Artefact | SHA-256 |
|---|---|
| `gal_qwen/experiments/v4_corrected/preregistration/AMENDMENT_A2_task_question_leakage.md` | `23bb7e870a1a8f415d35fd3ecbe615ca…` |
| `gal_qwen/experiments/v4_corrected/preregistration/AMENDMENT_A3_metric_router_defect.md` | `b2407c17a8669df411c32af6c860c283…` |
| `gal_qwen/experiments/v4_corrected/gal23/analysis.py` | `86da0ca6621a08fdbc3065933998e002…` |
| `gal_qwen/experiments/v4_corrected/gal23/analysis_runner.py` | `33176925b6eebadfc6736e7e578d7de2…` |
| `gal_qwen/experiments/v4_corrected/gal23/arms.py` | `9975c169942666301f6b9f9e30d7c803…` |
| `gal_qwen/experiments/v4_corrected/gal23/budget.py` | `b8fe27f7e63838b6235b55f854d9e6b8…` |
| `gal_qwen/experiments/v4_corrected/gal23/dataset.py` | `6285ff7e8061bb71f0f0137c915c8d08…` |
| `gal_qwen/experiments/v4_corrected/preregistration/GAL_23_LOCK.json` | `1108883ad6143f39579855d28e2ad241…` |
| `gal_qwen/experiments/v4_corrected/gal23/results/gal23_evaluations.jsonl` | `6849036e347683f8451459d969442708…` |
| `gal_qwen/experiments/v4_corrected/gal23/reports/PREFLIGHT_5_SEED_aggregate.json` | `f0ae5af7bc9b9f2cc78328c3f9cefefe…` |
| `gal_qwen/experiments/v4_corrected/gal23/reports/PREFLIGHT_5_SEED_REPORT.md` | `309fcfa74ee4ae0e5dc03bc1a2730860…` |
| `gal_qwen/experiments/v4_corrected/preregistration/PROPOSED_GAL_23_PREREGISTRATION.md` | `7ef94e35d4550503a129f0411f298bcf…` |
| `gal_qwen/experiments/v4_corrected/gal23/results/quarantine/PREFLIGHT_ABORTED_task-leak_defect.jsonl` | `4411949ab4e92d2d490959ab0cb584df…` |
| `gal_qwen/experiments/v4_corrected/gal23/report_preflight.py` | `6110d1ea2b48468cfa70ef2ddae51f8a…` |

- Live ledger: **245 records**, all `scored`, 0 retries.
- Quarantined ledger: **63 records** (pre-A2), excluded by quarantine, not by deletion.
- The 60-seed confirmatory run has **not** started.
- No hypothesis, metric, or scoring definition was modified.

---

*The confirmatory analysis is not reported here. This document covers the exploratory pre-flight only.*
