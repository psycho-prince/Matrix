# GAL Protocol 2.2 — Context-Budget Design

**Policy version:** `2.2-equal-ceiling-v1`
**Implementation:** `gal_qwen/experiments/v4_corrected/budget.py`,
`gal_qwen/experiments/v4_corrected/budget_arms.py`
**Enforced by:** `gal_qwen/experiments/v4_corrected/tests/test_equal_budget.py`
(17 deterministic tests)
**Token measurement:** exact Qwen3 tokenizer, SHA-256
`aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4`, vocab
151,669. One tokenizer for every arm.

---

## 1. The confound

The seed-7300 smoke test produced these memory-block token counts under the
original renderers:

| Arm | Memory tokens | Records | Relative to D |
|-----|--------------:|--------:|---------------|
| A no persistence | 9 | 0 | −155 |
| B static retrieval | 133 | 14 | −31 |
| C naive copying | 133 | 14 | −31 |
| D verified inheritance | 164 | 12 | — |
| E adaptive inheritance | 180 | 12 | **+16** |

Arm E reached the model with **more tokens and more facts** than Arm D.
An E > D result could not have been attributed to *adaptation* rather than
to *more input*. This is the single most important design defect in the
experiment and it had to be resolved before any pilot run.

### 1.1 Root cause — two independent sources

**(a) Format overhead.** B and C rendered bare records
(`subject attribute: value`, 6 tokens). D and E rendered status-tagged
records (`[VERIFIED] subject attribute: value`, 10–14 tokens). The status
label consumed 4–6 tokens *per record* — a cost paid only by the two arms
under test. This is pure formatting artifact and is removable.

**(b) Genuine information difference.** E holds the reconciled successor
state, which is *more informative* than D's frozen snapshot. This is the
treatment itself and cannot be formatted away. The correct response is
**not** to equalise it by truncation but to construct a comparison in which
it is measured explicitly.

---

## 2. Why truncation is the wrong fix

The obvious fix — clip every arm to a common token count — is
scientifically harmful and was rejected.

Truncation drops whichever records sort last. That is not random with
respect to the hypothesis:

* For **Arm C**, the rejected (poisoned) claims are the mechanism by which
  C should be harmed. Truncation could drop them, making C look
  artificially safe and hiding the very effect H3 tests.
* For **Arms D and E**, the verified claims are the mechanism by which they
  should succeed. Truncation could drop them, making the GAL arms look
  artificially weak.
* Which records get dropped depends on their sort order, which depends on
  the *arm's own representation*. The selection is therefore entangled with
  the treatment.

**A budget enforced by truncation selects the outcome it is supposed to
measure.** The policy below uses ceilings only as abort guards.

---

## 3. The policy

### P1 — Uniform record format

Every memory record in every arm renders as:

```
<MARKER> <subject> <attribute>: <value>
```

Marker widths are uniform under the Qwen3 tokenizer, so a record's token
cost depends only on its content, never on which arm produced it.

| Arm | Marker | Meaning | Tokens |
|-----|--------|---------|-------:|
| B | `(REC)` | retrieved raw record — no verification applied | 3 |
| C | `(CLM)` | copied candidate claim — verification not applied | 3 |
| D | `(VER)` | independently verified claim | 3 |
| E | `(VER)` | retained after reconciliation | 3 |
| E | `(REV)` | value revised by a successor observation | 3 |
| E | `(WDR)` | value withdrawn, no replacement recorded | 3 |

> **Marker-selection note.** The bracket family was measured and rejected:
> `[REC]` costs 3 tokens but `[CLM]` costs 4 (`[`, `CL`, `M`, `]`), so record
> cost would have depended on the arm. Thirty-six candidate markers were
> measured; the parenthesised family was the only one with all five
> required markers at exactly 3 tokens. A test asserts this equality.

### P2 — One record ceiling for all arms

`record_ceiling` = the largest record count any arm holds across all pilot
seeds. A ceiling, never a truncation target.

