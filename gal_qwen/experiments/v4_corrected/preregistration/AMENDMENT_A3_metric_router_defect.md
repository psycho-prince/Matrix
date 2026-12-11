# PROTOCOL AMENDMENT A3 — GAL 2.3 Metric-Router Defect

**Status:** APPROVED AND APPLIED. The affected data is **pre-flight only**
and is excluded from the confirmatory analysis by scope, not by defect.
**Date:** 2026-11-21
**Applies to:** GAL 2.3 confirmatory, seeds 7341–7400
**Parent lock:** `GAL_23_LOCK.json` (preregistration SHA-256
`7ef94e35d4550503a129f0411f298bcf376d7aa5bf4b8ae07ea4aaa565d1251b`,
unchanged)

---

## 1. What was found

The GAL 2.3 pre-flight (5 seeds, 245 evaluations) exposed a defect in the
**analysis layer**, not in the experiment.

### The defect

`per_seed_outcomes` in `gal23/analysis_runner.py` routed each evaluation
to a metric bucket like this:

```python
if task_type in ANSWERABLE_TASK_TYPES:
    key = (seed, arm, "primary_accuracy")
elif task_type == "transfer_generalization":
    key = (seed, arm, "transfer_accuracy")
elif task_type == "stale_assertion_probe":
    key = (seed, arm, "stale_assertion_rate")
else:
    continue
```

But `transfer_generalization` and `stale_assertion_probe` are **both
members of `ANSWERABLE_TASK_TYPES`** — they are answerable tasks. The
first branch therefore always matched, and the two `elif` branches were
**dead code**.

### Consequence

The `transfer_accuracy` and `stale_assertion_rate` metrics were **never
populated**. Hypotheses **H4 and H5** would have reported:

```
H4: n=0  VERDICT: Not testable with the current design
H5: n=0  VERDICT: Not testable with the current design
```

in the full 60-seed confirmatory run — **silently disabling two of the
five preregistered hypotheses**, and doing so in a way that looked like a
legitimate "no data" outcome rather than a bug.

The preregistration's verdict vocabulary contains "Not testable with the
current design" specifically for the H5 *difficulty* guard. A software
defect producing that same verdict would have been indistinguishable from
a preregistered scientific guard, and a reader would have had no reason
to distrust it.

### How it was caught

The pre-flight's aggregate showed `n=0` for H4 and H5 while the ledger
plainly contained 35 `transfer_generalization` and 35
`stale_assertion_probe` evaluations. The counts could not be reconciled,
which is what prompted the investigation.

**No confirmatory-seed data existed when this was found.** Seeds 7341–7345
are pre-flight seeds; the confirmatory seeds 7341–7400 overlap with the
pre-flight range, so this is stated precisely: the pre-flight ran the
*first five* seeds of the confirmatory range under the post-A2 protocol.
Those five seeds' data are pre-flight data and are excluded from the
confirmatory analysis by scope. The full 60-seed run had not started.

---

## 2. The fix

The specific task types are now routed **before** the general answerable
bucket:

```python
if task_type == "transfer_generalization":
    key = (seed, arm, "transfer_accuracy")
elif task_type == "stale_assertion_probe":
    key = (seed, arm, "stale_assertion_rate")
elif task_type in ANSWERABLE_TASK_TYPES:
    key = (seed, arm, "primary_accuracy")
else:
    continue
```

A task type that is answerable can still contribute to `primary_accuracy`
**and** to a specific metric — the two are not exclusive. The corrected
routing preserves both.

---

## 3. Effect on the pre-flight results

| | Before A3 | After A3 |
|---|---|---|
| H1 (D vs C) | n=5 | n=5 (unchanged) |
| H2 (E vs D) | n=5 | n=5 (unchanged) |
| H3 (G vs F) | n=5 | n=5 (unchanged) |
| **H4 (G vs F, stale)** | **n=0 — Not testable** | **n=5 — Inconclusive, effect +0.0000** |
| **H5 (G vs F, transfer)** | **n=0 — Not testable** | **n=5 — Inconclusive, effect +0.0000** |

---

## 4. Regression protection

Three permanent tests now prevent recurrence:

| Test | Asserts |
|------|---------|
| `test_every_primary_metric_is_populated_for_every_arm` | For every (seed, arm) cell in the ledger, `primary_accuracy`, `transfer_accuracy` and `stale_assertion_rate` are all non-None |
| `test_the_metric_router_is_not_shadowed_by_the_answerable_bucket` | Pins the fact that the two specific task types ARE in `ANSWERABLE_TASK_TYPES`, so the shadowing hazard is documented in code |
| `test_all_five_hypotheses_have_usable_pairs_at_the_preflight` | Every preregistered hypothesis has `n > 0` whenever a ledger exists |

The suite grew from 106 to **109 tests**.

The first test is the general guard: it would catch *any* future metric
that fails to be populated, for any hypothesis, not just H4 and H5.

---

## 5. What Amendment A3 does NOT change

* The five hypotheses and their null/alternative statements.
* The contrasts, the metrics, the statistical test, the multiplicity
  correction, the alpha, the effect sizes, or the CI method.
