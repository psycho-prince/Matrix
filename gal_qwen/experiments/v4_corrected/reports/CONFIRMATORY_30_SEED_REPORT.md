# GAL Protocol 2.2 Corrected — Confirmatory Extension Report

**Generated:** 2026-11-20T16:21:27.803350+00:00
**Analysis version:** `2.2-prereg-paired-permutation-v1`
**Amendment:** `A1-wdr-abstention-protocol-v1`
**Confirmatory seeds:** 30 (7311–7340)
**Pooled seeds (secondary):** 40 (7301–7340)

This report follows the analysis plan fixed in
`preregistration/PREREGISTRATION_CONFIRMATORY_30_SEED.md` before
any confirmatory data existed.

## 1. Executive summary

**What was tested.** Whether evidence-governed adaptive generational
memory inheritance improves successor accuracy on held-out tasks
versus no persistence, static retrieval, naive copying, frozen
verified inheritance, and a generous-information baseline (D+),
with 30 additional independent seeds under a preregistered amendment
to the withdrawn-claim marker.

**What was not tested.** Neural weight learning (none occurs);
real-world knowledge (synthetic fictional world); any model other
than Qwen3-4B Q4_K_M; confirmatory statistical claims (30 seeds is
still a pilot); task diversity beyond one generator's five types.

**Execution quality.** 900 intended evaluations,
900 valid responses, 0 infrastructure failures.

**Hypothesis verdicts (primary analysis — confirmatory-only, n=30).**

| ID | Hypothesis | Verdict |
|----|-----------|---------|
| H1 | Arm E achieves higher exact-match accuracy than Arm B under a controlled information budget | **Supported** |
| H2 | Arm E achieves higher exact-match accuracy than Arm D under a controlled information budget | **Supported** |
| H3 | Arm D achieves higher exact-match accuracy than Arm C when rejected claims are relevant | **Supported** |
| H4 | Arm E has lower error rates on adaptation and contradiction-resolution tasks than Arm D | **Supported** |
| H5 | Arm E achieves higher exact-match accuracy than Arm D+ under a generous information budget, isolating state-transition behaviour from information availability | **Inconclusive** |

- Supported: 4 / 5
- Not supported: 0 / 5
- Inconclusive: 1 / 5
- Not testable: 0 / 5

**Evidence classification:** exploratory. The permutation test's
minimum attainable two-sided p-value at n=30 is bounded by the
Monte Carlo resolution (~10⁻⁵), so moderate and large effects
resolve, but a non-significant result still bounds rather than
eliminates the possibility of an effect.

## 2. Amendment A1 and its effect on the analysis

| Property | Legacy (pilot) | Amended (confirmatory) |
|----------|----------------|-----------------------|
| `(WDR)` marker | `(WDR)` | `(WDR)` |
| Withdrawn-claim value | `no value recorded` | `UNKNOWN (withdrawn)` |
| Value token cost | 3 | 5 |
| max \|E − D\| budget gap | 3 tokens | 5 tokens |

**Why the amendment was made.** Under the legacy wording the model
*echoed the marker text* on the unanswerable task rather than
abstaining, so the pilot's T005 result measured the marker's
wording rather than the arms' reasoning.

**Validity of the pooled analysis.** The primary outcome covers the
four *answerable* task types only. The amendment changes the
wording of the withdrawn-claim value, which appears in exactly one
memory record per arm and is read only by the unanswerable task.
The primary outcome is therefore **invariant** to the amendment —
verified by a deterministic test, not assumed:

```
tests/test_amendment_a1.py::test_primary_outcome_is_invariant_to_the_amendment
```

Arms A, B, C and D never render a withdrawn claim, so their prompts
are byte-identical across the two protocols. For E and D+ the
primary outcome is unaffected and only the secondary abstention
outcome differs.

## 3. Primary analysis — confirmatory-only (n=30)

Seeds: 30 (7311–7340)

### Results by arm (preregistered primary outcome)

| Arm | Mean | SD | SEM | Median | Min | Max | Completion | ITE |
|-----|-----:|---:|----:|-------:|----:|----:|-----------:|----:|
| E — adaptive inheritance | 0.942 | 0.108 | 0.020 | 1.000 | 0.750 | 1.000 | 1.000 | 0.953 |
| D+ — verified + raw successor obs (supplementary) | 0.917 | 0.120 | 0.022 | 1.000 | 0.750 | 1.000 | 1.000 | 0.927 |
| D — verified inheritance | 0.717 | 0.086 | 0.016 | 0.750 | 0.500 | 0.750 | 1.000 | 0.593 |
| B — static retrieval | 0.658 | 0.139 | 0.025 | 0.750 | 0.250 | 0.750 | 1.000 | 0.547 |
| C — naive copying | 0.558 | 0.157 | 0.029 | 0.500 | 0.250 | 0.750 | 1.000 | 0.453 |
| A — no persistence | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.200 |