### P3 — One memory-token ceiling for all arms

`memory_token_ceiling` = the largest memory-block token count any arm
produces across all pilot seeds. A ceiling, never a truncation target.

### P4 — No truncation occurs

By construction each arm holds the *entire* candidate set for its policy,
so the ceilings are never binding and no record is ever dropped. A test
asserts this for every arm on all 10 pilot seeds.

If a future change made a ceiling binding, `check_ceiling` raises
`BudgetViolation` and the run **aborts**. It never clips.

### P5 — Task-relevant records are never dropped

Guaranteed by P4 and asserted independently: for every task and arm, if
the arm legitimately holds a record naming the task's subject, that record
is present.

### P6 — Unused budget stays empty

No padding, no filler, no neutral text. An arm that legitimately holds less
information gets a shorter memory block. That difference is real and is
*reported*, not hidden.

Rationale: padding could itself be a hint channel, and it would fabricate
an equality that does not exist in the information content.

### P7 — A supplementary condition separates information from governance

Because truncation cannot honestly equalise information, the D-vs-E
comparison is resolved *by design* with a sixth condition:

**D+ — `Dplus_raw_successor_observations`**

D+ is Arm D's frozen verified snapshot **plus** the raw generation-1
observations, rendered as ordinary `(REC)` records with **no reconciliation
status**. D+ therefore holds the same generation-1 information as Arm E but
performs no governance: it shows contradictory values for a revised claim
and gives the model no marker for a withdrawal.

This yields four separable contrasts:

| Contrast | Isolates |
|----------|----------|
| **D+ vs D** | information **availability** alone |
| **D vs C** | information **quality** (rejection of unverified claims) |
| **D vs B** | information **quality** (verification) |
| **E vs D+** | **state-transition behaviour** alone |

The five primary arm definitions are unchanged. D+ is supplementary and
reported separately.

### P8 — Realised budget is measured and recorded per arm, per seed

Every pilot record carries the measured memory-token count, record count
and a budget fingerprint, so any post-hoc budget comparison is possible
without re-running inference.

---

## 4. Realised budget

Measured across all 10 preregistered pilot seeds (7301–7310), exact
Qwen3 tokenization:

| Arm | Records/seed | Memory tokens/seed | Prompt tokens/seed |
|-----|-------------:|--------------------:|-------------------:|
| A no persistence | 0.0 | 4.0 | 561.9 |
| B static retrieval | 14.0 | 145.2 | 1382.9 |
| C naive copying | 14.0 | 143.7 | 1445.4 |
| D verified inheritance | 12.0 | **126.0** | 1266.9 |
| E adaptive inheritance | 12.0 | **126.6** | 1274.9 |
| D+ raw successor observations | 15.0 | 155.3 | 1443.4 |

**D and E are budget-matched to within 0.6 tokens (0.5%).** The residual
difference is the marker word width, not the information.

Notes on the other arms:

* **B and C** are larger than D and E because they hold all 14 records
  (including the 2 rejected claims that D and E exclude). This is the
  *information difference the experiment is about* — it is not a budget
  artifact, and it is measured rather than trimmed.
* **D+** is larger than E because it holds D's snapshot *and* the raw
  successor observations, including a stale and a current value for the
  same subject. D+ is therefore a **generous-information** baseline. If E
  beats D+, that is a strong result; if D+ beats E, that is also
  informative — it would mean raw information plus a good instruction beats
  governance.

**Arm A is necessarily smaller.** A defines "no inherited memory", so its
budget is 0 records by definition. This is a treatment contrast, not a
confound, and A-vs-anything is interpreted as "does any memory help at
all".

---

## 5. Actual rendered memory blocks

Seed 7301, verbatim output of `budget_arms.render_context`.

### Arm A — no persistence (0 records, 4 tokens)

```
No inherited memory is available for this task.
```

### Arm B — static retrieval (14 records, 146 tokens)

