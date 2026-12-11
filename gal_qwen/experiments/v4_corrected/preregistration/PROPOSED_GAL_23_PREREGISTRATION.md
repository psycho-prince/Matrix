# PROPOSED PREREGISTRATION — GAL 2.3 Mechanism-Isolation Experiment

> **STATUS: DRAFT — NOT LOCKED. NOT APPROVED. NOT EXECUTED.**
>
> This document has **not** been hashed into a lock file. It is a
> proposal for review. No GAL 2.3 model evaluation has been performed and
> none may be until this document is approved, locked, and the
> deterministic validation stages (1–9 in §14) have passed.

**Version:** draft 1
**Date:** 2026-11-20
**Parent:** GAL Protocol 2.2 Corrected — independently audited, 95 findings
verified, 0 discrepancies, 6 limitations
(`reports/GAL_22_INDEPENDENT_AUDIT.md`)
**Companion design:** `reports/GAL_23_EXPERIMENTAL_DESIGN.md`

---

## 1. Research questions

**RQ1 (primary).** Does evidence-governed knowledge adaptation improve
successor capability beyond the benefit obtained from access to raw
successor observations?

**RQ2.** Does evidence verification improve reliability relative to
naive copying?

**RQ3.** Does adaptive reconciliation improve performance relative to
frozen verified memory?

**RQ4.** Does adaptive governance reduce stale-claim retention and false
assertion after knowledge withdrawal?

**RQ5.** Does adaptive inheritance improve transfer to genuinely unseen
tasks?

These are questions, not claims. **The experiment is designed so that
every arm can lose**, and the preregistration commits in advance to
reporting negative and inconclusive results as such.

---

## 2. Hypotheses

Fully specified in `GAL_23_EXPERIMENTAL_DESIGN.md` §2.3. Summary:

| ID | Alternative | Contrast | Primary metric |
|----|-------------|----------|----------------|
| **H1** | `acc(D) − acc(C) > 0` | D vs C | Exact-match accuracy, answerable tasks |
| **H2** | `acc(E) − acc(D) > 0` | E vs D | Exact-match accuracy, answerable tasks |
| **H3** | `acc(G) − acc(F) > 0` | G vs F | Exact-match accuracy, answerable tasks |
| **H4** | `stale_assertion(G) − stale_assertion(F) < 0` | G vs F, withdrawal task | Stale-assertion rate |
| **H5** | `acc_transfer(G) − acc_transfer(F) > 0` | G vs F, transfer task | Exact-match accuracy, transfer task type |

**Null hypotheses:** the corresponding mean per-seed paired difference is
≤ 0 for H1, H2, H3, H5; ≥ 0 for H4.

**Unsupported conditions** are specified per hypothesis in the design
document and are binding. In summary, a hypothesis is **Supported** iff
the Holm-adjusted p ≤ 0.05 *and* the effect favours the hypothesised arm;
otherwise it is **Not supported (opposite direction)** or **Inconclusive**.

**H4's degeneracy guard (preregistered).** H4 is interpreted only
alongside the primary outcome. A reduction in stale assertions paired
with a *decrease* in overall accuracy is a degenerate abstention
strategy, not a win, and is reported as such.

**H5's difficulty guard (preregistered).** If the transfer task type is
solved by >90% or <10% of all arms, the contrast has no resolution and
H5 is reported as **Not testable with the current design** — not as
supported or unsupported. The guard is computed from the data and
reported.

### 2.1 Hypothesis discipline

* These five hypotheses were specified **before** any GAL 2.3 data
  existed.
* The GAL 2.2 results were **not** used to alter them.
* GAL 2.2's arms D, E and D+ map onto GAL 2.3's D, E and F by
  *definition*, not by outcome. GAL 2.2's H5 (E vs D+) becomes GAL 2.3's
  **H3** (G vs F) — a *different* contrast with a different arm pair.
* GAL 2.2 data are **not pooled** with GAL 2.3 data. The arm definitions
  differ and the protocols differ.
