# GAL 2.3 — Mechanism-Isolation Experimental Design

**Status:** DESIGN PROPOSAL. Not executed. No model inference has been
performed for GAL 2.3.
**Date:** 2026-11-20
**Parent:** GAL Protocol 2.2 Corrected (independently audited — see
`GAL_22_INDEPENDENT_AUDIT.md`)
**Companion:** `GAL_23_PREREGISTRATION.md` (proposed, not locked)

---

## 1. Why GAL 2.3 exists

The GAL 2.2 audit confirmed the reported results and found no
discrepancy. It also confirmed the study's central unresolved question:

> **Does evidence-governed knowledge adaptation improve successor
> capability beyond the benefit obtained from access to raw successor
> observations?**

In GAL 2.2 this was arm E versus arm D+. The answer was **Inconclusive**:
+2.5 pp at n=30 (p=0.508), +4.4 pp at n=40 (exact p=0.0923), with the
pilot's +10.0 pp failing to replicate.

The audit also identified why the question could not be answered by
GAL 2.2's design:

1. **Arms D+ and E differ in more than governance.** D+ holds *both* the
   stale generation-0 value and the raw successor observation for a revised
   claim, with no marker indicating which is current. E holds a reconciled
   record with a `(REV)` marker. The contrast therefore confounds
   *governance* with *record count* (15 vs 12) and with *ordering* (which
   record the model reads first).
2. **Arm D+ was a supplementary condition**, not a primary arm, and was
   never powered for.
3. **The task suite had no task type that probes conflicting-value
   resolution directly.** The adaptation probe conflates "recognise the
   revision" with "prefer the later record".

GAL 2.3 is designed to answer the question that GAL 2.2 could not.

---

## 2. Research question and dimensions

### 2.1 Central question

> Does evidence-governed knowledge adaptation improve successor capability
> beyond the benefit obtained from access to raw successor observations?

### 2.2 The four dimensions — kept separate

| # | Dimension | Question it answers | What varies | What is held constant |
|---|-----------|--------------------|-------------|----------------------|
| **1** | **Information quantity** | Is having *more* material better? | Number and total token size of memory records | Everything else |
| **2** | **Information quality** | Is *verified* material better than *unverified* material? | Whether records passed verification | Record count, task set, model |
| **3** | **Evidence governance** | Does *knowing which record to act on* help, holding quantity fixed? | Presence/absence of provenance markers and reconciliation | Record count, token budget, content |
| **4** | **Adaptive knowledge revision** | Does *reconciling* against the successor environment help over freezing? | Whether the memory is reconciled with successor observations | Verified content, token budget |

**These are not interchangeable.** GAL 2.2's arm set conflated dimension 1
with dimensions 3 and 4 (D+ held more information *and* lacked governance
markers). GAL 2.3 separates them by construction.

**A causal diagram** is given in §6.

### 2.3 Hypotheses

Each hypothesis is fully specified: null, alternative, contrast, metric,
test, effect size, confidence interval, confounds, and the conditions
under which it would be considered unsupported.

---

### H1 — Verified knowledge is more reliable than naive copied knowledge

| Field | Specification |
|-------|---------------|
| **Null H0** | The mean per-seed paired difference `acc(D) − acc(C)` is ≤ 0 |
| **Alternative H1** | The mean per-seed paired difference is > 0 |
| **Contrast** | Arm D (verified) vs Arm C (naive copying), paired within seed |
| **Primary metric** | Exact-match accuracy on valid, answerable tasks; denominator = responses with `result_status == "scored"` |
| **Statistical test** | Exact paired sign-flip permutation (DP method; no Monte Carlo floor) |
| **Effect size** | Paired mean difference; Cliff's delta; Cohen's d_z |
| **Confidence interval** | 95% percentile bootstrap, 10,000 resamples, fixed RNG seed |
| **Potential confounds** | (a) **Record-count confound**: C holds more records than D because it retains rejected claims. (b) **Content confound**: C and D do not hold the same content. (c) **Position confound**: retrieval order may differ. |
| **Considered unsupported if** | Adjusted p > 0.05; **or** the point estimate favours C; **or** the effect is reproduced only after C's rejected claims are removed (which would show the effect is about truncation, not verification) |
| **Design note** | The record-count confound is **not** removed, because removing C's rejected claims is exactly the intervention being tested. The confound is measured and reported. A companion contrast (D vs C-truncated, where the truncation removes only the rejected claims) is reported as exploratory to quantify how much of the effect is attributable to quantity. |