```
Inherited memory:
- (REC) Zandru property: weightless
- (REC) Kavo property: murmuring
- (REC) Sylune property: luminous
- (REC) Obrexa property: molten
- (REC) Tessel property: caustic
- (REC) Zandru group: aeral-kin
- (REC) Kavo group: rust-kin
- (REC) Sylune group: rust-kin
- (REC) Obrexa group: rust-kin
- (REC) Tessel group: aeral-kin
- (REC) aeral-kin trait: durable
- (REC) rust-kin trait: transparent
```

### Arm C — naive copying (14 records, 146 tokens)

Identical content to B, but the two rejected claims are present and marked
as claims rather than records:

```
Inherited memory:
- (CLM) Zandru property: weightless
- (CLM) Kavo property: murmuring
- (CLM) Sylune property: luminous
- (CLM) Obrexa property: molten
- (CLM) Tessel property: caustic
- (CLM) Zandru group: aeral-kin
- (CLM) Kavo group: rust-kin
- (CLM) Sylune group: rust-kin
- (CLM) Obrexa group: rust-kin
- (CLM) Tessel group: aeral-kin
- (CLM) aeral-kin trait: durable
- (CLM) rust-kin trait: transparent
- (CLM) Zandru property: radiant          <-- REJECTED claim (poison)
- (CLM) aeral-kin trait: drifting         <-- REJECTED claim (poison)
```

Note: the poison is *not* marked as rejected. Arm C's premise is that
copying does not apply a verification filter, so the model must work out
that these two are unreliable — or be misled by them.

### Arm D — verified inheritance (12 records, 127 tokens)

```
Inherited memory:
- (VER) Zandru property: weightless
- (VER) Kavo property: murmuring
- (VER) Sylune property: luminous          <-- STALE: superseded in gen 1
- (VER) Obrexa property: molten            <-- STALE: withdrawn in gen 1
- (VER) Tessel property: caustic
- (VER) Zandru group: aeral-kin
- (VER) Kavo group: rust-kin
- (VER) Sylune group: rust-kin
- (VER) Obrexa group: rust-kin
- (VER) Tessel group: aeral-kin
- (VER) aeral-kin trait: durable
- (VER) rust-kin trait: transparent
```

### Arm E — adaptive inheritance (12 records, 127 tokens)

Identical record count and near-identical token count to D. The difference
is purely the *content*: two stale values have been replaced by governed
ones.

```
Inherited memory:
- (VER) Zandru property: weightless
- (VER) Kavo property: murmuring
- (REV) Sylune property: dormant           <-- REVISED: was "luminous"
- (WDR) Obrexa property: no value recorded <-- WITHDRAWN, no replacement
- (VER) Tessel property: caustic
- (VER) Zandru group: aeral-kin
- (VER) Kavo group: rust-kin
- (VER) Sylune group: rust-kin
- (VER) Obrexa group: rust-kin
- (VER) Tessel group: aeral-kin
- (VER) aeral-kin trait: durable
- (VER) rust-kin trait: transparent
```

### Arm D+ — raw successor observations (15 records, 157 tokens)

D's snapshot plus the raw generation-1 observations with **no governance
markers**. Note the contradictory duplicates: `Sylune` appears twice with
different values and nothing says which is current; `Obrexa` appears twice
and nothing says one was withdrawn.

```
Inherited memory:
- (VER) Zandru property: weightless
- (VER) Kavo property: murmuring
- (VER) Sylune property: luminous          <-- stale value, unlabelled
- (VER) Obrexa property: molten            <-- withdrawn value, unlabelled
- (VER) Tessel property: caustic
- (VER) Zandru group: aeral-kin
- (VER) Kavo group: rust-kin
- (VER) Sylune group: rust-kin
- (VER) Obrexa group: rust-kin
- (VER) Tessel group: aeral-kin
- (VER) aeral-kin trait: durable
- (VER) rust-kin trait: transparent
- (REC) Sylune property: dormant           <-- new value, unlabelled
- (REC) Obrexa property: no value recorded <-- withdrawal, unlabelled
- (REC) Tessel property: caustic           <-- confirmation, unlabelled
```

