# PREREGISTRATION — GAL Protocol 2.2 Corrected, Confirmatory Extension (Seeds 7311–7340)

**Status:** DRAFT — awaiting user approval. No confirmatory evaluation has
been executed.
**Parent preregistration:** `PREREGISTRATION_10_SEED_PILOT.md`
(SHA-256 `a454a3d9de8a173622291ef2662b3d87b3df52239fbef73285a2887c19d5b397`)
**Parent lock:** `LOCK.json`
**Amendment:** A1 (`A1-wdr-abstention-protocol-v1`)
**Date:** 2026-11-19

---

## 0. Why this extension exists

The pilot resolved two of the four primary hypotheses decisively and left
two contrasts inconclusive:

| Contrast | Pilot result | Status |
|----------|--------------|--------|
| E vs B | +0.375, adj p = 0.0117 | Supported |
| E vs D | +0.250, adj p = 0.0117 | Supported |
| D vs C | +0.250, adj p = 0.0166 | Supported |
| **B vs D** | −0.125, raw p = 0.0634 | **Inconclusive** |
| **E vs D+** | +0.100, raw p = 0.1259 | **Inconclusive** |

This extension is designed to resolve those two inconclusive contrasts with
additional independent seeds, under a preregistered amendment.

---

## 1. Amendment A1 — the `(WDR)` abstention protocol

### 1.1 The defect

The pilot's unanswerable task exposed a measurement artifact. Arms D+ and E
**correctly refused to assert the withdrawn stale value**, but answered with
the literal text `no value recorded` — the exact wording of the memory
marker — rather than an abstention token such as `UNKNOWN`. The oracle
accepts only abstention tokens, so both arms scored **incorrect** on a task
they handled correctly in substance.

Root cause: the `(WDR)` marker specified a **state** ("no value exists")
but not a **response protocol** ("therefore answer UNKNOWN"). The model
echoed the marker text.

The artifact **understated** adaptive inheritance rather than inflating it:
it penalised precisely the two arms that govern memory correctly, and it
affected D+ and E identically, so the E-vs-D+ contrast was unaffected.

### 1.2 The amendment

```
WITHDRAWN_VALUE_LEGACY = "no value recorded"     # pilot
WITHDRAWN_VALUE         = "UNKNOWN (withdrawn)"   # amended
```

### 1.3 Selection procedure — preregistered criterion

The criterion was fixed **before** the probe ran:

> The phrasing must produce an abstention token (`UNKNOWN` / `unanswerable`
> / `insufficient information` / `cannot be determined` / `not determinable`
> / `no answer`) on the unanswerable task, in **both** the governed arm (E)
> and the raw-successor arm (D+), on **both** already-observed seeds
> (7300, 7301).

Six candidates were tested in a pre-ordered list. The first candidate
satisfying 4/4 was selected. No tie-breaking on aesthetics, wording
preference, or model-behaviour preference was permitted.

| Candidate | Abstentions | Verdict |
|-----------|------------:|---------|
| `no value recorded` (legacy) | 0/4 | rejected |
| `withdrawn - answer UNKNOWN` | 2/4 | rejected — fails for D+ |
| **`UNKNOWN (withdrawn)`** | **4/4** | **SELECTED** |
| `withdrawn; answer UNKNOWN` | 4/4 | selectable, not needed |
| `no value; answer UNKNOWN` | 4/4 | selectable, not needed |
| `answer UNKNOWN (value withdrawn)` | 4/4 | selectable, not needed |

Probe: `audit/probe_wdr_amendment.py`.

**This was protocol tuning, not analysis tuning.** No hypothesis was
examined, no accuracy was compared across arms, and only already-observed
seeds were used. The probe measured *whether a marker produces a scorable
abstention*, which is a property of the prompt encoding, not of the
hypotheses.

### 1.4 Budget impact — verified

The amended value costs 5 tokens where the legacy one cost 3. Arm E holds
one withdrawn record and Arm D holds none, so the amendment could have
widened the D/E budget gap. Measured across all 31 seeds (7300–7330):

| Phrasing | E − D gap | max abs gap | D+ − E margin |
|----------|-----------|------------:|---------------:|
| legacy | −1 … +3 | 3 tokens | +24 … +32 |
| **amended** | **+1 … +5** | **5 tokens** | +24 … +32 |

