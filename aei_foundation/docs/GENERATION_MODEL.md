# Multi-Generational Research Model

**Version:** 1.0
**Status:** Proposed specification, not yet implemented.
**Scope:** The G0 → G1 → G2 → G3 research design for studying whether
knowledge and capabilities accumulate across generations of agents that
share a base model but not a memory.

**Companions:** `KNOWLEDGE_LIFECYCLE.md`, `CAPABILITY_LIFECYCLE.md`,
`COLLECTIVE_INTELLIGENCE_DESIGN.md`.

---

## 0. The central design constraint

> **The same base model is used across all generations.**

This isolates **external knowledge evolution** from **weight evolution**.
If generation 2 outperforms generation 0, the cause must be the inherited
memory and capability snapshot — because the weights are identical and the
model digest is pinned.

This is the only way the programme can make a claim about *generational*
learning while remaining honest about not doing neural learning. The
distinction is not a caveat; it is the experimental control.

**What the model therefore does NOT test:**

* Whether weights improve across generations.
* Whether a larger or different model would behave differently.
* Whether a lineage could eventually exceed its ancestor's raw capability
  through inheritance alone.

**What it DOES test:**

* Whether accumulated, verified, reconciled knowledge produces a
  measurable successor improvement.
* Whether capabilities survive one, two and three inheritance transitions.
* Whether errors accumulate, stabilise or are corrected across generations.
* Whether the benefit is reproducible rather than an artefact of one
  generation's lucky snapshot.

---

## 1. Generation record

Every generation has an immutable identity and a complete record.

| Field | Type | Description |
|-------|------|-------------|
| `generation_id` | opaque string | Unique, content-addressed |
| `index` | int | 0, 1, 2, 3, … |
| `parent_generation_id` | opaque string or null | `null` for G0 |
| `ancestor_chain` | list | Full lineage, G0 first |
| `model_id` | string | Model name |
| `model_digest` | hex string | **Pinned digest.** Must be identical across all generations. |
| `generation_config` | object | Generation parameters, thresholds, seeds |
| `memory_snapshot_id` | opaque string | The snapshot this generation inherited |
| `capability_snapshot_id` | opaque string | The capability set this generation inherited |
| `acquisition_history_id` | opaque string | What this generation acquired |
| `evaluation_history_id` | opaque string | How this generation was evaluated |
| `reconciliation_history_id` | opaque string | How inherited knowledge was reconciled against new observations |
| `knowledge_claim_count` | int | Claims in the snapshot |
| `capability_count` | int | Capabilities in the snapshot |
| `created_utc` | ISO-8601 | When the generation was sealed |
| `content_hash` | hex string | SHA-256 over the canonical immutable fields |
| `audit_history` | list | Append-only provenance |

### 1.1 Immutability

A sealed generation is **immutable**. Its snapshot, configuration and
history records never change. Corrections are expressed by creating a
**new** generation, never by editing a sealed one. This is what makes
"what did G1 actually inherit?" answerable forever.

### 1.2 The model-digest invariant

```
∀ g ∈ generations:  g.model_digest == G0.model_digest
```

This is asserted by the engine at generation creation and re-verified by
the test suite. A violation aborts the lineage. It is the invariant that
makes the whole programme's causal claim possible.

---

## 2. Generation 0 — the foundation

### 2.1 Identity

* Model: the pinned base model and digest.
* No parent. `parent_generation_id = null`.
* `memory_snapshot_id = null` — G0 has no inherited memory.
* `capability_snapshot_id = null`.

### 2.2 Initial memory state

Empty. G0 begins with no inherited knowledge. Anything G0 knows, it
acquires during its own acquisition phase.

### 2.3 Initial capabilities

The capability set is **empty**. G0 has no inherited capabilities, so any
capability G0 demonstrates is genuinely acquired, not inherited. This
makes G0 the baseline for every transfer measurement in the lineage.

### 2.4 Acquisition phase

G0 works through the **acquisition split**:

1. G0 observes the acquisition material and produces candidate claims.
2. Claims are recorded as `Candidate` with `origin_agent_id = G0`.
3. The **verification stage** — a distinct component, never G0 itself —
   examines the evidence and moves claims to `Verified` or `Rejected`,
   subject to the independence rules in `KNOWLEDGE_LIFECYCLE.md` §4.
4. Contradictions among G0's own claims are detected and recorded.

**G0 cannot verify itself.** The verification component has a distinct
identity, and self-verification raises an error.

### 2.5 Baseline evaluation

G0 is evaluated on the **evaluation split**, producing:

* `baseline_performance` for every task type;
* the baseline against which every later generation's capability transfer
  is measured;
* the counterfactual baseline (no memory at all) required by
  `CAPABILITY_LIFECYCLE.md` §5.3.

The baseline is recorded **before** any successor exists, so it cannot be
tuned after seeing inheritance results.

### 2.6 G0's output

A sealed snapshot: verified claims, rejected-claim audit records,
evaluation history, and the baseline performance vector.

---

## 3. Generation 1 — first inheritance

### 3.1 Inheritance

G1 inherits an **approved G0 knowledge snapshot**. "Approved" means:

* every claim is `Verified` or explicitly `Rejected` with a recorded
  reason;
* no claim is `Candidate` or `Unverified` — an unverified claim must not
  cross a generation boundary, because the successor would inherit
  uncertainty it cannot resolve;
* every contradiction is resolved or explicitly carried forward as
  `Disputed` with a recorded reason.

### 3.2 New work

| Activity | Description |
|----------|-------------|
| Solve new tasks | G1 works the generation-1 acquisition split, producing new candidate claims |
| Identify outdated knowledge | G1 observes the successor environment and detects where inherited claims are stale |
| Produce candidate discoveries | G1 proposes new claims that are not derivable from the inherited snapshot |
| Undergo independent evaluation | G1 is evaluated on the evaluation split **and** the transfer task set |

### 3.3 Reconciliation

G1's observations are reconciled against the inherited snapshot via the
reconciliation history. The result is G1's own memory state, which
contains:

* inherited claims that survived reconciliation (`retained`);
* inherited claims revised by new observations (`revised`);
* inherited claims invalidated by withdrawal (`invalidated`);
* inherited claims rejected on independent grounds (`rejected`);
* G1's own new claims (`acquired`).

This is the mechanism GAL 2.2's arms D, E, F and G approximate. The
generation model makes it a first-class, audited operation.

### 3.4 G1's output

A sealed snapshot containing the reconciled claim set, G1's new claims,
G1's capability set, and the reconciliation history.

---

## 4. Generation 2 — persistence and composition

### 4.1 Inheritance

G2 inherits an **approved G1 snapshot** — which already contains both
inherited-and-reconciled claims and G1's acquisitions. G2 therefore
inherits a lineage of two transitions.

### 4.2 What G2 tests

| Question | Measurement |
|----------|-------------|
| Do prior capabilities persist? | G2's score on G0's task set vs G0's score, and on G1's task set vs G1's score |
| Are there accumulated errors? | Claims whose value changed across the lineage; stale-dependency flags; performance decay between G1 and G2 |
| Does the benefit survive two transitions? | `transfer_margin` at G2 vs at G1, on the same transfer task set |

### 4.3 Novel compositions

G2 is given a **composition task set**: tasks requiring the combination of
two or more capabilities that no single generation demonstrated
independently.

This is the first point at which the programme can look for behaviour that
is not a sum of its ancestors' parts. The correct prior is that **most
compositions will fail**; a composition that succeeds is a candidate
emergent capability under `CAPABILITY_LIFECYCLE.md` §5.5, and must meet
all five conditions before it is labelled as such.

### 4.4 G2's output

A sealed snapshot, plus the first `transfer_confidence` measurement: does
transfer hold at depth 2?

---

## 5. Generation 3 — longer-horizon accumulation

### 5.1 Purpose

G3 tests whether the lineage's accumulation is stable or eroding.

### 5.2 What G3 tests

| Question | Measurement |
|----------|-------------|
| Does performance saturate? | G3 vs G2 vs G1 vs G0 on a common task set |
| Do errors accumulate? | Count of invalidated claims per generation; whether invalidations rise, fall or plateau |
| Do capabilities survive three transitions? | `transfer_confidence` at depth 3 |
| Is the lineage self-correcting? | Whether G3 corrects errors that G1 introduced, and how quickly |

### 5.3 The self-correction question

G3 is the first generation that can be asked: *given that G1 or G2 made a
mistake, does the lineage notice and fix it?*

The measurement is not "G3 is more accurate". It is: **for each error
introduced at generation N, did generation N+1 or N+2 identify and correct
it?** Correction rate, time-to-correction, and whether an error survived
three transitions are the outputs.

An error that survives G3 is a specific, reportable finding — not a
failure of the experiment.

### 5.4 G3's output

A sealed snapshot and the lineage-level accumulation report.

---

## 6. Required per-generation record

Every generation must have, as specified in §1:

| Requirement | Implementation |
|-------------|----------------|
| **Immutable identity** | `generation_id` derived from the content hash; sealed generations cannot be modified |
| **Parent generation** | `parent_generation_id` + full `ancestor_chain` |
| **Model configuration** | Model id, **digest**, and full generation config, all pinned |
| **Memory snapshot** | The complete claim set inherited, with per-claim provenance |
| **Capability snapshot** | The complete capability set inherited, with validation status |
| **Acquisition history** | Every claim this generation produced, with evidence |
| **Evaluation history** | Every evaluation record, with the counterfactual where applicable |
| **Reconciliation history** | Every retain/revise/reject/invalidate decision, with its reason and provenance |

**The reconciliation history is the most important of these.** It is the
only record that explains *why* a successor's memory differs from its
parent's. Without it, a capability difference between G1 and G2 is
uninterpretable.

---

## 7. Snapshot approval criteria

A snapshot may be inherited only if it passes every check.

| Check | Rule |
|-------|------|
| No unresolved candidates | Zero claims in `Candidate` or `Unverified` |
| Every claim has provenance | Every claim has evidence refs, a verification method (if `Verified`), and a non-empty audit chain |
| Every contradiction is accounted for | Either resolved or explicitly carried as `Disputed` with a reason |
| Every rejected claim has a reason | No silent rejections |
| Hash chain intact | The audit chain verifies end to end |
| Capability dependencies resolved | No capability depends on a `Rejected` claim; `Superseded`/`Invalidated` dependencies are flagged for re-evaluation |
| Model digest matches the lineage | All generations share G0's digest |

**A snapshot failing any check cannot be inherited.** The failing check
and its reason are recorded; the lineage stops rather than propagating
uncertainty.

---

## 8. Experimental controls across generations

| Control | Mechanism |
|---------|-----------|
| Same base model | Digest pinned and asserted identical for every generation |
| Same generation settings | One config, inherited and recorded per generation |
| Same evaluation protocol | Identical task sets, scoring rules, and harness across generations |
| Same task difficulty | Task sets are versioned; a generation is evaluated on the *same* task set as its ancestor for comparability, and on the *new* task set for discovery |
| Independent acquisition splits | Each generation gets a distinct acquisition split; no generation sees another's raw observations |
| Baseline recorded first | G0's baseline is sealed before G1 exists |
| Counterfactual evals | Every transfer measurement includes a snapshot-withheld run |
| Immutable generations | Sealed generations cannot be edited |
| Independent verification | The verification component is never the claiming agent |

---

## 9. What this design cannot establish

1. **Not neural learning.** Same weights throughout, by design.
2. **Not model improvement.** A single model family.
3. **Not human-scale cognition.** Generations are prompt-and-memory
   configurations, not agents with persistent world models.
4. **Not emergent intelligence.** G2's composition task set can produce
   *candidates*, subject to all five conditions in
   `CAPABILITY_LIFECYCLE.md` §5.5 — including reproduction by a second
   agent. A candidate that fails reproduction is a candidate and nothing
   more.
5. **Not generalisation beyond the task distribution.** All tasks come
   from the same generator family.
6. **Not causal claims about scale.** Four generations is a lineage, not a
   trend.

---

## 10. Sequencing

| Stage | Scope | Requires approval |
|-------|-------|-------------------|
| 1 | G0 acquisition, verification, baseline evaluation | Yes |
| 2 | G1 inheritance and reconciliation | Yes |
| 3 | G2 inheritance, persistence measurement, composition tasks | Yes |
| 4 | G3 inheritance, saturation, self-correction | Yes |
| 5 | Three-agent collective conditions | Separate approval |

Each stage is separately preregistered, separately locked and separately
reported. A stage may be run only after the previous stage's results are
published — so that later stages cannot be designed in light of earlier
outcomes.

---

## 11. Implementation requirements

The engine must:

1. Assert the model-digest invariant at generation creation.
2. Refuse to seal a generation whose snapshot fails any §7 check.
3. Refuse to inherit a snapshot that fails any §7 check.
4. Never modify a sealed generation.
5. Compute and record the complete reconciliation history.
6. Record a counterfactual evaluation for every transfer claim.
7. Compute the five detection measures from
   `CAPABILITY_LIFECYCLE.md` §5 as first-class values.
8. Detect stale knowledge dependencies and flag them.
9. Preserve the audit hash chain across the whole lineage.
10. Refuse to label anything emergent without all five conditions met.

Phase 8's test suite must verify all ten, including the adverse cases:
digest mismatch, unverified claims crossing a boundary, an unresolved
contradiction, a tampered chain, and a capability whose knowledge
dependency was invalidated.