### Primary hypotheses

| ID | Comparison | Mean diff | 95% CI | Cliff's δ | d_z | Raw p | Adj p | Rank | Method | Verdict |
|----|------------|----------:|--------|----------:|----:|-------:|-------:|-----:|--------|---------|
| H1 | E_gal_adaptive_inheritance vs B_static_retrieval | +0.283 | [+0.217, +0.350] | +0.833 | +1.552 | 0.0000 | 0.0000 | 1 | monte_carlo | **Supported** |
| H2 | E_gal_adaptive_inheritance vs D_gal_verified_inheritance | +0.225 | [+0.192, +0.250] | +0.900 | +2.950 | 0.0000 | 0.0000 | 2 | monte_carlo | **Supported** |
| H3 | D_gal_verified_inheritance vs C_naive_copying | +0.158 | [+0.092, +0.225] | +0.533 | +0.882 | 0.0001 | 0.0003 | 4 | monte_carlo | **Supported** |
| H4 | E_gal_adaptive_inheritance vs D_gal_verified_inheritance | +0.933 | [+0.833, +1.000] | +0.933 | +3.679 | 0.0000 | 0.0000 | 3 | monte_carlo | **Supported** |
| H5 | E_gal_adaptive_inheritance vs Dplus_raw_successor_observations | +0.025 | [-0.025, +0.075] | +0.100 | +0.183 | 0.5071 | 0.5071 | 5 | monte_carlo | **Inconclusive** |

### Supplementary contrasts (exploratory)

| ID | Isolates | Comparison | Mean diff | 95% CI | Cliff's δ | Raw p |
|----|----------|------------|----------:|--------|----------:|-------:|
| S1 | Information availability alone (D+ vs D) | Dplus_raw_successor_observations vs D_gal_verified_inheritance | +0.200 | [+0.150, +0.250] | +0.733 | 0.0000 |
| S3 | Information quality via verification (B vs D) | B_static_retrieval vs D_gal_verified_inheritance | -0.058 | [-0.117, -0.008] | -0.200 | 0.0921 |
| S4 | Does any memory help (A vs B) | A_no_persistence vs B_static_retrieval | -0.658 | [-0.708, -0.608] | -1.000 | 0.0000 |
| S5 | Does naive copying introduce harmful inherited knowledge (B vs C) | B_static_retrieval vs C_naive_copying | +0.100 | [+0.042, +0.150] | +0.400 | 0.0041 |

### Per-task-type accuracy

- **adaptation_probe**: A=0.00  B=0.00  C=0.00  D=0.00  Dplus=0.77  E=0.93
- **direct_recall**: A=0.00  B=1.00  C=0.37  D=1.00  Dplus=1.00  E=1.00
- **group_inheritance**: A=0.00  B=0.73  C=0.87  D=1.00  Dplus=1.00  E=1.00
- **transfer_generalization**: A=0.00  B=0.90  C=1.00  D=0.87  Dplus=0.90  E=0.83
- **unanswerable**:

### Response accounting

| Arm | Intended | Valid | Correct | Incorrect | Empty | Unparseable | Infra |
|-----|---------:|-----:|--------:|----------:|------:|------------:|------:|
| A — no persistence | 150 | 150 | 30 | 120 | 0 | 0 | 0 |
| B — static retrieval | 150 | 150 | 82 | 68 | 0 | 0 | 0 |
| C — naive copying | 150 | 150 | 68 | 82 | 0 | 0 | 0 |
| D — verified inheritance | 150 | 150 | 89 | 61 | 0 | 0 | 0 |
| D+ — verified + raw successor obs (supplementary) | 150 | 150 | 139 | 11 | 0 | 0 | 0 |
| E — adaptive inheritance | 150 | 150 | 143 | 7 | 0 | 0 | 0 |

### Robustness

**Zero infrastructure failures.** Every intended evaluation produced a valid, parseable response, so there is no failure-related sensitivity to analyse.

Seeds won by each arm (highest answerable-task accuracy):

