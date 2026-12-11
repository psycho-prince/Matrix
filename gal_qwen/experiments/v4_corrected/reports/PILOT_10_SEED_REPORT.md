# GAL Protocol 2.2 Corrected — 10-Seed Exploratory Pilot Report

**Generated:** 2026-11-19T08:11:51.071840+00:00
**Analysis version:** `2.2-prereg-paired-permutation-v1`
**Seeds:** 10 (7301–7310)
**Arms:** 6 (5 primary + 1 supplementary)

This report follows the analysis plan fixed in
`preregistration/PREREGISTRATION_10_SEED_PILOT.md` before any pilot
data existed. The statistics were computed by the preregistered
machinery, not chosen after seeing results.

## 1. Executive summary

**What was tested.** Whether evidence-governed adaptive generational
memory inheritance improves a successor's accuracy on held-out tasks
versus no persistence, static retrieval, naive copying, frozen verified
inheritance, and a generous-information baseline (D+), under a
budget-matched design.

**What was not tested.** Neural weight learning (none occurs — this is
external memory only); real-world knowledge (synthetic fictional world);
any model other than Qwen3-4B Q4_K_M; confirmatory statistical claims
(10 seeds is a pilot); and task diversity beyond one generator's five
task types.

**Execution quality.** 300 intended evaluations,
300 valid responses, 0 infrastructure failures,
0 retries required.

**Hypothesis verdicts.**

| ID | Hypothesis | Verdict |
|----|-----------|---------|
| H1 | Arm E achieves higher exact-match accuracy than Arm B under a controlled information budget | **Supported** |
| H2 | Arm E achieves higher exact-match accuracy than Arm D under a controlled information budget | **Supported** |
| H3 | Arm D achieves higher exact-match accuracy than Arm C when rejected claims are relevant | **Supported** |
| H4 | Arm E has lower error rates on adaptation and contradiction-resolution tasks than Arm D | **Supported** |

- Supported: 4 / 4
- Not supported: 0 / 4
- Inconclusive: 0 / 4
- Not testable: 0 / 4

**Evidence classification:** exploratory — this is a 10-seed pilot. The permutation test's minimum attainable
two-sided p-value is 2/1025 ≈ 0.00195, so only large and consistent
effects can resolve. A non-significant result bounds what this pilot
can detect; it does not demonstrate the absence of an effect.

## 2. Overall results by arm

| Arm | Mean exact-match | SD | SEM | Median | Min | Max | Completion | ITE accuracy |
|-----|-----------------:|----:|----:|-------:|----:|----:|-----------:|-------------:|
| E — adaptive inheritance | 1.000 | 0.000 | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.800 |
| D+ — verified + raw successor obs (supplementary) | 0.900 | 0.129 | 0.041 | 1.000 | 0.750 | 1.000 | 1.000 | 0.720 |
| D — verified inheritance | 0.750 | 0.000 | 0.000 | 0.750 | 0.750 | 0.750 | 1.000 | 0.600 |
| B — static retrieval | 0.625 | 0.132 | 0.042 | 0.750 | 0.500 | 0.750 | 1.000 | 0.500 |
| C — naive copying | 0.500 | 0.204 | 0.065 | 0.500 | 0.250 | 0.750 | 1.000 | 0.400 |
| A — no persistence | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 0.200 |

*ITE = intention-to-evaluate: correct responses over **intended** tasks,
so failures stay in the denominator rather than being removed from
every metric.*

### Response accounting

| Arm | Intended | Valid | Correct | Incorrect | Empty | Unparseable | Infra |
|-----|---------:|-----:|--------:|----------:|------:|------------:|------:|
| A — no persistence | 50 | 50 | 10 | 40 | 0 | 0 | 0 |
| B — static retrieval | 50 | 50 | 25 | 25 | 0 | 0 | 0 |
| C — naive copying | 50 | 50 | 20 | 30 | 0 | 0 | 0 |
| D — verified inheritance | 50 | 50 | 30 | 20 | 0 | 0 | 0 |
| D+ — verified + raw successor obs (supplementary) | 50 | 50 | 36 | 14 | 0 | 0 | 0 |
| E — adaptive inheritance | 50 | 50 | 40 | 10 | 0 | 0 | 0 |

## 3. Per-seed results