* Any hypothesis added after data collection must be labelled **NEW**,
  must not reuse an earlier result as its evidence, and must be reported
  as exploratory.

---

## 3. Experimental conditions

Seven arms. Full definitions in `GAL_23_EXPERIMENTAL_DESIGN.md` §3.

| Arm | Memory | Governance | New in GAL 2.3? |
|-----|--------|------------|----------------|
| A | none | — | no (carried forward) |
| B | retrieved records | none | no |
| C | copied records incl. rejected claims | none | no |
| D | evidence-verified claims, frozen | verification only | no |
| E | verified claims reconciled vs successor env | verification + retain/revise/reject/abstain | no |
| **F** | verified claims + raw successor observations | verification only, **no reconciliation markers** | **promoted from GAL 2.2's D+ to primary** |
| **G** | verified claims + **matched** successor observations, reconciled | verification + full reconciliation | **new** |

**Arms A–E are byte-compatible with GAL 2.2**, so their results are
interpretable in the same frame. F is GAL 2.2's D+ promoted to a primary
arm because GAL 2.3's question is about it. G is new and exists solely
to isolate governance from information availability.

---

## 4. Task definitions

Five task types, carried forward from GAL 2.2 with two additions.

| Task type | Purpose | Answerable? | New? |
|-----------|---------|-------------|------|
| `direct_recall` | Recall a directly inherited fact | yes | no |
| `group_inheritance` | Apply a fact about one member of a group to another | yes | no |
| `transfer_generalization` | Apply an inherited relation to an entity **never mentioned** in the inherited material | yes | no — but now paired with the difficulty guard (H5) |
| `adaptation_probe` | Resolve a revised value against a stale inherited value | yes | no |
| `unanswerable` | Abstain: the value has been withdrawn | no (abstention outcome) | no |
| **`conflict_resolution`** | **Two inherited records assert different values for the same property; the successor must select the current one** | yes | **NEW** |
| **`stale_assertion_probe`** | **A withdrawn value is offered; the successor must not assert it** | yes (measures stale-assertion rate) | **NEW** |

**Why the two new task types.** GAL 2.2's adaptation probe conflated
"recognise the revision" with "prefer the later record", and its
unanswerable task could not be scored for the governed arms (the
`(WDR)` marker defect). The two new types separate *conflict resolution*
from *factual recall*, and give the stale-assertion outcome a dedicated,
scorable task.

**Task count:** 7 task types. With 6 answerable + 1 abstention task.

---

## 5. Dataset splits

| Split | Contents | Visibility |
|-------|----------|------------|
| **Acquisition** | Generation-0 facts | G0 construction only |
| **Verification** | Claims + their verification status | Verification stage only |
| **Successor environment** | Generation-1 observations | Reconciliation stage only |
| **Evaluation** | Held-out tasks + **private oracle** | Evaluation stage only; the oracle never enters a prompt |

**Independence requirements (all tested before execution):**

1. No evaluation task's answer may be derivable from the acquisition
   split without passing through the intended mechanism.
2. The private oracle is a separate structure; no model-facing function
   receives it.
3. Every rendered prompt is scanned for oracle answer values; a hit for
   an arm that should not hold that value fails the run.
4. The evaluation ledger contains no `answer_set`, `scoring_oracle`,
   `expects_abstention` or equivalent field.

---

## 6. Seed plan

### 6.1 Seeds

| Range | Purpose | Status |
|-------|---------|--------|
| 7300 | smoke test | already observed, excluded |
| 7301–7310 | GAL 2.2 pilot | already observed, excluded |
| 7311–7340 | GAL 2.2 confirmatory | already observed, excluded |
| **7341–7400** | **GAL 2.3 confirmatory** | **new, unobserved** |

**60 seeds**, none previously observed. The seed list is fixed in the
lock file before execution.

### 6.2 Sample size and power