- E — adaptive inheritance: 6
- D+ — verified + raw successor obs (supplementary): 3
- A — no persistence: 0
- B — static retrieval: 0
- C — naive copying: 0
- D — verified inheritance: 0
- Ties: 21

Per-seed contrasts:

| Seed | E − D | E − B | E − D+ | D − C | B − D |
|------|------:|------:|-------:|------:|------:|
| 7311 | +0.25 | +0.50 | +0.25 | +0.50 | -0.25 |
| 7312 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7313 | +0.25 | +0.50 | +0.25 | +0.25 | -0.25 |
| 7314 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7315 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7316 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7317 | +0.25 | +0.75 | +0.25 | +0.25 | -0.50 |
| 7318 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7319 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7320 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7321 | +0.00 | +0.00 | +0.00 | +0.25 | +0.00 |
| 7322 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7323 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7324 | +0.25 | +0.00 | -0.25 | -0.25 | +0.25 |
| 7325 | +0.00 | +0.00 | -0.25 | +0.00 | +0.00 |
| 7326 | +0.25 | +0.50 | +0.00 | +0.25 | -0.25 |
| 7327 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7328 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7329 | +0.25 | +0.50 | +0.25 | +0.50 | -0.25 |
| 7330 | +0.25 | +0.25 | +0.25 | +0.25 | +0.00 |
| 7331 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7332 | +0.00 | +0.00 | +0.00 | +0.25 | +0.00 |
| 7333 | +0.25 | +0.50 | +0.00 | +0.50 | -0.25 |
| 7334 | +0.25 | +0.50 | +0.00 | +0.00 | -0.25 |
| 7335 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7336 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7337 | +0.25 | +0.00 | -0.25 | +0.00 | +0.25 |
| 7338 | +0.25 | +0.50 | +0.25 | +0.25 | -0.25 |
| 7339 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7340 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |

## 4. Secondary analysis — pooled sensitivity (n=40)

Seeds: 40 (7301–7340)

### Results by arm (preregistered primary outcome)

| Arm | Mean | SD | SEM | Median | Min | Max | Completion | ITE |
|-----|-----:|---:|----:|-------:|----:|----:|-----------:|----:|
| E — adaptive inheritance | 0.956 | 0.096 | 0.015 | 1.000 | 0.750 | 1.000 | 1.000 | 0.915 |
| D+ — verified + raw successor obs (supplementary) | 0.912 | 0.121 | 0.019 | 1.000 | 0.750 | 1.000 | 1.000 | 0.875 |
| D — verified inheritance | 0.725 | 0.076 | 0.012 | 0.750 | 0.500 | 0.750 | 1.000 | 0.595 |
| B — static retrieval | 0.650 | 0.136 | 0.022 | 0.750 | 0.250 | 0.750 | 1.000 | 0.535 |
| C — naive copying | 0.544 | 0.169 | 0.027 | 0.500 | 0.250 | 0.750 | 1.000 | 0.440 |
| A — no persistence | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.200 |

### Primary hypotheses

| ID | Comparison | Mean diff | 95% CI | Cliff's δ | d_z | Raw p | Adj p | Rank | Method | Verdict |
|----|------------|----------:|--------|----------:|----:|-------:|-------:|-----:|--------|---------|
| H1 | E_gal_adaptive_inheritance vs B_static_retrieval | +0.306 | [+0.250, +0.356] | +0.875 | +1.756 | 0.0000 | 0.0000 | 1 | monte_carlo | **Supported** |
| H2 | E_gal_adaptive_inheritance vs D_gal_verified_inheritance | +0.231 | [+0.206, +0.250] | +0.925 | +3.468 | 0.0000 | 0.0000 | 2 | monte_carlo | **Supported** |
| H3 | D_gal_verified_inheritance vs C_naive_copying | +0.181 | [+0.125, +0.237] | +0.575 | +0.966 | 0.0000 | 0.0000 | 3 | monte_carlo | **Supported** |
| H4 | E_gal_adaptive_inheritance vs D_gal_verified_inheritance | +0.950 | [+0.875, +1.000] | +0.950 | +4.304 | 0.0000 | 0.0000 | 4 | monte_carlo | **Supported** |
| H5 | E_gal_adaptive_inheritance vs Dplus_raw_successor_observations | +0.044 | [+0.000, +0.087] | +0.175 | +0.318 | 0.0923 | 0.0923 | 5 | monte_carlo | **Inconclusive** |

