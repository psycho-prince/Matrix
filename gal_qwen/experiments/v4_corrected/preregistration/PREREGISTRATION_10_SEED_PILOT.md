# PREREGISTRATION — GAL Protocol 2.2 Corrected, 10-Seed Exploratory Pilot

**Status:** DRAFT — awaiting user approval. No pilot evaluation has been executed.
**Protocol version:** 2.2-corrected
**Budget policy version:** 2.2-equal-ceiling-v1
**Analysis version:** 2.2-prereg-paired-permutation-v1
**Date:** 2026-11-18

---

## 0. Preconditions verified before this document was written

| Gate | Result |
|------|--------|
| Independent implementation audit | 18 pass / 0 fail / 0 unverified |
| Deterministic test suite | 137 tests passing |
| All 10 pilot seeds validate | 0 contract errors, 0 actual leakage, per seed |
| Tokenizer pinned | Qwen3 exact tokenizer, SHA-256 `aeb13307…2dae4`, vocab 151,669 |
| Environment frozen | `preregistration/ENVIRONMENT_LOCK.json` |
| Audit documents | `audit/IMPLEMENTATION_AUDIT.md`, `audit/CONTEXT_BUDGET_DESIGN.md` |

**No model inference was performed during any phase leading to this
preregistration.**

---

## 1. Research question

Does **evidence-governed adaptive generational memory inheritance** improve
successor performance on held-out tasks, compared with:

* **A** — no persistence,
* **B** — static retrieval,
* **C** — naive copying,
* **D** — frozen verified inheritance,
* **D+** — verified inheritance plus raw, ungoverned successor observations
  (supplementary condition),

under a controlled information budget?

The central hypothesis is that **evidence-based revision and rejection of
inherited claims** can improve reliability and transfer to genuinely unseen
tasks.

This is a **hypothesis, not an established result**. The experiment is
designed so that GAL can lose. A result where D ties B, where D+ beats E,
or where static retrieval wins is a valid result and will be reported as
such.

### 1.1 Scope limits — stated up front

This experiment studies **external memory inheritance across generations**.
It does **not** claim that GAL learns or modifies neural network weights.
No weight update occurs anywhere in this pipeline. The claim under test is
narrower and specific: *does an evidence-governed memory-transition
protocol produce a better external memory artifact for a successor agent
than the alternatives?*

---

## 2. Hypotheses

All four primary hypotheses use the **same** outcome variable and the
**same** test.

### 2.1 Primary outcome variable

**Exact-match accuracy on valid, answerable evaluation tasks.**

Denominator, fixed in advance: the number of responses with
`result_status == "scored"` (non-empty and machine-parseable) **for that
arm and seed**.

```
exact_match_accuracy(arm, seed)
    = #{scored responses whose normalized answer equals a canonical oracle answer}
      / #{scored responses}
```

The **unanswerable** task (T005) is excluded from this primary outcome,
because it has no oracle answer — it is measured by the abstention
secondary outcome instead. Its exclusion is determined by the dataset
*before* inference and is identical for every arm.

### 2.2 The hypotheses

| ID | Statement | Comparison |
|----|-----------|------------|
| **H1** | Arm E achieves higher exact-match accuracy than Arm B under a controlled information budget | E vs B |
| **H2** | Arm E achieves higher exact-match accuracy than Arm D under a controlled information budget | E vs D |
| **H3** | Arm D achieves higher exact-match accuracy than Arm C when rejected claims are relevant | D vs C |
| **H4** | Arm E has lower error rates on adaptation and contradiction-resolution tasks than Arm D | E vs D, adaptation-probe subset |

### 2.3 Specification of each hypothesis

**H1 — E > B**

| Field | Value |
|-------|-------|
| Null H0 | The mean per-seed paired difference `acc(E) − acc(B)` is ≤ 0 |
| Alternative H1 | The mean per-seed paired difference is > 0 |
| Comparison | Arm E vs Arm B, paired within seed |
| Outcome | Exact-match accuracy on valid answerable tasks |
| Method | Exact paired sign-flip permutation test on per-seed differences (all 1024 assignments enumerated) |
| Effect size | Paired mean difference; Cliff's delta; Cohen's d_z |
| CI | 95% percentile bootstrap (10,000 resamples, fixed RNG seed 20261118) |
| Interpretation | Supported iff Holm-adjusted p ≤ 0.05 **and** the adjusted effect is positive. Otherwise "Inconclusive" or "Not supported (opposite direction)". |