### H2 — Adaptive reconciliation improves performance over frozen verified memory

| Field | Specification |
|-------|---------------|
| **Null H0** | The mean per-seed paired difference `acc(E) − acc(D)` is ≤ 0 |
| **Alternative H2** | The mean per-seed paired difference is > 0 |
| **Contrast** | Arm E (adaptive) vs Arm D (frozen verified), paired within seed |
| **Primary metric** | Exact-match accuracy on valid, answerable tasks |
| **Statistical test** | Exact paired sign-flip permutation (DP) |
| **Effect size** | Paired mean difference; Cliff's delta; Cohen's d_z |
| **Confidence interval** | 95% percentile bootstrap, 10,000 resamples, fixed seed |
| **Potential confounds** | (a) **Budget confound**: E's reconciled records may cost more tokens than D's frozen ones. (b) **Marker confound**: E's `(REV)`/`(WDR)` markers carry information beyond the reconciled values. (c) **Content confound**: E's values differ from D's where the environment changed. |
| **Considered unsupported if** | Adjusted p > 0.05; or the point estimate favours D; or the effect is entirely explained by the token-budget difference (i.e. it disappears under equal-ceiling matching) |

### H3 — Adaptive governance improves performance over raw successor observations when information quantity and exposure are controlled

**This is the primary GAL 2.3 hypothesis.** It is the question GAL 2.2
could not answer.

| Field | Specification |
|-------|---------------|
| **Null H0** | The mean per-seed paired difference `acc(G) − acc(F)` is ≤ 0 |
| **Alternative H3** | The mean per-seed paired difference is > 0 |
| **Contrast** | Arm G (matched successor observations + adaptive reconciliation) vs Arm F (verified + raw successor observations, no reconciliation), paired within seed |
| **Primary metric** | Exact-match accuracy on valid, answerable tasks |
| **Statistical test** | Exact paired sign-flip permutation (DP) |
| **Effect size** | Paired mean difference; Cliff's delta; Cohen's d_z |
| **Confidence interval** | 95% percentile bootstrap, 10,000 resamples, fixed seed |
| **Potential confounds** | (a) **Token-budget confound**: G's markers cost tokens. **This is controlled by design** (§5.2) — G and F are matched on *record count* and within a tight token ceiling. (b) **Marker-presence confound**: G carries `(REV)`/`(WDR)` markers that F lacks. This is the **treatment**, not a nuisance: the hypothesis is *that governance markers help*. (c) **Information-content confound**: G's reconciled values differ from F's raw values where the environment changed. Again, this is the treatment. |
| **Considered unsupported if** | Adjusted p > 0.05; **or** the point estimate favours F; **or** the effect appears only when G is given more tokens than F (which would show it is an information-quantity effect, not a governance effect) |

**The critical design property:** G and F see the **same underlying
evidence**. G differs from F only in that its records are *reconciled* and
*marked*. If G still wins, governance has value independent of
information quantity. If F wins or ties, GAL 2.3 has answered the
question in the negative, and that is a valid result.

### H4 — Adaptive governance reduces stale-claim retention and false assertions after knowledge withdrawal

| Field | Specification |
|-------|---------------|
| **Null H0** | The mean per-seed paired difference `stale_assertion_rate(G) − stale_assertion_rate(F)` is ≥ 0 (i.e. G asserts withdrawn values no less often) |
| **Alternative H4** | The mean per-seed paired difference is < 0 (G asserts withdrawn values less often) |
| **Contrast** | Arm G vs Arm F, restricted to the **withdrawal task** |
| **Primary metric** | Rate at which the model asserts a value that has been withdrawn, per seed |
| **Statistical test** | Exact paired sign-flip permutation (DP) on per-seed rates |
| **Effect size** | Paired mean difference; Cliff's delta (direction: negative favours G) |
| **Confidence interval** | 95% percentile bootstrap, 10,000 resamples, fixed seed |
| **Potential confounds** | (a) A model that answers `UNKNOWN` to everything would score perfectly on this metric while failing every other task. **Guard:** H4 is interpreted only alongside the primary outcome — a reduction in stale assertions paired with a *fall* in overall accuracy is a degenerate strategy, not a win. This guard is preregistered. (b) The withdrawal task must use a claim whose withdrawal is unambiguous. |
| **Considered unsupported if** | Adjusted p > 0.05; or G's advantage on this metric is accompanied by a significant *decrease* in overall accuracy (degenerate abstention); or the effect is present only for the arm with no memory at all (A), which would indicate a generic abstention effect rather than governance |