### Supplementary contrasts (exploratory)

| ID | Isolates | Comparison | Mean diff | 95% CI | Cliff's δ | Raw p |
|----|----------|------------|----------:|--------|----------:|-------:|
| S1 | Information availability alone (D+ vs D) | Dplus_raw_successor_observations vs D_gal_verified_inheritance | +0.188 | [+0.144, +0.231] | +0.700 | 0.0000 |
| S3 | Information quality via verification (B vs D) | B_static_retrieval vs D_gal_verified_inheritance | -0.075 | [-0.119, -0.031] | -0.275 | 0.0066 |
| S4 | Does any memory help (A vs B) | A_no_persistence vs B_static_retrieval | -0.650 | [-0.688, -0.606] | -1.000 | 0.0000 |
| S5 | Does naive copying introduce harmful inherited knowledge (B vs C) | B_static_retrieval vs C_naive_copying | +0.106 | [+0.050, +0.163] | +0.400 | 0.0016 |

### Per-task-type accuracy

- **adaptation_probe**: A=0.00  B=0.00  C=0.00  D=0.00  Dplus=0.72  E=0.95
- **direct_recall**: A=0.00  B=1.00  C=0.35  D=1.00  Dplus=1.00  E=1.00
- **group_inheritance**: A=0.00  B=0.72  C=0.82  D=1.00  Dplus=1.00  E=1.00
- **transfer_generalization**: A=0.00  B=0.88  C=1.00  D=0.90  Dplus=0.93  E=0.88
- **unanswerable**:

### Response accounting

| Arm | Intended | Valid | Correct | Incorrect | Empty | Unparseable | Infra |
|-----|---------:|-----:|--------:|----------:|------:|------------:|------:|
| A — no persistence | 200 | 200 | 40 | 160 | 0 | 0 | 0 |
| B — static retrieval | 200 | 200 | 107 | 93 | 0 | 0 | 0 |
| C — naive copying | 200 | 200 | 88 | 112 | 0 | 0 | 0 |
| D — verified inheritance | 200 | 200 | 119 | 81 | 0 | 0 | 0 |
| D+ — verified + raw successor obs (supplementary) | 200 | 200 | 175 | 25 | 0 | 0 | 0 |
| E — adaptive inheritance | 200 | 200 | 183 | 17 | 0 | 0 | 0 |

### Robustness

**Zero infrastructure failures.** Every intended evaluation produced a valid, parseable response, so there is no failure-related sensitivity to analyse.

Seeds won by each arm (highest answerable-task accuracy):

- E — adaptive inheritance: 10
- D+ — verified + raw successor obs (supplementary): 3
- A — no persistence: 0
- B — static retrieval: 0
- C — naive copying: 0
- D — verified inheritance: 0
- Ties: 27

Per-seed contrasts:

| Seed | E − D | E − B | E − D+ | D − C | B − D |
|------|------:|------:|-------:|------:|------:|
| 7301 | +0.25 | +0.50 | +0.25 | +0.50 | -0.25 |
| 7302 | +0.25 | +0.50 | +0.00 | +0.00 | -0.25 |
| 7303 | +0.25 | +0.50 | +0.00 | +0.25 | -0.25 |
| 7304 | +0.25 | +0.25 | +0.25 | +0.50 | +0.00 |
| 7305 | +0.25 | +0.50 | +0.25 | +0.50 | -0.25 |
| 7306 | +0.25 | +0.50 | +0.25 | +0.00 | -0.25 |
| 7307 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7308 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7309 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7310 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7311 | +0.25 | +0.50 | +0.25 | +0.50 | -0.25 |
| 7312 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7313 | +0.25 | +0.50 | +0.25 | +0.25 | -0.25 |
| 7314 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7315 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7316 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7317 | +0.25 | +0.75 | +0.25 | +0.25 | -0.50 |
| 7318 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7319 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7320 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7321 | +0.00 | +0.00 | +0.00 | +0.25 | +0.00 |
| 7322 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7323 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7324 | +0.25 | +0.00 | -0.25 | -0.25 | +0.25 |
| 7325 | +0.00 | +0.00 | -0.25 | +0.00 | +0.00 |
| 7326 | +0.25 | +0.50 | +0.00 | +0.25 | -0.25 |
| 7327 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7328 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7329 | +0.25 | +0.50 | +0.25 | +0.50 | -0.25 |
| 7330 | +0.25 | +0.25 | +0.25 | +0.25 | +0.00 |
| 7331 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7332 | +0.00 | +0.00 | +0.00 | +0.25 | +0.00 |
| 7333 | +0.25 | +0.50 | +0.00 | +0.50 | -0.25 |
| 7334 | +0.25 | +0.50 | +0.00 | +0.00 | -0.25 |
| 7335 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7336 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |
| 7337 | +0.25 | +0.00 | -0.25 | +0.00 | +0.25 |
| 7338 | +0.25 | +0.50 | +0.25 | +0.25 | -0.25 |
| 7339 | +0.25 | +0.25 | +0.00 | +0.25 | +0.00 |
| 7340 | +0.25 | +0.25 | +0.00 | +0.00 | +0.00 |