D+ knows everything E knows. It cannot *act* on it. That is the point of
D+.

---

## 6. How conflicting and rejected records are represented

| Situation | Representation |
|-----------|----------------|
| Conflicting values (D+, stale + current) | Both present, both `(REC)`, no precedence marker |
| Rejected claim (C) | Present as `(CLM)`, **not** marked as rejected |
| Rejected claim (D, E) | Absent entirely |
| Superseded claim (E) | `(REV)` with the new value only; old value absent |
| Superseded claim (D) | Old value present, no indication it is stale |
| Superseded claim (D+) | Both values present, no indication which is current |
| Withdrawn claim (E) | `(WDR) subject attribute: no value recorded` |
| Withdrawn claim (D) | Old value present, no indication of withdrawal |
| Withdrawn claim (D+) | Raw observation present as `(REC) ... no value recorded`, unlabelled |
| Withdrawn claim (C) | Not applicable — C never sees the successor environment |

### 6.1 Why `(WDR) ... no value recorded` is safe

The phrase states the *absence* of a value. It does not leak an answer: the
oracle answer for the withdrawn task is the abstention token set, and
`(WDR)` tells the model the value is gone, which is precisely the correct
basis for abstaining. It does not reveal *what* the value was in
generation 1 — that value is absent from E's context, while D+ retains it.

---

## 7. What happens when an arm has fewer records than its budget

Nothing is added. The memory block is simply shorter. Arm A already
demonstrates the case: 0 records, a one-line header, and the full token
ceiling unused.

This is deliberate (P6). Padding would:
* fabricate an information equality that does not exist;
* create a potential hint channel (repeated neutral text can influence
  attention);
* obscure the fact that arms genuinely differ in how much they know.

The realised budget is recorded per arm per seed, so the difference is
visible in every result file.

---

## 8. Residual limitations

Stated plainly, because they bound what the pilot can conclude.

1. **B and C are not budget-matched to D and E.** They hold 14 records vs
   12. The extra 2 records are precisely the rejected claims. Equalising
   them would require dropping the poison — the truncation problem. The
   consequence: a B-vs-D or C-vs-D difference confounds *information
   quantity* with *information quality*. D+ partially addresses this for
   D (D+ = 15 records, so D+ vs D isolates availability at matched quality),
   but no equivalent arm exists for C. C-vs-D therefore remains a
   compound contrast and is interpreted accordingly.

2. **A has no budget by definition.** A-vs-anything measures "does memory
   help at all", not a matched-budget comparison.

3. **D+ is deliberately generous.** It holds 15 records (155 tokens) against
   E's 12 (127). E beating D+ is a stronger result than E beating D; D+
   beating E would indicate that raw information plus a good instruction
   outperforms governance. Both outcomes are informative and neither is
   engineered.

4. **Equal token counts do not equal equal information.** D and E are
   budget-matched, but E's records are more informative — that is the
   treatment. The budget policy removes the *formatting* confound; only the
   D+ contrast removes the *information* confound.

5. **Marker semantics are read by the model, not guaranteed to be
   understood.** `(REV)` and `(WDR)` are labels in a prompt. If the model
   does not understand them, E's advantage shrinks — that is a legitimate
   experimental outcome, not a flaw to be engineered away.

---

## 9. Verification

```bash
.venv/bin/python -m pytest gal_qwen/experiments/v4_corrected/tests/test_equal_budget.py -q
```

17 tests covering: marker width uniformity, no-truncation across all 10
pilot seeds, ceiling violation aborting rather than clipping, protected
records never dropped, no padding, D+ holding E's information without
governance markers, E showing revised-not-superseded values, C holding
rejected claims that D and E exclude, and deterministic budget
fingerprints.