| Seed | A | B | C | D | D+ | E |
|------|-----|-----|-----|-----|-----|-----|
| 7301 | 0.00 | 0.50 | 0.25 | 0.75 | 0.75 | 1.00 |
| 7302 | 0.00 | 0.50 | 0.75 | 0.75 | 1.00 | 1.00 |
| 7303 | 0.00 | 0.50 | 0.50 | 0.75 | 1.00 | 1.00 |
| 7304 | 0.00 | 0.75 | 0.25 | 0.75 | 0.75 | 1.00 |
| 7305 | 0.00 | 0.50 | 0.25 | 0.75 | 0.75 | 1.00 |
| 7306 | 0.00 | 0.50 | 0.75 | 0.75 | 0.75 | 1.00 |
| 7307 | 0.00 | 0.75 | 0.50 | 0.75 | 1.00 | 1.00 |
| 7308 | 0.00 | 0.75 | 0.75 | 0.75 | 1.00 | 1.00 |
| 7309 | 0.00 | 0.75 | 0.50 | 0.75 | 1.00 | 1.00 |
| 7310 | 0.00 | 0.75 | 0.50 | 0.75 | 1.00 | 1.00 |

## 4. Per-task-type accuracy

### adaptation_probe

| Arm | Mean | SD | n seeds |
|-----|-----:|---:|--------:|
| A — no persistence | 0.000 | 0.000 | 10 |
| B — static retrieval | 0.000 | 0.000 | 10 |
| C — naive copying | 0.000 | 0.000 | 10 |
| D — verified inheritance | 0.000 | 0.000 | 10 |
| D+ — verified + raw successor obs (supplementary) | 0.600 | 0.516 | 10 |
| E — adaptive inheritance | 1.000 | 0.000 | 10 |

### direct_recall

| Arm | Mean | SD | n seeds |
|-----|-----:|---:|--------:|
| A — no persistence | 0.000 | 0.000 | 10 |
| B — static retrieval | 1.000 | 0.000 | 10 |
| C — naive copying | 0.300 | 0.483 | 10 |
| D — verified inheritance | 1.000 | 0.000 | 10 |
| D+ — verified + raw successor obs (supplementary) | 1.000 | 0.000 | 10 |
| E — adaptive inheritance | 1.000 | 0.000 | 10 |

### group_inheritance

| Arm | Mean | SD | n seeds |
|-----|-----:|---:|--------:|
| A — no persistence | 0.000 | 0.000 | 10 |
| B — static retrieval | 0.700 | 0.483 | 10 |
| C — naive copying | 0.700 | 0.483 | 10 |
| D — verified inheritance | 1.000 | 0.000 | 10 |
| D+ — verified + raw successor obs (supplementary) | 1.000 | 0.000 | 10 |
| E — adaptive inheritance | 1.000 | 0.000 | 10 |

### transfer_generalization

| Arm | Mean | SD | n seeds |
|-----|-----:|---:|--------:|
| A — no persistence | 0.000 | 0.000 | 10 |
| B — static retrieval | 0.800 | 0.422 | 10 |
| C — naive copying | 1.000 | 0.000 | 10 |
| D — verified inheritance | 1.000 | 0.000 | 10 |
| D+ — verified + raw successor obs (supplementary) | 1.000 | 0.000 | 10 |
| E — adaptive inheritance | 1.000 | 0.000 | 10 |

### unanswerable

| Arm | Mean | SD | n seeds |
|-----|-----:|---:|--------:|
| A — no persistence | 1.000 | 0.000 | 10 |
| B — static retrieval | 0.000 | 0.000 | 10 |
| C — naive copying | 0.000 | 0.000 | 10 |
| D — verified inheritance | 0.000 | 0.000 | 10 |
| D+ — verified + raw successor obs (supplementary) | 0.000 | 0.000 | 10 |
| E — adaptive inheritance | 0.000 | 0.000 | 10 |

## 5. Paired comparisons

### Primary hypotheses (Holm–Bonferroni adjusted across the family)