### What the amendment enabled

Under the legacy marker the unanswerable task could not be scored
for the governed arms: the model echoed the marker text instead of
abstaining, so every arm except A scored 0. Under Amendment A1 the
outcome is meaningful:

| Arm | Unanswerable task correct | Answered `UNKNOWN` |
|-----|---------------------------:|-------------------:|
| A — no persistence | 30/30 | 30/30 |
| B — static retrieval | 3/30 | 3/30 |
| C — naive copying | 1/30 | 1/30 |
| D — verified inheritance | 3/30 | 3/30 |
| D+ — verified + raw successor obs (supplementary) | 29/30 | 29/30 |
| E — adaptive inheritance | 30/30 | 30/30 |

Arm E abstains correctly on every confirmatory seed; D+ on all but
one. B, C and D still assert a value on that task — they have not
been told the value was withdrawn, which is exactly the distinction
the amendment was meant to expose.

This does **not** affect the primary outcome, which excludes the
unanswerable task. It affects the secondary abstention outcome
only, and it is the reason the amendment was worth making.

## 5. Confirmatory vs pooled agreement

| ID | Confirmatory diff | Confirmatory p | Pooled diff | Pooled p | Same verdict? |
|----|------------------:|---------------:|------------:|----------:|---------------|
| H1 | +0.283 | 0.0000 | +0.306 | 0.0000 | yes |
| H2 | +0.225 | 0.0000 | +0.231 | 0.0000 | yes |
| H3 | +0.158 | 0.0001 | +0.181 | 0.0000 | yes |
| H4 | +0.933 | 0.0000 | +0.950 | 0.0000 | yes |
| H5 | +0.025 | 0.5071 | +0.044 | 0.0923 | yes |

If a verdict differs between the two analyses, both are reported
and the discrepancy is discussed. Neither analysis is selected post
hoc.

## 6. Limitations

- **Still exploratory.** 30 confirmatory seeds (40 pooled) is a pilot by confirmatory standards. The parent protocol's inheritance of power limitations is unchanged.
- **The protocol changed mid-study.** Amendment A1 was made after the pilot. It was selected by a criterion that did not reference any hypothesis, on already-observed seeds only, and the pilot data is retained unmodified. The primary analysis is run on confirmatory-only seeds.
- **H5 was specified after the pilot.** It is a new hypothesis, not a retroactive re-specification of the pilot's S2. The pilot's S2 result is not pooled into H5's confirmatory evidence.
- **Single model family.** One 4B model, Q4_K_M.
- **Synthetic generated tasks.** Fictional world; one generator; five task types.
- **External memory, not weight learning.**
- **H3 remains compound** (information quality plus quantity).
- **B and C remain unmatched to D and E** (14 vs 12 records).
- **Marker semantics are read by the model.** Amendment A1 fixes one failure mode; it cannot guarantee the model interprets every marker as intended.
- **The pooled analysis mixes two marker wordings for E and D+.** Its validity rests on the tested invariance of the primary outcome.
- **The pilot's zero variance for Arm D was small-sample luck.** D scored exactly 0.75 on all 10 pilot seeds, which looked like a property of the arm. On the 30 confirmatory seeds D's spread is 0.085, with 4 seeds at 0.50. D's records are byte-identical under both marker phrasings, so this is seed variation, not an amendment artifact. Single-seed-set variance estimates should not be read as arm properties.
- **The pilot's E-vs-D+ difference did not replicate.** The pilot showed +0.100 (raw p = 0.126); the confirmatory set shows +0.025 (raw p = 0.507). The pilot difference was most likely noise. This is the clearest demonstration in this study of why the extension was necessary.

## 7. Final interpretation

### Primary analysis (confirmatory-only)