### H5 — Adaptive inheritance improves transfer to genuinely unseen tasks

| Field | Specification |
|-------|---------------|
| **Null H0** | The mean per-seed paired difference `acc_transfer(G) − acc_transfer(F)` is ≤ 0 |
| **Alternative H5** | The mean per-seed paired difference is > 0 |
| **Contrast** | Arm G vs Arm F, restricted to the **transfer-generalisation task type**, which requires applying an inherited relation to an entity never mentioned in the inherited material |
| **Primary metric** | Exact-match accuracy on the transfer task type |
| **Statistical test** | Exact paired sign-flip permutation (DP) on per-seed accuracies |
| **Effect size** | Paired mean difference; Cliff's delta; Cohen's d_z |
| **Confidence interval** | 95% percentile bootstrap, 10,000 resamples, fixed seed |
| **Potential confounds** | (a) **Transfer-task difficulty confound**: if the transfer task is near-ceiling or near-floor for both arms, the contrast has no resolution. **Guard:** task-type difficulty is measured and reported; a transfer task that is solved by >90% or <10% of all arms is flagged as uninformative *before* the hypothesis is evaluated. (b) **Recall confound**: transfer may reward having memorised more facts rather than having structured them. **Guard:** the transfer task is constructed so the required relation is inherited but the entity is not. |
| **Considered unsupported if** | Adjusted p > 0.05; or the point estimate favours F; or the transfer task is flagged uninformative by the difficulty guard (in which case the hypothesis is **not testable with the current design**, not "unsupported") |

### 2.4 Hypothesis discipline

* These five hypotheses were specified **before** any GAL 2.3 data
  existed.
* The GAL 2.2 results were **not** used to alter them. The mapping
  GAL 2.2 H1→GAL 2.3 H1, H2→H2 is a continuation of the same claims, and
  GAL 2.2's inconclusive S2/H5 becomes GAL 2.3's **H3**, which is a
  *different* contrast (G vs F) from GAL 2.2's (E vs D+).
* GAL 2.2's results are reported alongside as prior context but are **not
  pooled** with GAL 2.3 data, because the arm definitions differ.
* Any hypothesis added after data collection must be labelled NEW and
  must not reuse the earlier result as its evidence.

---

## 3. Experimental conditions

Seven arms. The addition relative to GAL 2.2 is **G**, which exists
specifically to isolate governance from information availability.

| Arm | Memory inherited | Governance | Record count | Purpose |
|-----|-----------------|------------|-------------:|---------|
| **A** | none | — | 0 | Floor: no persistence |
| **B** | retrieved records | none | varies | Static retrieval baseline |
| **C** | copied records incl. rejected claims | none | varies | Poison propagation baseline |
| **D** | evidence-verified claims, frozen | verification only | N | Quality without adaptation |
| **E** | verified claims reconciled vs successor env | verification + retain/revise/reject/abstain | N | Adaptation at D's budget |
| **F** | verified claims **+ raw successor observations** | verification only, **no reconciliation markers** | N + M | **Information without governance** |
| **G** | verified claims + **matched** successor observations, reconciled | verification + full reconciliation | N + M | **Governance at F's information** |

**A, B, C, D, E** are carried forward from GAL 2.2 (unchanged definitions),
so results are comparable in interpretation.

**F is GAL 2.2's D+ promoted to a primary arm**, because GAL 2.3's
question is about it.

**G is new.** It holds the same underlying evidence as F, but the
successor observations are *reconciled* against the verified snapshot and
marked with `(REV)` / `(WDR)`.

### 3.1 Is G technically feasible?

**Yes.** The reconciliation machinery already exists in GAL 2.2's
`memory.py` (`adapt_to_successor_environment`): it maps successor
observations onto verified claims via `supersedes` / `invalidates` /
`confirms`, producing a reconciled set. G is therefore F's raw
observation records **filtered through the same reconciliation function
that E uses**, plus the governance markers.

The one genuine technical difficulty is **token-budget matching**: adding
`(REV)` / `(WDR)` markers to G costs tokens that F does not spend. §5.2
specifies the matching policy.

### 3.2 F vs G: the decisive contrast

```
F holds:  (VER) Obrexa property: molten          <- generation-0 value
          (REC) Obrexa property: dormant          <- successor observation, unmarked

G holds:  (REV) Obrexa property: dormant          <- reconciled, marked current
          (WDR) Corvane property: UNKNOWN (withdrawn)
```

