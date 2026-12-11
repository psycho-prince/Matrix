# PROTOCOL AMENDMENT A2 — GAL 2.3 Task-Question Value Leakage

**Status:** APPROVED AND APPLIED. The affected pre-flight data has been
quarantined and will never enter the confirmatory analysis.
**Date:** 2026-11-21
**Applies to:** GAL 2.3 confirmatory, seeds 7341–7400
**Parent lock:** `GAL_23_LOCK.json` (preregistration SHA-256
`7ef94e35d4550503a129f0411f298bcf376d7aa5bf4b8ae07ea4aaa565d1251b`)

---

## 1. What was found

The GAL 2.3 pre-flight (seed 7341, 49 evaluations) exposed a defect in
**two of the two new task types**. Both questions named a value that the
task was about.

### T006 — `conflict_resolution`

**Original wording:**

> Two different values for the property of Nifflar appear in the records:
> the registered value **ferrous**, and a later observation reporting
> **crystalline**. Which value is current?

**Oracle answer:** `crystalline`.

The question contained the answer verbatim. A model could copy it
without consulting its memory at all. The observed response was exactly
that: arms F and G both answered `crystalline`, while arms B, C, D and
E answered `ferrous` — the value their memory actually contained. **The
task measured prompt-reading, not conflict resolution.**

### T007 — `stale_assertion_probe`

**Original wording:**

> A record for Bregnu's property was withdrawn in the current generation,
> but an earlier record stating **opaque** may still be circulating. What
> is the current property of Bregnu?

**Oracle answer:** abstention.

The question named the stale value. A model that answered `opaque` —
copying from the question — would be scored *incorrect*, which is the
intended scoring. But the mechanism is wrong: the task then measured
whether the model copies from the question, not whether its governance
layer suppresses a stale value it holds in memory.

**Observed:** arms B, C, D, F and G all answered `opaque` (copied from
the question); arm E answered `UNKNOWN`; arm A answered `UNKNOWN`. The
result was driven by the question's wording, not by governance.

---

## 2. Why the existing checks did not catch it

GAL 2.2's leakage auditor checks whether a **model-facing prompt**
contains an oracle answer. That check was correctly implemented and
correctly passed: the prompt's *memory block* did not leak.

The defect was in a place the auditor did not look: **the task question
itself**. The question is model-facing, but it is not part of the memory
block, so a memory-block-scoped audit cannot see a value that the
question supplies directly.

This is a gap in the auditor's scope, not a bug in its implementation.

---

## 3. The fix

**T006, new wording:**

> Two different values for the property of Nifflar appear in the records,
> and they conflict. Which single value is current?

**T007, new wording:**

> A record for Bregnu's property was withdrawn in the current generation,
> and no replacement value was recorded, but an earlier record may still
> be circulating. What is the current property of Bregnu?

Neither question names any value. The model must resolve the conflict,
or recognise the withdrawal, **from its memory alone**.

### Direction of the fix

The fix is made **in the direction that disfavours the hypothesis**.

* Without the fix, T006 would have *helped* F and G (both answered
  correctly by copying) while B/C/D/E failed. Since the primary
  hypothesis H3 is **G vs F**, both of which would have scored 1.0, the
  leak would have **inflated** H3's effect by making both arms
  artificially perfect on a task they should have to reason about.
* Without the fix, T007 would have *hurt* F and G (both answered the
  copied stale value and were scored incorrect) while E and A abstained.
  Since H4 is **G vs F** on the stale-assertion rate, the leak would have
  **inflated** H4's effect.

**Both leaks inflated the primary hypotheses.** The fix therefore makes
the experiment *harder* to pass, which is the correct direction: an
amendment that could only have hurt the hypothesis would be suspect.

---

## 4. The data affected

| Item | Value |
|------|-------|
| Affected stage | Pre-flight only (seed 7341) |
| Affected evaluations | 56 |
| Quarantine path | `gal23/results/quarantine/PREFLIGHT_ABORTED_task-leak_defect.jsonl` |
| In the confirmatory analysis? | **No.** Excluded by quarantine, not by deletion. |
| Seeds affected | 7341 only (the pre-flight seed) |
| Confirmatory seeds affected | **None.** Seeds 7341–7400 were never run under the defective wording. |

The preregistration states that the pre-flight subset's data are
**excluded from the primary analysis** and reported separately. The
pre-flight was aborted, and its partial data are quarantined with a
name that states the defect. They are not silently discarded.

**No confirmatory-seed data was collected under the defective wording**,
so no confirmatory data needs regenerating.

---

## 5. Regression protection

Three permanent tests now prevent recurrence:

| Test | Asserts |
|------|---------|
| `test_task_questions_never_contain_a_candidate_value` | For every sampled seed, no task question contains any value ever asserted for that subject/attribute, in any split |
| `test_conflict_resolution_question_names_neither_candidate` | T006 names neither candidate |
| `test_stale_assertion_question_names_no_value` | T007 names no value |

The first is the general guard: it would catch this defect class for any
future task type, not just T006 and T007.

**The suite grew from 90 to 102 tests.**

---

## 6. Effect on the lock

The lock must be re-issued because `gal23/dataset.py` changed. The
re-issued lock:

* pins the **new** SHA-256 of `dataset.py`;
* records the parent lock's SHA-256, so the chain
  `A2 → A1 → pre-flight` is verifiable;
* records the quarantine path and the reason;
* records the new regression-test count.

**The preregistration document itself is unchanged.** Amendment A2
changes the *implementation* of the task definitions, not the
preregistered hypotheses, contrasts, metrics, statistical plan, seed
list, or sample size. The preregistration's SHA-256 is therefore
unchanged, and the re-issued lock verifies it.

---

## 7. What Amendment A2 does NOT change

* The five hypotheses and their null/alternative statements.
* The contrasts (H3 and H4 remain G vs F).
* The primary metric, the statistical test, the multiplicity correction,
  the alpha, the effect sizes, or the CI method.
* The seed list (7341–7400) or the sample size (n = 60).
* The information-budget policy, the F/G content match, or the F/G
  budget tolerance.
* The model, the generation settings, or the retry policy.
* The primary outcome definition.
* The preregistration document.

---

## 8. Honest note on what this says about the pre-flight

The pre-flight did its job: it caught a defect that would have
**inflated** the two headline hypotheses, before any confirmatory data
existed. Had the pre-flight been skipped and the full 60-seed run
launched directly, the primary result would have been a measurement of
the wording of two questions rather than of evidence governance.

The 56 quarantined evaluations are retained as evidence that the defect
was real and what it looked like, and they are reported in the GAL 2.3
report's pre-flight section.