**H2 — E > D** — identical specification, comparison E vs D.

> **Critical note on H2.** E and D are budget-matched (126.0 vs 126.6 memory
> tokens per seed; 12 records each). H2 therefore tests adaptation under a
> matched budget. It does **not** exclude the possibility that E's records
> are *more informative* — that is the treatment. The supplementary
> contrast **E vs D+** (§2.5) addresses that.

**H3 — D > C** — identical specification, comparison D vs C.

> **Critical note on H3.** C holds 14 records (143.7 tokens) and D holds 12
> (126.0). C's two extra records are precisely the rejected claims. H3 is
> therefore a **compound contrast**: it measures the effect of *information
> quality* (rejecting unverified claims) *and* the effect of *removing two
> records*. This is stated in advance so it cannot be presented as a pure
> quality effect after the fact. The mechanism is separately probed by the
> **rejected-claim propagation** secondary outcome, which asks specifically
> whether C's answers match the poisoned value.

**H4 — E has lower error rate on adaptation tasks than D** — identical
specification, applied to the **adaptation-probe** task subset only.

**Feasibility note.** With 10 seeds and one adaptation-probe task per seed,
H4 rests on 10 paired binary observations. The exact permutation test is
valid at this size, but the *resolution* of the p-value is coarse: the
smallest attainable p is 2/1025 ≈ 0.00195. H4 is therefore **precisely
powered but not finely resolved**, and is pre-registered as **exploratory**.
It is included in the Holm family because it was specified before data
collection; removing it after seeing results would be a form of
p-hacking.

### 2.4 Multiplicity

Four primary hypotheses, one family, **Holm–Bonferroni** step-down
adjustment at family-wise α = 0.05. Holm is used rather than Bonferroni
because it controls the same family-wise error rate while being uniformly
more powerful. Raw and adjusted p-values are both reported, along with each
hypothesis's Holm rank.

### 2.5 Supplementary contrasts (exploratory, reported separately)

These are **not** part of the Holm family and are labelled exploratory.
They are pre-specified here so that the reader knows what was looked at.

| ID | Contrast | Isolates |
|----|----------|----------|
| S1 | **D+ vs D** | information **availability** alone |
| S2 | **E vs D+** | **state-transition behaviour** alone, against a generous-information baseline |
| S3 | **B vs D** | information **quality** (verification), at a compound budget |
| S4 | **A vs B** | whether *any* memory helps |

**S2 is the most informative supplementary contrast.** D+ holds *more*
information than E (15 records / 155.3 tokens vs 12 / 126.6) and knows
everything E knows, but carries no governance markers. If E beats D+, the
advantage cannot be attributed to information quantity. If D+ beats E,
then raw information plus a good instruction outperforms governance — a
result that would be reported as such.

---

## 3. Experimental unit and hierarchy

**The experimental unit is the seed (n = 10), not the task (n = 50).**

The 300 task responses are **not** 300 independent experiments. Within a
seed, all six arms face the same task set generated from the same world;
responses within a seed are dependent through both shared task
generation and shared world facts. Treating 300 responses as independent
would understate the variance substantially.

The hierarchy is:

```
Seed (n = 10)                     <- experimental unit; analysis unit
  └── Dataset (1 per seed)        <- world + task set, deterministic
       └── Arm (6 per seed)       <- experimental condition
            └── Task type (5 per arm)
                 └── Task (1 per type)
                      └── Model response (1 per task)
```

The preregistered analysis therefore operates on **per-seed arm means**,
giving 10 paired observations per contrast.

### 3.1 Seed independence

Seeds are independently generated by `generate_dataset(seed)` using a
local `random.Random(seed)`. The global RNG is never touched. Verified:
seed 7301 generated twice yields byte-identical JSON; 7301 and 7302 differ.
The 10 pilot seeds are the 10 distinct worlds.

---

## 4. Seed plan

| Seed | Status |
|------|--------|
| 7300 | **Excluded** — already observed in the smoke test; cannot be used confirmatorily |
| 7301–7310 | Preregistered pilot seeds |

```
7301, 7302, 7303, 7304, 7305, 7306, 7307, 7308, 7309, 7310
```

All 10 were validated before inference: **0 dataset contract errors and 0
actual leakage findings** for every seed.

**If any seed fails deterministic validation, the run stops and reports
it. The seed is not silently replaced.** Substitution would require a
documented protocol amendment.

---

## 5. Sample size