Both arms have seen the same evidence. F cannot tell which of its two
records for `Obrexa` is current. G knows. If G outperforms F, **the
governance layer — not the information — produced the benefit.**

---

## 4. Critical experimental controls

### 4.1 What is held identical across all seven arms

| Control | Mechanism |
|---------|-----------|
| Base model | One `InferenceConfig` dataclass; per-arm drift is structurally impossible |
| Model version | Model **digest** pinned in the lock, not just the name |
| System instructions | One instruction block, byte-identical; verified by a single shared `instruction_sha256` across all records |
| Evaluation tasks | Same task set for every arm within a seed |
| Generation settings | Frozen in the environment lock: temperature 0.0, repeat_penalty 1.0, num_predict 128, top_p 1.0, seed 42, `think=False`, structured JSON schema |
| Context limits | Single `num_ctx` from the model definition |
| Evidence exposure | Same acquisition, verification and successor-environment splits for all arms; the evaluation split is never exposed |
| Inference calls | Exactly one call per (arm, seed, task). No retries within an arm unless an infrastructure failure occurs |
| Retry policy | Identical for all arms: max 2, 5.0 s delay, recorded in `retry_history` |
| Compute allocation | Same number of calls, same settings, same max output tokens per arm |
| Retrieval procedure | Deterministically rendered from the arm's own memory state; no sampling, no ordering heuristics |

### 4.2 What is deliberately *not* controlled

| Not controlled | Why |
|----------------|-----|
| Record count across B, C vs D, E, F, G | Equalising B and C to D would require deleting exactly the poisoned claims, which selects the outcome being measured. The difference is measured and reported. |
| Prompt tokens in aggregate | Total prompt size differs across arms because their memories differ. **Reported, never equalised by padding.** |

### 4.3 Oracle isolation

The evaluation oracle is held in a separate structure that no
model-facing component receives. Verified by:

1. A structural check: the prompt-building function's only inputs are the
   task record and the arm's rendered memory.
2. A content check: every rendered prompt is scanned for oracle answer
   values; any hit for an arm that should not hold that value fails the
   run.
3. A ledger check: the evaluation ledger contains no `answer_set`,
   `scoring_oracle`, `expects_abstention` or equivalent field.

### 4.4 Independent splits

| Split | Contents | Who sees it |
|-------|----------|-------------|
| Acquisition | Facts an agent observed | Generation-0 construction only |
| Verification | Claims + their verification status | Verification stage only |
| Successor environment | Generation-1 observations | Reconciliation stage only |
| Evaluation | Held-out tasks + private oracle | Evaluation stage only; the oracle never enters a prompt |

Splits are independent: no evaluation task's answer may be derivable from
the acquisition split without going through the intended mechanism.

---

## 5. Information-budget controls

### 5.1 Principles (carried forward from GAL 2.2, plus one addition)

1. **Measure, do not estimate.** Token counts come from the real Qwen3
   tokenizer (vendored, SHA-256 pinned), not from a character count.
2. **No padding.** Unused budget stays empty. Padding is a hint channel:
   a model can infer content from filler length.
3. **No truncation of the treatment.** A ceiling breach aborts the run
   rather than dropping records, because dropping the first record
   removed would drop exactly the rejected or reconciled claim the
   experiment measures.
4. **Uniform marker widths.** Every governance marker must cost the same
   number of tokens, so a record's cost depends only on its content, never
   on which arm produced it. `(REC) (CLM) (VER) (REV) (WDR)` are all 3
   tokens under the Qwen3 tokenizer; the bracket family is not uniform
   (`[CLM]` = 4 tokens).
5. **NEW in GAL 2.3 — content-matched record sets for F and G.** F and G
   must present the *same set of underlying facts*, differing only in
   reconciliation and marking. See §5.3.

### 5.2 The F/G budget problem, and its resolution

**Problem.** G's records carry `(REV)` / `(WDR)` markers that F's do not.
If the reconciled record also differs in content length from the raw
record, G may consume more tokens than F. A G-over-F difference would
then be confounded with information quantity.

**Resolution — three-part match.**

1. **Same underlying fact set.** F and G are constructed from the same
   claim and observation lists. Neither adds or removes a fact. This is
   enforced by a test that asserts the underlying fact sets are identical.
2. **Equal-ceiling policy.** Both arms are subject to the same memory
   token ceiling. The ceiling is an *abort guard*, not a clip target.