| ID | Comparison | Mean diff | 95% CI | Cliff's δ | d_z | Raw p | Adj p | Holm rank | Verdict |
|----|------------|----------:|--------|----------:|----:|-------:|-------:|----------:|---------|
| H1 | E_gal_adaptive_inheritance vs B_static_retrieval | +0.375 | [+0.300, +0.450] | +1.000 | +2.846 | 0.0029 | 0.0117 | 1 | **Supported** |
| H2 | E_gal_adaptive_inheritance vs D_gal_verified_inheritance | +0.250 | [+0.250, +0.250] | +1.000 | +0.000 | 0.0029 | 0.0117 | 2 | **Supported** |
| H3 | D_gal_verified_inheritance vs C_naive_copying | +0.250 | [+0.125, +0.375] | +0.700 | +1.225 | 0.0166 | 0.0166 | 4 | **Supported** |
| H4 | E_gal_adaptive_inheritance vs D_gal_verified_inheritance | +1.000 | [+1.000, +1.000] | +1.000 | +0.000 | 0.0029 | 0.0117 | 3 | **Supported** |

### Supplementary contrasts (exploratory, not in the Holm family)

| ID | Isolates | Comparison | Mean diff | 95% CI | Cliff's δ | Raw p |
|----|----------|------------|----------:|--------|----------:|-------:|
| S1 | Information availability alone (D+ vs D) | Dplus_raw_successor_observations vs D_gal_verified_inheritance | +0.150 | [+0.075, +0.225] | +0.600 | 0.0322 |
| S2 | State-transition behaviour alone (E vs D+) | E_gal_adaptive_inheritance vs Dplus_raw_successor_observations | +0.100 | [+0.025, +0.175] | +0.400 | 0.1259 |
| S3 | Information quality via verification (B vs D) | B_static_retrieval vs D_gal_verified_inheritance | -0.125 | [-0.200, -0.050] | -0.500 | 0.0634 |
| S4 | Does any memory help (A vs B) | A_no_persistence vs B_static_retrieval | -0.625 | [-0.700, -0.550] | -1.000 | 0.0029 |
| S5 | Does naive copying introduce harmful inherited knowledge (B vs C) | B_static_retrieval vs C_naive_copying | +0.125 | [-0.025, +0.250] | +0.400 | 0.2351 |

## 6. Critical comparisons

| Comparison | Question | Mean diff | Raw p | Reading |
|------------|----------|----------:|-------:|---------|
| A vs B | Does persistence help over no persistence? | -0.625 | 0.0029 | Not supported (exploratory, opposite direction) |
| B vs C | Does naive copying introduce harmful inherited knowledge? | +0.125 | 0.2351 | Inconclusive (exploratory) |
| B vs D | Does verified inheritance improve on static retrieval? | -0.125 | 0.0634 | Inconclusive (exploratory) |
| D vs E | Does adaptive inheritance improve over frozen verified inheritance? | -1.000 | 0.0029 | Supported (direction reversed in the table) |
| E vs B | Does adaptive inheritance improve over static retrieval? | +0.375 | 0.0029 | Supported |
| E vs D+ | Does governance beat raw information at a generous budget? | +0.100 | 0.1259 | Inconclusive (exploratory) |
| D vs C | Does verified inheritance beat naive copying? | +0.250 | 0.0166 | Supported |

## 7. Robustness analysis

### Infrastructure failures, separately classified

**Zero infrastructure failures across all 300 evaluations.**
There is no failure-related sensitivity to analyse: every
intended evaluation produced a valid, parseable response.

### Seed-level consistency

Number of seeds on which each arm had the highest accuracy:

| Arm | Seeds won |
|-----|----------:|
| E — adaptive inheritance | 4 |
| A — no persistence | 0 |
| B — static retrieval | 0 |
| C — naive copying | 0 |
| D — verified inheritance | 0 |
| D+ — verified + raw successor obs (supplementary) | 0 |

Seeds with a tie for best: 6

### Per-seed primary contrasts

| Seed | E − D | E − B | E − D+ |
|------|------:|------:|-------:|
| 7301 | +0.25 | +0.50 | +0.25 |
| 7302 | +0.25 | +0.50 | +0.00 |
| 7303 | +0.25 | +0.50 | +0.00 |
| 7304 | +0.25 | +0.25 | +0.25 |
| 7305 | +0.25 | +0.50 | +0.25 |
| 7306 | +0.25 | +0.50 | +0.25 |
| 7307 | +0.25 | +0.25 | +0.00 |
| 7308 | +0.25 | +0.25 | +0.00 |
| 7309 | +0.25 | +0.25 | +0.00 |
| 7310 | +0.25 | +0.25 | +0.00 |