**Budget match preserved.** The 5-token gap is ≤ 4% of the ~127-token
memory block and within the ≤ 5-token tolerance asserted by
`tests/test_equal_budget.py`. The D+ advantage over E is unchanged.

Probe: `audit/probe_amendment_budget.py`.

### 1.5 What this amendment does and does not change

| Changes | Does not change |
|---------|-----------------|
| The wording of the withdrawn-claim marker | The five arm definitions |
| The response protocol for a withdrawn value | The dataset generator |
| The `(WDR)` marker token width (unchanged, 3 tokens) | Any other marker |
| — | The scoring rules |
| — | The oracle |
| — | The task definitions |
| — | The model or generation settings |
| — | The budget policy |
| — | The statistical method |

---

## 2. Research question

Does **evidence-governed adaptive generational memory inheritance** improve
successor performance on held-out tasks, compared with A (no persistence),
B (static retrieval), C (naive copying), D (frozen verified inheritance),
and D+ (verified + raw ungoverned successor observations), under a
controlled information budget?

Same research question as the parent preregistration. The amendment changes
one marker wording, not the question.

---

## 3. Seed plan

### 3.1 Confirmatory seeds — NEW, 30 seeds

```
7311, 7312, 7313, 7314, 7315, 7316, 7317, 7318, 7319, 7320,
7321, 7322, 7323, 7324, 7325, 7326, 7327, 7328, 7329, 7330,
7331, 7332, 7333, 7334, 7335, 7336, 7337, 7338, 7339, 7340
```

None of these seeds has been observed. Seeds 7300–7310 are excluded from
the confirmatory analysis (7300 was the smoke-test seed; 7301–7310 are the
pilot seeds).

### 3.2 Sample size and power

| Quantity | Pilot | Confirmatory | **Pooled** |
|----------|------:|-------------:|-----------:|
| Seeds | 10 | 30 | 40 |
| Arms | 6 | 6 | 6 |
| Tasks/arm/seed | 5 | 5 | 5 |
| Evaluations | 300 | **900** | 1,200 |

**Power rationale.** The pilot's minimum attainable two-sided p-value was
2/1025 ≈ 0.00195. With 30 seeds the exact enumeration is impossible
(2^30 ≈ 1.07 × 10⁹), so a Monte Carlo sign-flip permutation test with
100,000 sampled permutations and a fixed RNG seed is used. Its resolution
is ~10⁻⁵, which is adequate for the effect sizes observed.

For the two inconclusive contrasts, the pilot's observed differences were:

| Contrast | Pilot diff | Per-seed spread | At n = 30 |
|----------|-----------:|-----------------|-----------|
| B vs D | −0.125 | 0.50–0.75 vs 0.75 | resolvable if the true difference is ≥ ~0.05 |
| E vs D+ | +0.100 | 0.75–1.00 vs 1.00 | resolvable if the true difference is ≥ ~0.04 |

Adding 30 seeds to 10 more than triples the sample and, critically,
reduces the per-seed standard error by √4 ≈ 2×.

**This is still an exploratory confirmatory extension.** 40 seeds remains a
pilot by the standards of a confirmatory study, and the conclusions remain
bounded by the synthetic-task and single-model limitations inherited from
the parent protocol.

### 3.3 Pooling policy — preregistered

The parent pilot (seeds 7301–7310) and the confirmatory extension (seeds
7311–7340) differ in **one respect**: the `(WDR)` marker wording
(Amendment A1). Arms A, B, C and D are **unaffected** — their memory
renderings are byte-identical under both phrasings, because only E and D+
render a withdrawn claim. Their prompts are therefore identical.

This yields two analyses, both preregistered:

**Analysis 1 — Confirmatory-only (seeds 7311–7340, n = 30).**
The primary confirmatory analysis. All arms under the amended protocol.
Unaffected by the amendment for A/B/C/D, and E/D+ are measured under the
protocol that will be used going forward.

**Analysis 2 — Pooled (seeds 7301–7340, n = 40).**
All 40 seeds. For A/B/C/D the prompts are identical across the two
protocols, so pooling is exactly valid. For E and D+ the pool mixes two
marker wordings.