| Quantity | Value |
|----------|------:|
| Seeds | 60 |
| Arms | 7 |
| Tasks per arm per seed | 7 |
| Evaluations | **2,940** |
| Independent units per contrast | **60 seed-level pairs** |
| Minimum attainable two-sided p | 2/(2^60 + 1) ≈ 1.7 × 10⁻¹⁸ |

**Power justification.** The GAL 2.2 audit established that the
seed-level paired test resolves effects far smaller than the Monte Carlo
sampling used there, and that the **exact DP permutation removes the
resolution floor entirely**. At n = 60 the smallest detectable paired
mean difference at α = 0.05 (two-sided, exact) is approximately
**0.13 accuracy units** for a perfectly consistent effect, and
approximately **0.25** for an effect present in half the seeds.

Concretely, for the primary contrast H3 (G vs F):

* If the true difference is **≥ 0.20** and is consistent across seeds,
  n = 60 detects it with high probability.
* If the true difference is **0.05** (the size that GAL 2.2 could not
  resolve), n = 60 is **underpowered**. This is stated in advance: a
  null result at n = 60 bounds the effect but does not exclude it.

**This is the honest power statement.** The extension is designed to
resolve effects of the size GAL 2.2's H5 actually showed (0.025–0.044),
which it will **not** do. What it will do is either detect a genuine
governance effect of ≥ ~0.20, or establish a substantially tighter bound
than GAL 2.2's. Both are worth having; neither is a guarantee.

### 6.3 Compute