3. **Explicit tolerance, with a realised-gap report.** The realised
   |F − G| memory-token gap must be ≤ 5 tokens (≤ ~4% of the ~127-token
   memory block), matching the tolerance GAL 2.2 used for D vs E. The
   realised gap is recorded **per seed** in the results and reported in
   full. If the gap exceeds the tolerance on any seed, that seed's F/G
   contrast is flagged in the report rather than silently pooled.

**Acknowledged explicitly:** equal token budgets do **not** mean equal
information. F and G hold the same *facts*, but G's records are more
*informative about which fact is current* — that is the treatment, and no
token-budget policy can remove it. What the budget policy removes is the
competing explanation "G won because it saw more".

### 5.3 What the budget policy cannot fix

Even with matched fact sets and matched tokens, F and G differ in:

* **ordering** — G's records are reconciled (one record per subject),
  F's may contain two conflicting records for the same subject;
* **marker semantics** — G carries explicit provenance;
* **content resolution** — G's value for a revised claim is the current
  one; F's set contains both the old and the new, unresolved.

These differences **are the treatment**. The budget policy exists only to
prevent "G saw more" from being an alternative explanation. It cannot and
should not make F and G identical.

---

## 6. Causal diagram

```
                    ┌──────────────────────────────────────┐
                    │  GENERATION-0 ACQUISITION SPLIT      │
                    │  (independent of evaluation)         │
                    └───────────────────┬──────────────────┘
                                        │
                        ┌───────────────┴───────────────┐
                        ▼                               ▼
              ┌───────────────────┐          ┌─────────────────────┐
              │ VERIFICATION SPLIT │          │ SUCCESSOR ENVIRONMENT│
              │  (evidence status) │          │      SPLIT          │
              └─────────┬─────────┘          └──────────┬──────────┘
                        │                               │
                        └───────────────┬───────────────┘
                                        │
                    ┌───────────────────┴───────────────────┐
                    │        MEMORY CONSTRUCTION            │
                    │  (deterministic per arm)              │
                    └───────────────────┬───────────────────┘
                                        │
        ┌───────────────┬───────────────┼───────────────┬───────────────┐
        ▼               ▼               ▼               ▼               ▼
   ┌─────────┐   ┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐
   │ A: none │   │ B: raw  │     │ C: copy │     │ D: ver  │     │ E: ver+ │
   │         │   │  retr.  │     │  (all)  │     │  frozen │     │  adapt  │
   └────┬────┘   └────┬────┘     └────┬────┘     └────┬────┘     └────┬────┘
        │             │               │               │               │
        │             │               │               │        ┌──────┴──────┐
        │             │               │               │        ▼             ▼
        │             │               │               │   ┌─────────┐   ┌─────────┐
        │             │               │               │   │ F: ver+ │   │ G: ver+ │
        │             │               │               │   │ raw obs │   │ matched │
        │             │               │               │   │ (no rec)│   │ +adapt  │
        │             │               │               │   └────┬────┘   └────┬────┘
        └─────────────┴───────────────┴───────────────┴────────┴────────────┘
                                        │
                                        ▼
                    ┌───────────────────────────────────────┐
                    │      EVALUATION SPLIT (held out)       │
                    │   ┌───────────────────────────────┐   │
                    │   │   PRIVATE ORACLE (never in a  │   │
                    │   │        model-facing prompt)    │   │
                    │   └───────────────┬───────────────┘   │
                    └──────────────────┼───────────────────┘
                                       ▼
                    ┌───────────────────────────────────────┐
                    │  MODEL RESPONSE (identical settings)   │
                    └──────────────────┬────────────────────┘
                                       ▼
                    ┌───────────────────────────────────────┐
                    │  SCORING (oracle held outside)        │
                    └───────────────────────────────────────┘

MEASURED AND CONTROLLED (not arrows into the arm):
  base model + digest · generation settings · instruction block ·
  task set · context limit · token ceiling · retry policy ·
  compute per call · evidence splits · inference-call count

CONFOUND PATHS THE DESIGN DOES NOT REMOVE:
  arm ──► record count ──► prompt tokens ──► response
  arm ──► record ordering ──► response
  arm ──► marker presence ──► response          [THE TREATMENT for H3]
  arm ──► content resolution ──► response       [THE TREATMENT for H3]
```

---

## 7. Measurement plan

### 7.1 Primary outcome