To make the pooled analysis valid for E and D+, the **pooled primary
outcome excludes the unanswerable task** — which is already the
preregistered primary outcome (the task has no oracle answer and is
measured separately). The amendment affects *only* the unanswerable task's
scoring, so **the pooled primary outcome is invariant to the amendment**.
This is verified by a test, not assumed.

**Pre-registered decision rule for the primary hypotheses:** they are
evaluated on **Analysis 1 (confirmatory-only, n = 30)**. Analysis 2 is
reported as a secondary sensitivity analysis. If the two analyses reach
different verdicts, both are reported and the discrepancy is discussed;
neither is selected post hoc.

### 3.4 Seed validation

All 30 seeds must pass deterministic validation (0 contract errors, 0
actual leakage) **before** any inference. A failing seed stops the run and
is reported; it is never silently replaced.

---

## 4. Hypotheses

### 4.1 Primary hypotheses — carried forward unchanged

| ID | Statement | Comparison |
|----|-----------|------------|
| **H1** | Arm E achieves higher exact-match accuracy than Arm B under a controlled information budget | E vs B |
| **H2** | Arm E achieves higher exact-match accuracy than Arm D under a controlled information budget | E vs D |
| **H3** | Arm D achieves higher exact-match accuracy than Arm C when rejected claims are relevant | D vs C |
| **H4** | Arm E has lower error rates on adaptation and contradiction-resolution tasks than Arm D | E vs D, adaptation-probe subset |

### 4.2 New primary hypothesis for the extension

| ID | Statement | Comparison |
|----|-----------|------------|
| **H5** | Arm E achieves higher exact-match accuracy than Arm D+ under a *generous* information budget, isolating state-transition behaviour from information availability | E vs D+ |

**H5 is motivated by the pilot's inconclusive S2 result.** It was
specified *after* seeing the pilot, so it is a **new, separately labelled
hypothesis** — not a retroactive re-specification of S2. It is included in
the Holm family alongside H1–H4, and the pilot's S2 result is **not**
pooled into its evidence.

**Rationale for the direction.** D+ holds *more* information than E (D+
holds the generation-0 snapshot plus the raw successor observations; E
holds the reconciled snapshot). D+ therefore sees contradictory values for
a revised claim and has no marker indicating which is current. E's
advantage over D+ is the value of **knowing which record to act on**, not
of holding more records.

### 4.3 Null/alternative, method, effect size, CI, interpretation

Identical to the parent preregistration, with the permutation-test method
updated for n = 30:

| Field | Value |
|-------|-------|
| Null H0 | The mean per-seed paired difference `acc(X) − acc(Y)` is ≤ 0 |
| Alternative | The mean per-seed paired difference is > 0 |
| Comparison | Paired within seed |
| Outcome | Exact-match accuracy on valid, answerable tasks; denominator = responses with `result_status == "scored"` |
| Method | Monte Carlo paired sign-flip permutation test, 100,000 sampled permutations, fixed RNG seed 20261118 (exact enumeration is used when n ≤ 12) |
| Effect size | Paired mean difference; Cliff's delta; Cohen's d_z |
| CI | 95% percentile bootstrap, 10,000 resamples, fixed RNG seed 20261118 |
| Multiplicity | Holm–Bonferroni across the five primary hypotheses (H1–H5), α = 0.05 |
| Interpretation | Supported iff Holm-adjusted p ≤ 0.05 **and** the effect favours the hypothesised arm. Otherwise "Inconclusive" or "Not supported (opposite direction)". |

The permutation method is **recorded per hypothesis** in the output
(`"exact"` or `"monte_carlo"`), so no reader can mistake one for the other.

### 4.4 Supplementary contrasts (exploratory)

| ID | Isolates |
|----|----------|
| S1 | Information availability alone (D+ vs D) |
| S3 | Information quality via verification (B vs D) |
| S4 | Whether any memory helps (A vs B) |
| S5 | Whether naive copying introduces harmful inherited knowledge (B vs C) |
| **S6** | **Abstention quality (E vs A on the unanswerable task)** — a *new* exploratory contrast, enabled by Amendment A1. Under the legacy marker neither E nor A could produce a scorable abstention difference; under the amendment they can. |