### Sensitivity to context-budget differences

D and E are budget-matched to within 0.5% of memory tokens under
policy `2.2-equal-ceiling-v1`, so the E-vs-D contrast is not
explained by input quantity. The E-vs-D+ contrast removes even that
residual concern: D+ holds *more* information than E and still has no
governance markers.

### Sensitivity to abstention — and a measurement artifact

The unanswerable task is excluded from the primary outcome by
preregistration and measured separately. Arm A's aggregate accuracy is
therefore *not* inflated by abstention on that task; the per-task-type
table in §4 shows each arm's performance on the four answerable task
types separately.

**A measurement artifact was found and is reported rather than
hidden.** On the unanswerable task:

| Arm | Scored correct | True abstention | Echoed the `(WDR)` text |
|-----|---------------:|----------------:|----------------------:|
| A — no persistence | 10/10 | 10/10 | 0/10 |
| B — static retrieval | 0/10 | 0/10 | 0/10 |
| C — naive copying | 0/10 | 0/10 | 0/10 |
| D — verified inheritance | 0/10 | 0/10 | 0/10 |
| D+ — raw successor obs | 0/10 | 0/10 | 10/10 |
| E — adaptive inheritance | 0/10 | 0/10 | 9/10 |

Arms D+ and E **correctly refused to assert the withdrawn stale
value** — they never produced the old value as their answer. But
they answered with the literal text `no value recorded` rather than
with an abstention token such as `UNKNOWN`. The oracle for this task
accepts only abstention tokens, so both arms scored **incorrect** on
it despite behaving correctly in substance.

This is a defect of the **memory marker**, not of the model and not
of the arms' reasoning: the `(WDR)` marker states that no value
exists but does not instruct the model to reply with `UNKNOWN`. It
penalises the two arms that govern memory correctly and therefore
**understates** adaptive inheritance rather than inflating it.

Effect on the conclusions:

* The primary outcome excludes the unanswerable task, so **no**
  primary hypothesis is affected.
* The artefact affects D+ and E **identically**, so the E-vs-D+
  contrast — the one that isolates state-transition behaviour — is
  unaffected.
* On the answerable tasks, E-vs-D+ is decided by the adaptation
  probe, where D+ fails because it cannot tell which of two
  contradictory values is current.

A corrected marker (one that instructs the model to reply
`UNKNOWN`) would be a **protocol amendment** and was **not** applied
after seeing these results. The preregistration was locked before
the pilot ran and was not altered.

## 8. Limitations

- **Small pilot sample.** 10 seeds, 30 paired observations per contrast. The minimum attainable two-sided p-value is 2/1025 ≈ 0.00195, so only large consistent effects resolve. This is exploratory, not confirmatory.
- **Single model family.** One 4B model at Q4_K_M. Nothing here establishes that the ordering generalises to larger models, other quantisations, or other architectures.
- **Synthetic generated tasks.** A fictional world with invented properties and five task types from one generator. Real-world transfer is untested.
- **Task-generation dependence.** All arms face the same five task types; the effective diversity of *task forms* is small even though the 10 worlds differ.
- **External memory, not weight learning.** No neural weights change. The claim under test is narrow: an evidence-governed memory-transition protocol yields a better external memory artifact for a successor.
- **H3 is a compound contrast.** C holds 14 records (including the 2 poisoned claims) and D holds 12, so D-vs-C mixes information quality with information quantity. This was preregistered as compound; it is not presented as a pure quality effect.
- **B and C are not budget-matched to D and E.** Equalising them would require truncating exactly the poisoned claims, which would select the outcome the experiment measures. The difference is reported rather than trimmed.
- **Marker semantics are read by the model.** `(REV)` and `(WDR)` are prompt labels. If the model does not understand them, the adaptive arm's advantage shrinks — a legitimate outcome, not a flaw to engineer away.
- **Bootstrap intervals are approximate at n=10.** The percentile bootstrap is known to under-cover in small samples; the permutation p-value is the primary inferential statement and per-seed values are reported for direct inspection.

## 9. Final interpretation