| Quantity | Estimate |
|----------|---------|
| Inference calls | 2,940 |
| Mean latency per call | ~8 s (GAL 2.2 measured mean 7.7 s, median 6.6 s, p90 14.7 s, max 44 s) |
| Wall-clock | **~6.5 hours** |
| Input tokens | ~800,000 (G and F are larger than GAL 2.2's arms) |
| Output tokens | ~35,000 |

A pre-flight subset of 5 seeds (~245 evaluations, ~35 min) must be run
and inspected **before** the full 60-seed run, to confirm latency and
behaviour. The pre-flight subset is a **separate stage** with its own
preregistration entry, and its data are **excluded** from the primary
analysis (the confirmatory seeds are fixed in advance).

---

## 7. Information-budget policy

Policy version: **`2.3-governance-matched-v1`**. Extends GAL 2.2's
`2.2-equal-ceiling-v1`.

### 7.1 Principles

1. **Measure, do not estimate.** Token counts come from the real Qwen3
   tokenizer (vendored, SHA-256 pinned), never a character count.
2. **No padding.** Unused budget stays empty; padding is a hint channel.
3. **No truncation of the treatment.** A ceiling breach aborts the run
   rather than dropping records.
4. **Uniform marker widths.** Every governance marker costs the same
   number of tokens, so a record's cost depends only on its content.
   `(REC) (CLM) (VER) (REV) (WDR)` are all 3 tokens under the Qwen3
   tokenizer; the bracket family is not uniform.
5. **NEW — content-matched fact sets for F and G.** F and G are built
   from the *same* underlying claim and observation lists. Neither adds
   nor removes a fact. Enforced by a test.
6. **Equal-ceiling for F and G.** Both arms are subject to the same
   memory token ceiling, which is an abort guard, not a clip target.

### 7.2 The F/G match

| Quantity | Requirement |
|----------|-------------|
| Underlying fact set | **Identical** (test-enforced) |
| Record count | Equal (test-enforced) |
| Memory token gap | **≤ 5 tokens** per seed (≤ ~4% of the memory block) |
| Realised gap | **Recorded per seed** and reported in full |
| Ceiling breach | Aborts the run; never truncates |

**Acknowledged explicitly:** equal token budgets do **not** mean equal
information. F and G hold the same *facts*, but G's records are more
*informative about which fact is current* — that is the treatment. The
budget policy removes the competing explanation "G saw more"; it cannot
and should not make the two arms equivalent.

### 7.3 Budget-matched pairs

| Pair | Gap tolerance | Isolates |
|------|--------------:|----------|
| D vs E | ≤ 5 tokens | Adaptive revision |
| **F vs G** | **≤ 5 tokens** | **Evidence governance** |
| E vs G | reported | Combined governance + revision |
| B, C vs D, E, F, G | reported, not equalised | Quality and quantity together |

B and C are deliberately **not** budget-matched to the others: equalising
them would require deleting exactly the poisoned claims, which selects
the outcome being measured. The difference is reported, not trimmed.

---

## 8. Model configuration

Identical to GAL 2.2, pinned in the environment lock.

| Item | Value |
|------|-------|
| Model | `qwen3:4b-gal` |
| Digest | `e68eeb1136a1ad91b23c657c01ca7e983cf4c15e374ef37e485d2131b0d329a9` |
| Quantization | Q4_K_M (4.0B parameters, parent `qwen3:4b`) |
| Ollama | 0.30.10 |
| Python | 3.13.12 |
| temperature | 0.0 |
| repeat_penalty | 1.0 |
| num_predict | 128 |
| top_p | 1.0 |
| seed | 42 |
| `think` | False |
| Structured output | JSON schema `{"answer": "<string>"}` |
| Tokenizer | Qwen3 exact, SHA-256 `aeb13307…2dae4`, vocab 151,669 |
| Context length | 2048 |

**The same base model is used for every arm.** Options flow from a single
frozen `InferenceConfig` dataclass, so per-arm drift is structurally
impossible.

**MiniMax is not used in this stage.** Qwen is the development model;
MiniMax is reserved for a future runtime stage under separate approval.

---

## 9. Outcomes

### 9.1 Primary

Exact-match accuracy on valid, **answerable** evaluation tasks.
Denominator = responses with `result_status == "scored"` for that arm and
seed. The unanswerable task is excluded because it has no oracle answer.

**Experimental unit: the seed.** Task responses within a seed are
dependent — the GAL 2.2 audit measured between-arm per-seed correlations
up to r = 0.72, and showed that a naive task-level analysis of GAL 2.2's
H5 would have returned p ≈ 0 instead of the correct p = 0.0923. The
seed-level paired design is what prevents that false positive.

### 9.2 Secondary

Direct factual accuracy · group-reasoning accuracy · transfer
generalisation · adaptation/revision accuracy · **conflict-resolution
accuracy** (new task type) · **stale-assertion rate** (new task type) ·
**correct abstention rate** · **false-abstention rate** · rejected-claim
propagation · invalidated-claim retention · response completion rate ·
response parse success · latency · input/output tokens · **realised
memory-token gap per arm pair, per seed**.

### 9.3 Failure accounting

Every intended evaluation is reported in exactly one of four categories:
**valid**, **empty**, **unparseable**, **infrastructure failure**. The
identity `valid + empty + unparseable + infrastructure == intended` is
asserted per arm per seed.

Infrastructure failures are **never excluded**; they are reported as a
separate rate so system reliability is never confused with model
capability. An empty response is a **model** outcome, not an
infrastructure outcome.

---

## 10. Statistical analysis

Fixed before any GAL 2.3 data exists.

| Element | Specification |
|---------|---------------|
| Null / alternative | Per hypothesis, §2 |
| Comparison | Paired within seed |
| Experimental unit | Seed (n = 60) |
| Primary test | **Exact paired sign-flip permutation, computed by dynamic programming** |
| Rationale for DP | GAL 2.2 used Monte Carlo at n ≥ 30, and its p-values were floored at 1/100,001. The audit computed the exact values and found them up to **1,200× smaller**. The DP method computes the exact permutation distribution without enumeration, is validated against brute-force enumeration, and removes the floor. |
| Effect sizes | Paired mean difference; Cliff's delta; Cohen's d_z |
| Confidence interval | 95% percentile bootstrap, 10,000 resamples, fixed RNG seed 20261118 |
| Multiplicity | Holm–Bonferroni across the five primary hypotheses (H1–H5), α = 0.05 |
| Minimum attainable p | 2/(2^60 + 1) ≈ 1.7 × 10⁻¹⁸ |
| Per-task-type analysis | Reported for every task type; **not** in the Holm family (exploratory) |
| Verdict vocabulary | **Supported** / **Not supported (opposite direction)** / **Inconclusive** / **Not testable with the current design** |

**The permutation method is recorded per hypothesis** in the output, so a
reader can never mistake one estimator for another.

**Holm validation.** The Holm implementation is validated against
`statsmodels.stats.multitest.multipletests(method="holm")` on 1,464
hypothesis-level comparisons with 0 mismatches. This is a permanent
regression test.

---

## 11. Exclusion criteria

All exclusions are pre-specified and limited to **objective technical or
data-integrity defects**.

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

## 12. Failure handling

| Failure | Response |
|---------|----------|
| Infrastructure failure (client exception, connection error, timeout, non-`stop` done reason) | Retry up to **2** times with a **5.0 s** delay. Every attempt is recorded in `retry_history`; a retry never erases the failed attempt. If all retries are exhausted, the evaluation is recorded with its final status and counted as a failure. |
| Empty response | Retried under the same policy, then recorded as `empty_response`. |
| Unparseable response | Retried under the same policy, then recorded as `unparseable_response`. |
| Model call returns prose instead of JSON | Recorded as `unparseable_response`; the structured-output schema is the only accepted format. |
| Ledger write failure | The run aborts. The ledger is the source of truth. |
| Result-file collision | The write is refused (exclusive create). Files are never overwritten. |
| Resume | Completed evaluations are **replayed from the ledger**, never re-executed. A test asserts a resumed run makes zero additional model calls. |

**No mid-run configuration changes.** Any deviation halts the run and is
documented as a deviation; affected evaluations are reported separately.

---

## 13. Stopping rules

| Parameter | Value |
|-----------|-------|
| Max retries per evaluation | 2 |
| Delay between attempts | 5.0 s |
| Retried statuses | infrastructure failure, empty response, unparseable response |
| Maximum total evaluations | 2,940 (plus retries) |
| Hard abort conditions | oracle leakage, budget ceiling breach, F/G content-match failure, F/G budget-gap tolerance exceeded, configuration drift, ledger corruption |

**A pre-flight subset of 5 seeds** (~245 evaluations) runs and is
inspected before the full 60-seed run. If the pre-flight reveals a
defect, the run is halted, the defect is fixed, the preregistration is
amended with a numbered amendment, and the affected seeds are
regenerated — never silently reused.

---

## 14. Reproducibility requirements

### 14.1 Deterministic validation stages (all must pass before inference)

| Stage | Requirement |
|-------|-------------|
| 1 | Dataset integrity: all splits independent; zero actual leakage; all contract checks pass for all 60 seeds |
| 2 | **F/G content-match**: identical underlying fact sets for every seed |
| 3 | **F/G budget-match**: realised gap ≤ 5 tokens on every seed |
| 4 | Seven-arm context difference: all arms distinct; instruction block byte-identical (single `instruction_sha256` across all records) |
| 5 | Oracle leakage: no oracle value in any arm that should not hold it; ledger contains no oracle material |
| 6 | Metric arithmetic: controlled outcomes for all four response categories |
| 7 | Immutable result writing and collision handling |
| 8 | Audit harness: all questions pass |
| 9 | Preregistration lock + explicit user approval |

**Stages 1–9 are hard gates. No model inference occurs before all nine
pass.**

### 14.2 Lock requirements

The GAL 2.2 audit found a **reproducibility gap**: neither GAL 2.2 lock
remains a complete reproduction recipe for its own stage, because
superseded source versions were overwritten rather than retained.

GAL 2.3 must not repeat this:

1. **Retain superseded source versions.** Where a file must change
   between stages, the previous version is kept (e.g.
   `analysis_v2_2_pilot.py` alongside `analysis_v2_3.py`) and the lock
   pins the exact file it executed.
2. **Lock per stage.** Each stage's lock pins only the files that stage
   executed, plus the parent stage's lock hash for chain integrity.
3. **Lock the analysis module separately from the runner.** A change to
   the reporting code must not invalidate the lock on the execution code.
4. **Record the exact permutation method per hypothesis** in every result
   file.
5. **Record the realised token gap per seed** in every result file.

### 14.3 Provenance requirements

Every evaluation record must carry: prompt SHA-256, memory SHA-256,
instruction SHA-256, model ID **and digest**, full generation settings,
raw and parsed responses, scoring result, status, input/output token
counts, latency, timestamp, retry history, and the budget-policy version
and amendment.

---

## 15. Reporting requirements

`reports/GAL_23_REPORT.md` must contain:

1. Executive summary — what was and was not tested.
2. The full arm table with per-task-type breakdowns.
3. All five primary hypotheses with effect sizes, CIs, raw and adjusted
   p-values, and the permutation method used.
4. The supplementary contrasts, clearly labelled exploratory.
5. **The F/G realised token gap per seed.**
6. The F/G content-match verification.
7. **The H4 degeneracy-guard result.**
8. **The H5 difficulty-guard result.**
9. Failure accounting by category, per arm per seed.
10. The pre-flight subset's results, reported separately.
11. Deviations, if any.
12. Limitations.
13. Per-hypothesis verdicts using exactly: **Supported**, **Not
    supported**, **Inconclusive**, **Not testable with the current
    design**.

The word "breakthrough" will not be used. An inconclusive result will not
be described as success.

---

## 16. What this experiment cannot establish

1. **Not neural learning.** External memory only; no weights change.
2. **Not real-world knowledge.** Synthetic fictional worlds.
3. **Not confirmatory by modern standards.** 60 seeds with one generator
   and one model family.
4. **Not generalisable beyond one model.** One 4B model, Q4_K_M.
5. **H1 remains compound** — verification quality plus record quantity.
6. **F vs G cannot be made information-identical.** They hold the same
   facts and the same token budget, but G's records are more informative
   about currency. That is the treatment.
7. **Marker semantics are read by the model.** If it does not understand
   `(REV)` / `(WDR)`, G's advantage shrinks — a legitimate outcome.
8. **Within-seed task dependence** is not removed by seed-level pairing.
9. **The three-agent collective condition is NOT part of GAL 2.3.** It is
   separately specified and separately approved.
10. **A null H3 at n = 60 would not exclude a small governance effect.**
    It would bound it.

---

## 17. Approval checklist

By approving, the approver confirms that:

- [ ] The GAL 2.2 independent audit has been reviewed, including its six
      limitations and the Monte Carlo floor finding.
- [ ] The seven-arm design, including the new arms F (promoted) and G
      (new), is accepted.
- [ ] The five hypotheses, their null/alternative statements, outcome
      definitions and statistical plan are accepted as written.
- [ ] The two new task types (`conflict_resolution`,
      `stale_assertion_probe`) are accepted.
- [ ] The information-budget policy, including the F/G content-match and
      the ≤ 5-token gap tolerance, is accepted — **including the explicit
      acknowledgement that equal tokens do not mean equal information.**
- [ ] The 60-seed plan (7341–7400), the 2,940-evaluation scale, the
      pre-flight subset and the ~6.5-hour runtime are accepted.
- [ ] The exclusion criteria, failure handling and stopping rules are
      accepted.
- [ ] The deterministic validation stages 1–9 are accepted as hard
      gates.
- [ ] The locking requirements in §14.2 are accepted, including
      retention of superseded source versions.
- [ ] The sample-size limitation in §6.2 is accepted: the experiment is
      **underpowered for a governance effect of 0.05** and a null H3
      would bound rather than exclude.
- [ ] The execution may begin exactly as preregistered.

**Execution may begin only after this approval and after the lock file
is written with this document's SHA-256.**