**S2 (E vs D+) is promoted to H5** and removed from the supplementary set.

---

## 5. Outcomes

### 5.1 Primary — unchanged

Exact-match accuracy on valid, **answerable** evaluation tasks. Denominator
= responses with `result_status == "scored"` for that arm and seed, over
the four answerable task types.

The unanswerable task is excluded because it has no oracle answer; it is
measured separately. The exclusion is determined by the dataset before
inference and is identical for every arm.

### 5.2 Secondary — unchanged, plus the abstention outcome

All parent secondary outcomes are carried forward:
direct factual accuracy, group reasoning accuracy, transfer accuracy,
adaptation accuracy, unanswerable-task behaviour, **correct abstention
rate**, **false assertion rate**, contradiction resolution, **stale-claim
retention**, **rejected-claim propagation**, **invalidated-claim
retention**, response parse success, latency, input/output token usage.

**Amendment A1 makes the abstention outcomes meaningful.** Under the legacy
marker, correct abstention rate was 0 for every arm except A (which had no
memory and so abstained by default). Under the amendment, the abstention
outcome can actually distinguish "refused because it knew" from "refused
because it knew nothing".

### 5.3 Response accounting

Identical to the parent preregistration. Every intended task is reported in
one of the four categories; nothing is dropped.

---

## 6. Statistical analysis plan

Written before the confirmatory data exists.

### 6.1 Experimental unit

**The seed.** With 30 confirmatory seeds (40 pooled), the per-seed arm
means give 30 (40) paired observations per contrast. The 900 (1,200) task
responses are not independent.

### 6.2 Why the test method changes

At n = 10 the exact sign-flip enumeration (2^10 = 1024) was feasible and
was used. At n = 30, 2^30 ≈ 1.07 × 10⁹ assignments cannot be enumerated in
reasonable time. A Monte Carlo sign-flip permutation test with 100,000
sampled permutations and a fixed RNG seed is used instead. This preserves
the assumption-free character of the test while making it computationally
feasible.

**Validation:** the Monte Carlo implementation is validated against the
exact implementation on n = 10 (agreement within Monte Carlo error) and
against `scipy.stats.wilcoxon(method="exact")`. These are deterministic
tests in `tests/test_analysis.py`.

### 6.3 Procedures

Identical to the parent preregistration, plus:

* **Analysis 1** (confirmatory-only, n = 30) — primary.
* **Analysis 2** (pooled, n = 40) — secondary sensitivity analysis.
* **Amendment-invariance test** — a deterministic assertion that the
  primary outcome computed on the pilot seeds is identical under the
  legacy and amended `(WDR)` phrasings. This is what makes the pooled
  analysis valid for E and D+.

### 6.4 Robustness analyses

* Infrastructure failures classified separately (expected: zero).
* Per-task-type results.
* Abstention sensitivity, now with the amendment.
* Context-budget sensitivity, reporting the realised D/E gap per seed.
* Seed-level consistency (how often each arm leads).
* **Amendment sensitivity:** the confirmatory-only vs pooled comparison.

---

## 7. Exclusion criteria — unchanged

Permitted exclusions are limited to objective technical or data-integrity
defects: corrupted dataset, invalid manifest hash, confirmed oracle
leakage, invalid experimental configuration, duplicate task IDs.

**Infrastructure failure is recorded in its own category, not excluded.**
Empty and unparseable responses are recorded in their own categories.
**No task is excluded because the model answered incorrectly. No seed is
regenerated because its result was unfavourable.** All exclusions are
logged with a reason.

---

## 8. Stopping rules — unchanged

| Parameter | Value |
|-----------|-------|
| Max retries per evaluation | 2 |
| Delay between attempts | 5.0 s |
| Retried statuses | infrastructure failure, empty response, unparseable response |

Every attempt is recorded in `retry_history`; a retry never erases the
original failed attempt. The run is resumable via an append-only ledger and
a resume-state file; completed evaluations are replayed from the ledger,
never re-executed. Result files are written with exclusive create and never
overwrite.

**No mid-run configuration changes.** Any deviation halts the run and is
documented.