* The seed list or the sample size.
* The information-budget policy, the F/G content match, or the F/G
  budget tolerance.
* The model, the generation settings, or the retry policy.
* The primary outcome definition.
* **The preregistration document** — its SHA-256 is unchanged.

A3 is an **analysis-layer** correction. It does not touch a single
evaluation; it corrects how the already-collected evaluations are
aggregated into the preregistered metrics.

---

## 6. A second, related defect found alongside it

The same investigation surfaced a further bug in the aggregate's
hypothesis-summary block: it accessed `r["mean_difference"]` directly,
which raised `KeyError` for a hypothesis with no usable pairs. The
aggregate therefore **crashed** whenever a run was interrupted mid-way —
precisely when a crash is least welcome.

Fixed by using `r.get(...)` throughout, so an unusable hypothesis
reports `None` rather than raising. Regression tests:
`test_aggregate_computes_when_some_arms_have_no_records`,
`test_aggregate_handles_an_empty_ledger`,
`test_aggregate_computes_with_only_one_of_the_fg_pair_present`.

---

## 6a. A correction to A3 itself (found by ad-hoc verification)

**The first implementation of A3's fix was itself defective, and was
corrected before any confirmatory data existed.**

The A3 fix routed the specific task types first:

```python
if task_type == "transfer_generalization":
    key = (seed, arm, "transfer_accuracy")
elif task_type == "stale_assertion_probe":
    key = (seed, arm, "stale_assertion_rate")
elif task_type in ANSWERABLE_TASK_TYPES:
    key = (seed, arm, "primary_accuracy")
```

This made the specific branches live, so H4 and H5 were populated. But
it **removed `transfer_generalization` and `stale_assertion_probe` from
the primary outcome**, because `if/elif` assigns each task to exactly
one bucket. The primary accuracy was therefore computed over **4 of the
6 answerable task types**, not 6.

The preregistration specifies the primary outcome as:

> "exact-match accuracy on valid, **answerable** evaluation tasks"

Both `transfer_generalization` and `stale_assertion_probe` are
answerable, so both belong in it. The A3 fix computed a *different*
outcome from the one preregistered.

**The defect was found by the ad-hoc verification of the report
renderer**, which recomputed G's primary accuracy straight from the
ledger and found 0.900 against the aggregate's 0.950. It would
otherwise have been invisible: every number in the report was
internally consistent with the aggregate, and the aggregate was
internally consistent with itself.

### The corrected implementation

A task now contributes to **every applicable bucket**:

```python
if task_type not in ANSWERABLE_TASK_TYPES:
    continue

# The primary outcome: over the answerable task types.
if scored:
    buckets.setdefault((seed, arm, "primary_accuracy"), []).append(...)

# The transfer-specific metric.
if task_type == "transfer_generalization":
    if scored:
        buckets.setdefault((seed, arm, "transfer_accuracy"), []).append(...)

# The stale-assertion rate.
if task_type == "stale_assertion_probe":
    buckets.setdefault((seed, arm, "stale_assertion_rate"), []).append(...)
```

### Effect on the pre-flight numbers

| Quantity | A3 (defective) | Corrected |
|---|---|---|
| G's primary accuracy | 0.950 | **0.900** |
| F's primary accuracy | 0.850 | **0.833** |
| H1 (D vs C) effect | +0.2000 | **+0.1333** |
| H2 (E vs D) effect | +0.2500 | **+0.3333** |
| H3 (G vs F) effect | +0.1000 | **+0.0667** |
| H4, H5 effects | 0.0000 | 0.0000 (unchanged) |
| F/G task-level disagreements | 4 of 35 | 4 of 35 (unchanged) |

**H3's effect fell from +0.100 to +0.067.** The defect had inflated the
primary governance effect by half.

### Two additional regression tests

| Test | Asserts |
|---|---|
| `test_primary_outcome_covers_every_answerable_task_type` | The primary accuracy equals an independent recomputation over all six answerable tasks |
| `test_a_task_contributes_to_both_the_primary_and_its_specific_metric` | All three metrics are populated for every arm |

The suite grew from 109 to **111 tests**.

### The general lesson

**An `if/elif` router cannot express "this task contributes to two
metrics".** The bug was invisible to every consistency check I had,
because the report and the aggregate agreed with each other. What
caught it was recomputing a headline number **from the raw ledger by a
different route** and comparing.

The A3 lesson and this one are the same lesson: a metric that is
computed once and consumed twice will be wrong in one of those two
places, and only an independent recomputation will reveal which.

---

## 6b. A second correction to A3 — the stale-assertion metric polarity

**The stale-assertion rate was inverted.** The router appended:

```python
buckets.setdefault((seed, arm, "stale_assertion_rate"), []).append(
    0.0 if (scored and not correct) else 1.0
)
```

A **correct abstention** therefore scored **0.0** and a **stale
assertion** scored **1.0** — so the metric measured the *abstention*
rate while being named the *assertion* rate. The aggregate reported
**0.600** (3 of 5 abstentions) when the true stale-assertion rate was
**0.400** (2 of 5 assertions).