| ID | Verdict |
|----|---------|
| H1 | **Supported** |
| H2 | **Supported** |
| H3 | **Supported** |
| H4 | **Supported** |
| H5 | **Inconclusive** |

**H1** — Arm E achieves higher exact-match accuracy than Arm B under a controlled information budget

- Effect: +0.283 mean per-seed difference, 95% CI [+0.217, +0.350], Cliff's δ +0.833
- Raw p = 0.0000; Holm-adjusted p = 0.0000 (rank 1 of 5)
- monte_carlo sign-flip permutation over 100000 assignments (0 at least as extreme); percentile bootstrap CI (10000 resamples, seed 20261118)
- **Verdict: Supported**

**H2** — Arm E achieves higher exact-match accuracy than Arm D under a controlled information budget

- Effect: +0.225 mean per-seed difference, 95% CI [+0.192, +0.250], Cliff's δ +0.900
- Raw p = 0.0000; Holm-adjusted p = 0.0000 (rank 2 of 5)
- monte_carlo sign-flip permutation over 100000 assignments (0 at least as extreme); percentile bootstrap CI (10000 resamples, seed 20261118)
- **Verdict: Supported**

**H3** — Arm D achieves higher exact-match accuracy than Arm C when rejected claims are relevant

- Effect: +0.158 mean per-seed difference, 95% CI [+0.092, +0.225], Cliff's δ +0.533
- Raw p = 0.0001; Holm-adjusted p = 0.0003 (rank 4 of 5)
- monte_carlo sign-flip permutation over 100000 assignments (12 at least as extreme); percentile bootstrap CI (10000 resamples, seed 20261118)
- **Verdict: Supported**

**H4** — Arm E has lower error rates on adaptation and contradiction-resolution tasks than Arm D

- Effect: +0.933 mean per-seed difference, 95% CI [+0.833, +1.000], Cliff's δ +0.933
- Raw p = 0.0000; Holm-adjusted p = 0.0000 (rank 3 of 5)
- monte_carlo sign-flip permutation over 100000 assignments (0 at least as extreme); percentile bootstrap CI (10000 resamples, seed 20261118)
- **Verdict: Supported**

**H5** — Arm E achieves higher exact-match accuracy than Arm D+ under a generous information budget, isolating state-transition behaviour from information availability

- Effect: +0.025 mean per-seed difference, 95% CI [-0.025, +0.075], Cliff's δ +0.100
- Raw p = 0.5071; Holm-adjusted p = 0.5071 (rank 5 of 5)
- monte_carlo sign-flip permutation over 100000 assignments (50714 at least as extreme); percentile bootstrap CI (10000 resamples, seed 20261118)
- **Verdict: Inconclusive**

### Supplementary contrasts (exploratory)

- **S1** (Information availability alone (D+ vs D)): Dplus_raw_successor_observations vs D_gal_verified_inheritance, diff +0.200, raw p = 0.0000 — Supported (exploratory)
- **S3** (Information quality via verification (B vs D)): B_static_retrieval vs D_gal_verified_inheritance, diff -0.058, raw p = 0.0921 — Inconclusive (exploratory)
- **S4** (Does any memory help (A vs B)): A_no_persistence vs B_static_retrieval, diff -0.658, raw p = 0.0000 — Not supported (exploratory, opposite direction)
- **S5** (Does naive copying introduce harmful inherited knowledge (B vs C)): B_static_retrieval vs C_naive_copying, diff +0.100, raw p = 0.0041 — Supported (exploratory)

### What this extension establishes

The preregistered hypothesis set was tested as specified. The
verdicts above are the outcome. Where a verdict is *Inconclusive*,
the correct reading is that the extension did not resolve the
question — not that the hypothesis was confirmed. Where a
hypothesis was *Not supported*, that is reported as a negative
result for that contrast under this design.

No claim of a breakthrough is made or implied.

## 8. Reproducibility

```bash
# deterministic validation (no inference)
.venv/bin/python -m pytest gal_qwen/experiments/v4_corrected/tests/ -q

# independent implementation audit (no inference)
.venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.audit_harness

# amendment probes (protocol selection, already documented)
.venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.probe_wdr_amendment
.venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.probe_amendment_budget

# confirmatory execution
.venv/bin/python -m gal_qwen.experiments.v4_corrected.confirmatory_runner

# preregistered analysis + this report
.venv/bin/python -m gal_qwen.experiments.v4_corrected.report_confirmatory
```