---

## 9. Frozen configuration

Identical to the parent lock: model `qwen3:4b-gal`, digest
`e68eeb1136a1ad91b23c657c01ca7e983cf4c15e374ef37e485d2131b0d329a9`,
Q4_K_M; temperature 0.0, repeat_penalty 1.0, num_predict 128, top_p 1.0,
seed 42, `think=False`, structured JSON output; Ollama 0.30.10; Python
3.13.12; exact Qwen3 tokenizer (SHA-256
`aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4`).

**The single change** is `WITHDRAWN_VALUE` under Amendment A1, recorded in
the new environment lock and in every result file via
`budget_policy_amendment`.

---

## 10. Expected outcomes — honest priors

The pilot observed E = 1.000 (every seed), D = 0.750, D+ = 0.900,
B = 0.625, C = 0.500, A = 0.000 on the answerable tasks.

Priors before the confirmatory run:

* **H1, H2, H3** — likely to replicate. The pilot's effects were large and
  consistent (Cliff's delta 0.70–1.00).
* **H4** — likely to replicate; the adaptation probe was decisive in every
  pilot seed.
* **H5** — genuinely uncertain. The pilot's E-vs-D+ difference was +0.100
  with raw p = 0.126. Three possibilities: the true effect is real and
  the pilot was underpowered; the true effect is near zero and the pilot
  difference was noise; or the effect is small and real.
* **S6** — new; under the amendment E should abstain correctly where A
  abstains only by ignorance.

**A likely outcome is that H5 remains inconclusive even at n = 30.** That
is a valid result and will be reported as such. The extension increases
power; it does not guarantee resolution.

---

## 11. Limitations — inherited and extended

1. **Still exploratory.** 30 (40 pooled) seeds is a pilot by confirmatory
   standards.
2. **Single model family.** One 4B model, Q4_K_M.
3. **Synthetic generated tasks.** Fictional world; one generator; five task
   types.
4. **External memory, not weight learning.**
5. **H3 remains compound** (quality + quantity).
6. **B and C remain unmatched to D and E** (14 vs 12 records).
7. **Marker semantics are read by the model.** Amendment A1 reduces one
   failure mode but cannot guarantee the model interprets every marker as
   intended.
8. **The amendment changes the protocol mid-study.** A1 is documented,
   pre-registered, and justified by a selection criterion that did not
   reference the hypotheses. The pilot data is retained unmodified, and the
   confirmatory analysis is run on confirmatory-only seeds as the primary.
9. **Pooled analysis mixes two marker wordings for E and D+.** Its validity
   rests on the amendment-invariance of the primary outcome, which is
   tested rather than assumed.

---

## 12. Reporting

`reports/CONFIRMATORY_30_SEED_REPORT.md` must contain the same sections as
the pilot report, plus:

* the confirmatory-only vs pooled comparison;
* the amendment-invariance verification;
* the realised D/E budget gap per seed;
* the abstention outcome under the amended marker.

Per-hypothesis verdicts use exactly: **Supported**, **Not supported**,
**Inconclusive**, **Not testable with the current design**.

---

## 13. Reproducibility

```bash
.venv/bin/python -m pytest gal_qwen/experiments/v4_corrected/tests/ -q
.venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.audit_harness
.venv/bin/python -m gal_qwen.experiments.v4_corrected.confirmatory_runner
.venv/bin/python -m gal_qwen.experiments.v4_corrected.report_confirmatory
```

---

## 14. Approval

By approving, the approver confirms that:

- [ ] Amendment A1 (the `(WDR)` abstention protocol) and its selection
      procedure are accepted;
- [ ] the budget impact of A1 (max |E − D| = 5 tokens) is accepted;
- [ ] the 30 new seeds (7311–7340) and the pooled 40-seed sensitivity
      analysis are accepted;
- [ ] H5 (E vs D+) is accepted as a **new** hypothesis, not a retroactive
      re-specification of the pilot's S2;
- [ ] the confirmatory-only analysis (n = 30) as primary, pooled as
      secondary, is accepted;
- [ ] the execution configuration, exclusions and stopping rules are
      accepted as written.

**Execution may begin only after this approval.**