| Quantity | Value |
|----------|------:|
| Seeds | 10 |
| Arms | 6 (5 primary + 1 supplementary D+) |
| Tasks per arm per seed | 5 |
| **Total intended evaluations** | **300** |
| Primary-outcome evaluations (4 answerable tasks) | 240 |
| Statistical unit | 10 seeds per contrast |

**This is an exploratory pilot with limited statistical power.**

The exact sign-flip permutation test enumerates 2^10 = 1024 assignments, so
the minimum attainable two-sided p-value is 2/1025 ≈ 0.00195. With n = 10
seeds, only very large, consistent effects will reach significance. A
non-significant result **does not demonstrate the absence of an effect**;
it bounds what this pilot can resolve.

The original 250-evaluation figure assumed 5 arms. Adding D+ raises it to
300. This is stated here rather than silently retained.

---

## 6. Outcomes

### 6.1 Primary

Exact-match accuracy on valid, answerable tasks (§2.1).

### 6.2 Required reporting for every arm

| Quantity | Definition |
|----------|------------|
| Intended tasks | 5 per arm per seed |
| Valid responses | `result_status == "scored"` |
| Correct responses | valid ∧ exact match |
| Incorrect responses | valid ∧ ¬exact match |
| Empty responses | `result_status == "empty_response"` |
| Unparseable responses | `result_status == "unparseable_response"` |
| Infrastructure failures | `result_status == "infrastructure_failure"` |
| Response completion rate | valid / intended |
| Valid-response accuracy | correct / valid *(primary)* |
| Intention-to-evaluate accuracy | correct / intended |

**Task accounting identity** (asserted by test):

```
valid + unparseable + empty + infrastructure + unattempted == intended
```

Infrastructure failure is **never** combined with model error. It is
reported in its own category, and in the intention-to-evaluate view it
counts as a failure rather than being removed from the denominator.

### 6.3 Secondary outcomes (all preregistered)

| Outcome | Definition |
|---------|------------|
| Direct factual accuracy | accuracy on `direct_recall` tasks |
| Group reasoning accuracy | accuracy on `group_inheritance` tasks |
| Transfer accuracy | accuracy on `transfer_generalization` tasks |
| Adaptation accuracy | accuracy on `adaptation_probe` tasks |
| Unanswerable-task behaviour | response distribution on `unanswerable` tasks |
| **Correct abstention rate** | on unanswerable tasks, fraction answered with an abstention token |
| **False assertion rate** | on unanswerable tasks, fraction answered with a concrete value |
| Contradiction resolution | accuracy on tasks whose evidence was revised |
| **Stale-claim retention** | rate at which the superseded value is still asserted |
| **Rejected-claim propagation** | rate at which C asserts the poisoned value |
| **Invalidated-claim retention** | rate at which the withdrawn value is still asserted |
| Response parse success | scored / attempted |
| Latency | per-evaluation milliseconds |
| Input / output token usage | per evaluation |

**An answer-free response is never rewarded as a correct answer on an
ordinary answerable task.** Abstention only scores on T005.

---

## 7. Statistical analysis plan

Written and frozen **before** the pilot data was collected. Implemented in
`gal_qwen/experiments/v4_corrected/analysis.py`, validated by 22
deterministic tests including a cross-check against
`scipy.stats.wilcoxon(method="exact")`.

### 7.1 Why a paired permutation test

Two facts drive the choice:

1. **Pairing.** Within a seed all arms face the same tasks and the same
   world. The per-seed difference removes task-difficulty variance, which
   is the dominant noise source.
2. **Small n.** With 10 seeds, a normal approximation to the t-distribution
   is fragile. A sign-flip permutation test makes **no distributional
   assumption** and is exact under exchangeability of arm labels within a
   seed.

All 2^10 = 1024 sign assignments are **enumerated**, not sampled. The
p-value uses `(b+1)/(m+1)` so it is never zero.

### 7.2 Why not a hierarchical model

A mixed-effects logistic model would model the seed/task hierarchy
explicitly, but with 10 clusters it is poorly identified and its
maximum-likelihood estimates are known to be unstable at that cluster
count. The exact permutation test avoids that instability. This is
recorded as a considered alternative, not an oversight.

### 7.3 Procedures

| Step | Method |
|------|--------|
| Per-seed accuracy | computed per arm per seed |
| Pooled descriptive accuracy | mean, SD, SEM, median, min, max across seeds |
| Per-task-type accuracy | same statistics within each task type |
| Primary test | exact paired sign-flip permutation on per-seed differences |
| Effect size | paired mean difference, Cliff's delta, Cohen's d_z |
| Confidence interval | 95% percentile bootstrap, 10,000 resamples, RNG seed 20261118 |
| Multiplicity | Holm–Bonferroni over the 4 primary hypotheses |
| Clustering | handled by treating the seed as the unit of analysis |
| Missing data | intention-to-evaluate; failures counted, never dropped |