Exact-match accuracy on valid, **answerable** evaluation tasks.
Denominator = responses with `result_status == "scored"` for that arm and
seed. The unanswerable task is excluded because it has no oracle answer;
it is measured separately as an abstention outcome.

**Experimental unit: the seed.** Task responses within a seed are
dependent (the audit measured between-arm per-seed correlations up to
r=0.72), so per-seed accuracy is the unit and contrasts are paired within
seed. A task-level analysis is reported only to quantify the error the
seed-level design avoids.

### 7.2 Secondary outcomes

Direct factual accuracy · group-reasoning accuracy · transfer
generalisation · adaptation/revision accuracy · **stale-claim retention
rate** · **false-assertion rate after withdrawal** · **correct abstention
rate** · **false-abstention rate** · contradiction resolution ·
rejected-claim propagation · invalidated-claim retention · response
completion rate · response parse success · latency · input/output tokens ·
**realised memory-token gap per arm pair, per seed**.

### 7.3 Failure accounting

Every intended evaluation is reported in exactly one of four categories:

| Category | Definition |
|----------|-----------|
| Valid | Non-empty, machine-parseable response |
| Empty | Empty response |
| Unparseable | Non-empty but not parseable under the answer schema |
| Infrastructure failure | Client exception, connection error, timeout, or non-`stop` done reason |

The identity `valid + empty + unparseable + infrastructure == intended`
is asserted per arm per seed. Infrastructure failures are **never**
excluded; they are reported as a separate rate so system reliability is
never confused with model capability.

### 7.4 Statistical analysis

| Element | Specification |
|---------|---------------|
| Null / alternative | Per hypothesis, §2.3 |
| Comparison | Paired within seed |
| Experimental unit | Seed (n per arm-set) |
| Primary test | **Exact paired sign-flip permutation via dynamic programming** — no Monte Carlo floor at any n |
| Effect sizes | Paired mean difference; Cliff's delta; Cohen's d_z |
| Confidence interval | 95% percentile bootstrap, 10,000 resamples, fixed RNG seed |
| Multiplicity | Holm–Bonferroni across the five primary hypotheses (H1–H5), α = 0.05 |
| Minimum attainable p | 2/(2^n + 1); at n=40 this is 1.8e-12, so exact resolution is not a limiting factor |
| Verdict vocabulary | **Supported** / **Not supported (opposite direction)** / **Inconclusive** / **Not testable with the current design** |

**Why the DP permutation:** GAL 2.2's Monte Carlo floor of 1e-5 made six
of its reported p-values conservative upper bounds rather than true values
(the audit found exact values up to 1,200× smaller). The DP method
computes the exact permutation distribution without enumeration, is
validated against brute-force enumeration, and removes the limitation
entirely.

---

## 8. What this design still cannot establish

Stated up front, so the report cannot overreach.

1. **Not neural learning.** External memory only; no weights change.
2. **Not real-world knowledge.** Synthetic fictional worlds.
3. **Not confirmatory.** Seed counts are planned in the preregistration;
   the design is still exploratory by modern standards.
4. **Not generalisable beyond one model.** One 4B model, Q4_K_M.
5. **H1 remains compound** — verification quality plus record quantity.
   A companion exploratory contrast quantifies the split.
6. **F vs G cannot be made information-identical.** They hold the same
   facts and the same token budget, but G's records are *more informative
   about currency*. That is the treatment, and no budget policy removes it.
   The design makes the *quantity* alternative uncompetitive; it does not
   and should not make the two arms equivalent.
7. **Marker semantics are read by the model.** If it does not understand
   `(REV)` / `(WDR)`, G's advantage shrinks. A legitimate outcome.
8. **Within-seed task dependence** is not removed by seed-level pairing.
9. **The three-agent collective design is NOT part of GAL 2.3.** It is
   specified separately for a future stage and must not be introduced here
   without separate approval.

---

## 9. Execution gate

**No GAL 2.3 model evaluation may run until the proposed preregistration is
approved.** The required sequence is:

1. Dataset-integrity tests (all splits independent; zero oracle leakage).
2. F/G content-match tests (identical underlying fact sets).
3. F/G budget-match tests (realised gap ≤ tolerance on every seed).
4. Seven-arm context-difference tests (all arms distinct; instruction
   block byte-identical).
5. Oracle-leakage tests.
6. Metric-arithmetic tests with controlled outcomes.
7. Immutable result-writing and collision tests.
8. Audit-harness run (all questions pass).
9. Preregistration lock + approval.

**Only after stages 1–9 pass** may model calls begin.