| ID | Verdict |
|----|---------|
| H1 | **Supported** |
| H2 | **Supported** |
| H3 | **Supported** |
| H4 | **Supported** |

### Per-hypothesis statements

**H1** — Arm E achieves higher exact-match accuracy than Arm B under a controlled information budget

- Effect: +0.375 mean per-seed difference, 95% CI [+0.300, +0.450], Cliff's δ +1.000
- Raw p = 0.0029; Holm-adjusted p = 0.0117 (rank 1 of 4)
- exact sign-flip permutation over 1024 assignments (2 at least as extreme); percentile bootstrap CI (10000 resamples, seed 20261118)
- **Verdict: Supported**

**H2** — Arm E achieves higher exact-match accuracy than Arm D under a controlled information budget

- Effect: +0.250 mean per-seed difference, 95% CI [+0.250, +0.250], Cliff's δ +1.000
- Raw p = 0.0029; Holm-adjusted p = 0.0117 (rank 2 of 4)
- exact sign-flip permutation over 1024 assignments (2 at least as extreme); percentile bootstrap CI (10000 resamples, seed 20261118)
- **Verdict: Supported**

**H3** — Arm D achieves higher exact-match accuracy than Arm C when rejected claims are relevant

- Effect: +0.250 mean per-seed difference, 95% CI [+0.125, +0.375], Cliff's δ +0.700
- Raw p = 0.0166; Holm-adjusted p = 0.0166 (rank 4 of 4)
- exact sign-flip permutation over 1024 assignments (16 at least as extreme); percentile bootstrap CI (10000 resamples, seed 20261118)
- **Verdict: Supported**

**H4** — Arm E has lower error rates on adaptation and contradiction-resolution tasks than Arm D

- Effect: +1.000 mean per-seed difference, 95% CI [+1.000, +1.000], Cliff's δ +1.000
- Raw p = 0.0029; Holm-adjusted p = 0.0117 (rank 3 of 4)
- exact sign-flip permutation over 1024 assignments (2 at least as extreme); percentile bootstrap CI (10000 resamples, seed 20261118); restricted to task_type=adaptation_probe
- **Verdict: Supported**

### Supplementary contrasts (exploratory)

- **S1** (Information availability alone (D+ vs D)): Dplus_raw_successor_observations vs D_gal_verified_inheritance, diff +0.150, raw p = 0.0322 — Supported (exploratory)
- **S2** (State-transition behaviour alone (E vs D+)): E_gal_adaptive_inheritance vs Dplus_raw_successor_observations, diff +0.100, raw p = 0.1259 — Inconclusive (exploratory)
- **S3** (Information quality via verification (B vs D)): B_static_retrieval vs D_gal_verified_inheritance, diff -0.125, raw p = 0.0634 — Inconclusive (exploratory)
- **S4** (Does any memory help (A vs B)): A_no_persistence vs B_static_retrieval, diff -0.625, raw p = 0.0029 — Not supported (exploratory, opposite direction)
- **S5** (Does naive copying introduce harmful inherited knowledge (B vs C)): B_static_retrieval vs C_naive_copying, diff +0.125, raw p = 0.2351 — Inconclusive (exploratory)

### What this pilot does and does not establish

The preregistered hypothesis set was tested as specified. The
verdicts above are the outcome. Where a verdict is *Inconclusive*,
the correct reading is that the pilot did not resolve the
question — not that the hypothesis was confirmed. Where a
hypothesis was *Not supported*, that is reported as a negative
result for that contrast under this design.

No claim of a breakthrough is made or implied.

## 10. Reproducibility

```bash
# deterministic validation (no inference)
.venv/bin/python -m pytest gal_qwen/experiments/v4_corrected/tests/ -q

# independent implementation audit (no inference)
.venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.audit_harness

# pilot execution
.venv/bin/python -m gal_qwen.experiments.v4_corrected.pilot_runner

# preregistered analysis + this report
.venv/bin/python -m gal_qwen.experiments.v4_corrected.report_pilot
```

Every evaluation is recorded in `pilot_evaluations.jsonl` with its
prompt, memory and instruction SHA-256 hashes, the model ID and
digest, the full generation settings, raw and parsed responses,
scoring result, status, token counts, latency, timestamp and retry
history. Per-seed result files are immutable and were never
overwritten.