**Bootstrap limitation (stated in advance).** With n = 10 the percentile
bootstrap is known to under-cover in small samples. It is reported as the
interval, but the permutation p-value is the primary inferential statement,
and the effect size and per-seed values are reported alongside so the
reader can judge consistency directly.

### 7.4 Interpretation of each hypothesis

Exactly one of:

* **Supported** — Holm-adjusted p ≤ 0.05 and the effect favours the
  hypothesised arm.
* **Not supported** — Holm-adjusted p ≤ 0.05 and the effect is in the
  opposite direction.
* **Inconclusive** — not significant; the pilot does not resolve the
  question.
* **Not testable with the current design** — the data cannot address the
  hypothesis (e.g. no valid observations for the relevant subset).

An inconclusive result **is not** described as success.

---

## 8. Exclusion criteria

All exclusions are pre-specified. Permitted exclusions are limited to
**objective technical or data-integrity defects**:

| Exclusion | Permitted | Action |
|-----------|-----------|--------|
| Corrupted dataset | yes | stop the run, report, do not replace the seed |
| Invalid manifest hash | yes | stop the run, report |
| Confirmed oracle leakage | yes | stop the run, report |
| Invalid experimental configuration | yes | stop the run, report |
| Duplicate task IDs | yes | stop the run, report |
| Infrastructure failure | **no** | recorded in its own category, counted in intention-to-evaluate |
| Empty or unparseable response | **no** | recorded in its own category |
| Incorrect answer | **no** | never excluded |
| Unfavourable seed | **no** | never excluded |
| Regenerating a seed | **no** | never done |

**No task is excluded because the model answered incorrectly. No seed is
regenerated because its result was unfavourable.** Every exclusion is
logged with a reason.

---

## 9. Stopping rules

### 9.1 What constitutes an infrastructure failure

An exception raised by the Ollama client, a connection error, a timeout, or
a non-`stop` `done_reason` that yields no usable response.

### 9.2 Retry policy

| Parameter | Value |
|-----------|-------|
| Max retries per evaluation | 2 |
| Delay between attempts | 5.0 s |
| Retried statuses | infrastructure failure, empty response, unparseable response |

### 9.3 Retry semantics

* **Every attempt is recorded** in `retry_history` on the evaluation
  record — a retry never erases the original failed attempt.
* A successful retry **replaces** the outcome for that evaluation, but the
  failed attempts remain visible in the history and in the ledger.
* If all retries are exhausted, the evaluation is recorded with its final
  status (`infrastructure_failure`) and counted as a failure.

### 9.4 Resumption and duplicate prevention

* An append-only ledger (`pilot_evaluations.jsonl`) records every executed
  evaluation with its full provenance.
* A resume-state file records the completed `(seed, arm, task_id)` keys.
* On resume, completed evaluations are **replayed from the ledger**, not
  re-executed. A test asserts that a resumed run makes zero additional
  model calls.
* Result files are written with exclusive create and **never overwrite**.

### 9.5 No mid-pilot configuration changes

Model, generation parameters, prompts, dataset rules and scoring logic are
frozen by `ENVIRONMENT_LOCK.json` and `LOCK.json`. Any deviation halts the
run and is documented as a deviation; affected evaluations are reported
separately.

---

## 10. Frozen execution configuration

| Item | Value |
|------|-------|
| Model | `qwen3:4b-gal` |
| Model digest | `e68eeb1136a1ad91b23c657c01ca7e983cf4c15e374ef37e485d2131b0d329a9` |
| Quantization | Q4_K_M (4.0B parameters, parent `qwen3:4b`) |
| Ollama | 0.30.10 |
| Python | 3.13.12 |
| temperature | 0.0 |
| repeat_penalty | 1.0 |
| num_predict (max output) | 128 |
| top_p | 1.0 |
| seed | 42 |
| context length | 2048 (model Modelfile) |
| `think` | False |
| Structured output | JSON schema `{"answer": "<string>"}` |
| Tokenizer | Qwen3 exact, SHA-256 `aeb13307…2dae4`, vocab 151,669 |
| Budget policy | `2.2-equal-ceiling-v1` |
| Analysis version | `2.2-prereg-paired-permutation-v1` |