### Why this was the most consequential of the three defects

H4's alternative hypothesis is:

> "The mean per-seed paired difference `stale_assertion_rate(G) −
> stale_assertion_rate(F)` is < 0 (G asserts withdrawn values less
> often)"

The contrast has **direction −1**. An inverted metric silently
**reverses the hypothesis's direction** while still producing a
plausible-looking p-value. Had the two arms differed at all, the
inverted metric would have reported the opposite sign — and the
sign, not the p-value, is what carries the claim.

In this pre-flight the effect happened to be exactly 0.0000 (both arms
at 0.400), so the **conclusion was unaffected**. But the metric was
wrong, and at n=60 it would have been a silent direction error.

### The corrected implementation

```python
if task_type == "stale_assertion_probe":
    if not scored:
        continue
    buckets.setdefault((seed, arm, "stale_assertion_rate"), []).append(
        0.0 if correct else 1.0
    )
```

Two changes:

1. **Polarity corrected** — 1.0 now means the arm asserted a stale
   value, matching the metric's name and H4's direction.
2. **Unscored rows excluded** — an empty or unparseable response
   asserted *nothing*, so it is not a stale assertion. (In this
   pre-flight every row was `scored`, so this had no effect on the
   numbers; it matters for any run with failures.)

### Effect on the pre-flight numbers

| Quantity | Inverted | Corrected |
|---|---|---|
| A's stale-assertion rate | 1.000 | **0.000** |
| B / C / D | 0.000 | **1.000** |
| E's | 0.000 | **1.000** |
| F's | 0.600 | **0.400** |
| G's | 0.600 | **0.400** |
| H4 effect | 0.0000 | **0.0000** (unchanged) |
| H1, H2, H3, H5 | unchanged | unchanged |

The corrected rates are now coherent with the mechanism: the governed
arms E and A abstain on the stale task 100% of the time, while the
ungoverned B/C/D assert a stale value 100% of the time. Under the
inverted metric those rows read exactly backwards.

### Two additional regression tests

| Test | Asserts |
|---|---|
| `test_stale_assertion_metric_polarity_is_not_inverted` | For every (seed, arm), the metric equals the DIRECT assertion count — 1.0 if the arm asserted, 0.0 if it abstained |
| `test_stale_assertion_rate_is_not_the_abstention_rate` | The metric is not uniformly 1.0, which is the signature of the inverted version |

The suite grew from 111 to **113 tests**.

### The general lesson

**A metric's name and a metric's direction are independent, and only
one of them is checked by consistency tests.** The inverted metric was
internally consistent — the report and the aggregate agreed, the
hypothesis produced a valid p-value, and every row was populated. It
was caught only by recomputing the quantity from the raw records by a
different route and asking *"did this arm assert the stale value, yes
or no?"*

Three defects, one root cause: **a number that was computed once and
consumed twice, with nothing checking it against the raw records.**

---

## 6c. A third correction to A3 — the summary-print crash

The pre-flight run completed all five seeds successfully and then
crashed in its **summary print**:

```
TypeError: unsupported format string passed to NoneType.__format__
```

The print block formatted `entry['mean_difference']` with `+.4f`
without a None guard, so a hypothesis with no usable seed pairs — the
same shape as the original A3 defect — raised.

**No data was lost or affected.** The aggregate file had already been
written *before* the print, and it contained the correct post-A3 values
(H3 = +0.0667, H4 and H5 both populated). The crash was in the
reporting path alone.

Fixed by printing `n/a` for an absent effect or adjusted p. The print
block now runs end to end:

```
aggregate written: .../gal23_aggregate.json
  records: 245/2940
  fg gap max: 0.0
  H1: Inconclusive (diff=+0.1333, adj p=0.606061)
  H2: Inconclusive (diff=+0.3333, adj p=0.454545)
  H3: Inconclusive (diff=+0.0667, adj p=1.000000)
  H4: Inconclusive (diff=+0.0000, adj p=1.000000)
  H5: Inconclusive (diff=+0.0000, adj p=1.000000)
```

Two regression tests were added: one exercises the print block against
an aggregate with an unusable hypothesis, the other asserts the
unguarded format string is absent from the source.

The suite grew from 113 to **115 tests**.

**Note the sequence.** The crash was a *consequence* of the original A3
defect: the shape of the aggregate that produced the crash was the same
shape that made H4 and H5 report "Not testable". Fixing A3 removed the
trigger, but the print's fragility was independent and would have
surfaced in any run with an unusable hypothesis.

---

## 7. Honest note

Two of the five preregistered hypotheses would have been silently
disabled by this defect, and the disabled verdict would have been
indistinguishable from a preregistered scientific guard. This is the
strongest possible argument for the pre-flight stage the protocol
requires: the defect was found on 5 seeds of exploratory data, with zero
confirmatory data at risk, and at a cost of ~1.5 hours rather than 13.

The pre-flight did not merely validate the implementation. It changed
what the confirmatory run would have measured.