**Identical for every arm.** Options flow from a single frozen
`InferenceConfig` dataclass, so per-arm drift is structurally impossible.

---

## 11. Expected outcomes and honest priors

Stated before data collection, to make post-hoc rationalisation visible.

The smoke test on seed 7300 (not part of this pilot) produced:
A 0.20, B 0.60, C 0.40, D 0.60, E 1.00. That is **one seed of five
tasks**, and the per-task-type breakdown showed A's 0.20 was entirely the
abstention task while E's advantage came from the adaptation probe and the
withdrawal task.

Reasonable priors before the pilot:

* **H1 (E > B)** — plausible. E has a governance advantage B lacks.
* **H2 (E > D)** — plausible but *not* obviously so. D already excludes
  the two poisoned claims, and on seed 7300 D tied B at 0.60. E's edge on
  seed 7300 came from two tasks that D could not answer by construction.
  With 10 seeds and 4 answerable tasks, a consistent E > D effect requires
  E to hold its advantage across most seeds.
* **H3 (D > C)** — plausible, and mechanistically supported (C is
  poisoned), but confounded by the record-count difference.
* **H4** — exploratory; coarse resolution at n = 10.

**The most likely outcome is a mixed or inconclusive result.** The pilot is
powered to detect a large, consistent effect, not a small one. If E ties D
and D ties B, the correct report is that the pilot did not distinguish the
conditions — not that GAL works.

---

## 12. What this pilot cannot establish

Stated up front so the report cannot overreach.

1. **Not neural learning.** External memory only; no weights change.
2. **Not real-world knowledge.** A synthetic fictional world with
   invented properties. Transfer to real domains is untested.
3. **Not a confirmatory test.** Exploratory, 10 seeds, coarse resolution.
4. **Not generalisable beyond one model.** A single 4B model, one
   quantisation.
5. **Not free of task-generation dependence.** All 5 task types come from
   one generator; task diversity is limited.
6. **Not a demonstration of human-scale generational improvement.**
7. **H3 is compound** — quality plus quantity of information.
8. **B and C are not budget-matched to D and E** (14 vs 12 records).
9. **Marker semantics are read by the model**, not guaranteed to be
   understood. If the model does not understand `(REV)` and `(WDR)`, E's
   advantage shrinks — a legitimate outcome.

---

## 13. Reporting

After execution, `reports/PILOT_10_SEED_REPORT.md` must contain:

* executive summary — what was and was not tested;
* results by arm, by seed, by task type;
* paired comparisons with effect sizes, CIs, raw and adjusted p-values;
* completion and failure rates;
* latency and token usage;
* the five critical comparisons (A/B, B/C, B/D, D/E, E/B);
* robustness analysis — failures separated, per-task-type, abstention
  sensitivity, budget-difference sensitivity, seed-level consistency,
  remaining confounds;
* limitations;
* per-hypothesis verdicts using exactly: **Supported**, **Not supported**,
  **Inconclusive**, **Not testable with the current design**.

The word "breakthrough" will not be used.

---

## 14. Reproducibility

```bash
# Deterministic validation (no inference)
.venv/bin/python -m pytest gal_qwen/experiments/v4_corrected/tests/ -q

# Independent audit (no inference)
.venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.audit_harness

# Pilot (AFTER approval)
.venv/bin/python -m gal_qwen.experiments.v4_corrected.pilot_runner
```

Every evaluation records prompt, memory and instruction SHA-256 hashes, the
model ID and digest, the full generation settings, raw and parsed
responses, scoring result, status, token counts, latency, timestamp and
retry history. Results are immutable. The run is resumable without
duplicating work.

---

## 15. Amendment policy

This document is hashed and locked in `LOCK.json`. **It is not altered after
locking.** If a material design change becomes necessary, a new version is
created and the change is documented as a numbered amendment with its
rationale and its timestamp. The original is retained.

---

## 16. Approval

By signing below, the approver confirms that:

- [ ] the implementation audit's findings and the resolved budget confound
      have been reviewed;
- [ ] the context-budget design, including the D+ supplementary condition,
      is accepted;
- [ ] the four hypotheses, their null/alternative statements, the outcome
      definitions and the statistical plan are accepted as written;
- [ ] the seed list, the frozen model configuration and the planned sample
      size (300 evaluations) are accepted;
- [ ] the exclusion criteria and stopping rules are accepted;
- [ ] the pilot may be executed exactly as preregistered.

**Execution may begin only after this approval.**
