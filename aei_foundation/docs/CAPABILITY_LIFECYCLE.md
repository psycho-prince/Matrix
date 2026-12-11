# Capability Lifecycle Specification

**Version:** 1.0
**Status:** Proposed specification, not yet implemented.
**Scope:** The lifecycle of an agent **capability** — a demonstrable
ability, not a piece of information.

**Companion:** `KNOWLEDGE_LIFECYCLE.md`.

---

## 0. Why knowledge and capability are separate

An agent may **possess** information without being able to **use** it.
Three distinct failures:

| Failure | Description |
|---------|-------------|
| **Possession without use** | The agent has the fact in memory but cannot apply it to a novel question |
| **Use without possession** | The agent can perform the task but cannot explain or reproduce the underlying fact |
| **Use without understanding** | The agent produces the right answer by a different route; the capability does not transfer when the surface form changes |

A knowledge claim that is `Verified` says only that *the claim is sound*.
It says nothing about whether any agent can act on it. A capability must
be **demonstrated on independent evaluation tasks by a named agent, at a
named generation, against a recorded baseline**.

**The research consequence.** GAL 2.2 measured answer accuracy — that is
closer to knowledge retrieval than to capability. GAL 2.3 adds a transfer
dimension (H5) because transfer is the observable that distinguishes
"holds the answer" from "can do the thing". This document formalises what
must be measured before any capability claim enters the literature.

---

## 1. Capability record

### 1.1 Required fields

| Field | Type | Description |
|-------|------|-------------|
| `capability_id` | opaque string | Unique, content-addressed. Must not encode the capability's description. |
| `description` | string | What the capability is, in operational terms |
| `procedure_ids` | list | Registered procedures the capability invokes |
| `required_claim_ids` | list | Knowledge claims the capability depends on |
| `required_claim_roles` | map | Which claim plays which role (e.g. `rule`, `example`, `counterexample`) |
| `origin_agent_id` | opaque string | Agent that first demonstrated it |
| `origin_generation` | int | Generation in which it was first demonstrated |
| `demonstration_records` | list | Evaluation records proving performance |
| `evaluation_task_ids` | list | The independent task set used |
| `baseline_performance` | metric | The no-memory / no-inheritance baseline |
| `successor_performance` | map by generation | Performance per inheriting generation |
| `transfer_evidence` | record | Evidence that the capability applied to unseen tasks |
| `reproducibility_evidence` | record | Evidence that a distinct agent reproduced it |
| `validation_status` | enum | Lifecycle state (see §2) |
| `audit_history` | list | Append-only provenance |
| `content_hash` | hex string | SHA-256 over the canonical immutable fields |
| `version` | int | Monotonic version |

### 1.2 Immutable fields

`capability_id`, `description`, `origin_agent_id`, `origin_generation`,
`created_utc`, `content_hash`, `version`.

### 1.3 Content hash

```
content_hash = SHA256(canonical_json({
    "description": ..., "procedure_ids": sorted(...),
    "required_claim_roles": sorted_items(...),
    "origin_agent_id": ..., "origin_generation": ..., "version": ...
}))
```

Mutable performance fields are excluded so that a capability's hash
survives performance updates and identifies the capability itself.

---

## 2. Lifecycle states

| State | Meaning | Evidentiary requirement |
|-------|---------|-------------------------|
| **Proposed** | Asserted to exist; not yet demonstrated. A description only. | None |
| **Demonstrated** | An agent performed the capability on the evaluation task set above baseline. | ≥1 evaluation record by the origin agent |
| **Reproduced** | A **distinct** agent reproduced the performance independently. | ≥1 evaluation record by an agent ≠ origin agent, same task set or an independent one |
| **Transferred** | The capability was demonstrated by a successor generation that **inherited** it through the knowledge-and-capability snapshot mechanism. | ≥1 evaluation record by a successor generation on the transfer task set |
| **Generalized** | The capability was demonstrated on **structurally novel** tasks — a different surface form requiring the same underlying operation. | ≥1 evaluation record on the generalisation task set |
| **Invalidated** | The capability is no longer demonstrable, or its demonstration is retracted. | ≥1 record documenting the failure |

### 2.1 State definitions

| State | Distinguishing requirement |
|-------|---------------------------|
| Proposed | A description and a task set exist. **No performance claim.** |
| Demonstrated | Performance above the recorded baseline on the evaluation task set, by the origin agent, in the origin generation |
| Reproduced | The same or comparable performance by a **different agent**, ideally in a different generation, without relying on the original agent's memory |
| Transferred | Performance by a successor generation whose only access was the **inherited snapshot** |
| Generalized | Performance on tasks the capability was not defined against, where the surface form differs but the operation does not |
| Invalidated | A later evaluation failed, or the demonstration was found invalid |

### 2.2 The critical gate

> **A capability cannot be registered as established solely because an
> agent describes what it can do.**

A `Proposed` capability with no `demonstration_records` may not be
reported as a capability. The description is a claim about capability, not
a capability.

Implementation enforcement: advancing `Proposed → Demonstrated` requires
at least one evaluation record whose `passed` is true and whose
`score` exceeds `baseline_performance`. A capability with an empty
demonstration list cannot leave `Proposed`.

---

## 3. Valid transitions

```
   ┌───────────┐
   │ Proposed  │
   └─────┬─────┘
         │  (demonstration records, above baseline)
         ▼
   ┌───────────────┐
   │ Demonstrated  │
   └───┬───────┬───┘
       │       │
       │       │ (successor generation, via inherited snapshot)
       │       ▼
       │   ┌────────────┐
       │   │ Transferred│
       │   └─────┬──────┘
       │         │ (structurally novel tasks)
       │         ▼
       │   ┌─────────────┐
       │   │ Generalized │
       │   └─────────────┘
       │
       │ (distinct agent reproduces)
       ▼
   ┌──────────────┐
   │  Reproduced  │
   └──────────────┘

   Demonstrated | Reproduced | Transferred | Generalized
                     │
                     │ (later evaluation fails / retracted)
                     ▼
              ┌─────────────┐
              │ Invalidated │
              └─────────────┘
```

### 3.1 Transition table

| From | To | Required condition |
|------|----|--------------------|
| Proposed | Demonstrated | ≥1 passing demonstration record above baseline, by the origin agent |
| Proposed | Invalidated | ≥1 evaluation record showing the capability failed, **or** a load-bearing required claim was invalidated before any demonstration. Required so that every registered capability can eventually be closed; a capability can never be stranded in `Proposed` forever. |
| Demonstrated | Reproduced | ≥1 passing record by an agent ≠ origin agent |
| Demonstrated | Transferred | ≥1 passing record by a successor generation using only the inherited snapshot |
| Demonstrated | Invalidated | A later evaluation failed, or the demonstration was retracted |
| Reproduced | Transferred | A successor generation transferred it |
| Reproduced | Generalized | A generalisation task set was passed |
| Reproduced | Invalidated | A later evaluation failed, or the reproduction was retracted |
| Transferred | Generalized | A generalisation task set was passed |
| Transferred | Invalidated | A later evaluation failed |
| Generalized | Invalidated | A later evaluation failed, or generalisation was retracted |
| Invalidated | — | **Terminal.** A failed capability is not silently re-promoted. A new capability record with a new ID is created. |

### 3.2 Forbidden transitions

| Forbidden | Why |
|-----------|-----|
| Proposed → Reproduced | A reproduction presupposes an original demonstration |
| Proposed → Transferred | Transfer presupposes a demonstration |
| Proposed → Generalized | Generalisation presupposes a demonstration |
| Proposed → Reproduced | A reproduction presupposes an original demonstration |
| Proposed → Transferred | Transfer presupposes a demonstration |
| Demonstrated → Generalized | Generalisation must follow at least one transfer or reproduction; otherwise the "generalisation" is just the original demonstration |
| Any → Proposed | No regression to the initial state |
| Invalidated → any other | Terminal; a failed capability is not re-promoted |
| Any → Demonstrated from Proposed without records | The §2.2 gate |

---

## 4. Evaluation records

A capability is evidenced by **evaluation records**, not by assertions.

| Field | Description |
|-------|-------------|
| `record_id` | Opaque, content-addressed |
| `capability_id` | The capability being evidenced |
| `agent_id` | The agent that produced the performance |
| `generation` | The generation the agent operated in |
| `task_set_id` | Which task set was used |
| `task_ids` | The individual tasks |
| `task_kind` | `evaluation`, `transfer`, `generalisation`, `reproduction` |
| `passed` | bool |
| `score` | float in [0,1] |
| `baseline_score` | The comparison baseline for the same task set |
| `memory_snapshot_id` | The snapshot the agent held, if any |
| `isolated` | bool — was the agent prevented from seeing the task's answer elsewhere? |
| `timestamp_utc` | When the evaluation ran |
| `provenance` | How the evaluation was performed (harness, prompt, model digest) |
| `content_hash` | SHA-256 of the canonical record |

### 4.1 Independence requirements

* A `reproduction` record must have `agent_id ≠ capability.origin_agent_id`.
* A `transfer` record must have `generation > capability.origin_generation`
  and must reference the snapshot the successor inherited.
* A `generalisation` record must use a task set whose `task_kind` is
  `generalisation` and whose tasks were not used in the earlier states.
* Any record where `isolated = false` cannot support a transition — it may
  be retained for information but cannot advance a capability.

---

## 5. Detecting the five phenomena

This is the section the research programme actually needs: five
distinguishable signals, not one.

### 5.1 Knowledge retention

**Definition:** the successor correctly reproduces knowledge the
predecessor held.

**Detection:** the successor's evaluation includes the predecessor's
**acquisition** task set (not the transfer set). Compare the successor's
per-task score against the predecessor's score on the same tasks.

| Measure | Meaning |
|---------|---------|
| `retention_rate` | Fraction of the predecessor's correct answers that the successor also answers correctly |
| `retention_loss` | `predecessor_score − successor_score` on the acquisition set |
| `forgetting_events` | Per-task count where the predecessor was correct and the successor is not |

**Discriminating:** retention is measured on tasks the predecessor
*already solved*. It says nothing about novel capability.

### 5.2 Skill acquisition

**Definition:** the successor performs a procedure it did not inherit.

**Detection:** a task set neither the predecessor nor any ancestor
performed, requiring a procedure that was not in any inherited snapshot.

| Measure | Meaning |
|---------|---------|
| `acquisition_delta` | Successor's score minus the best ancestor's score on the same tasks |
| `novel_procedure_used` | Whether a procedure absent from all ancestor snapshots was invoked |

**Discriminating:** skill acquisition requires **novel procedure
execution**, not merely a better answer. A successor that memorised the
answers shows `acquisition_delta > 0` but `novel_procedure_used = false` —
that is memorisation, and the record must say so.

### 5.3 Capability transfer

**Definition:** a capability demonstrated by a predecessor is demonstrated
by a successor that inherited it **through the snapshot mechanism**.

**Detection:** the successor's evaluation includes the capability's
`transfer` task set, and the successor's only access was the inherited
snapshot.

| Measure | Meaning |
|---------|---------|
| `transfer_success` | Successor's score on the transfer set vs baseline |
| `transfer_margin` | `successor_score − baseline_score` |
| `transfer_attribution` | Whether the snapshot's contents are sufficient to account for the performance |
| `transfer_confidence` | Whether the transfer held across multiple successor generations |

**The attribution check is essential.** A capability "transferred" if the
successor scores well on the transfer set while holding the snapshot. But
if the successor could have produced the same answers **without** the
snapshot, no transfer occurred. The implementation must record a
**counterfactual**: the same task set evaluated with the snapshot withheld.

| | With snapshot | Without snapshot (counterfactual) |
|---|---|---|
| Successor score | `s` | `c` |
| Attribution | `s − c` | — |

**Transfer is claimed only when `s − c` is positive and the snapshot is
demonstrably necessary.** Without the counterfactual, "transfer" is
unfalsifiable.

### 5.4 Capability improvement

**Definition:** the successor demonstrates the same capability **better**
than the predecessor — higher score, or the same score on a strictly
harder task set.

**Detection:** compare the successor and predecessor on the *same* task
set, same evaluation protocol.

| Measure | Meaning |
|---------|---------|
| `improvement_delta` | `successor_score − predecessor_score` |
| `improvement_significance` | Paired test over per-task outcomes |
| `difficulty_matched` | Whether both were evaluated on identical task sets with identical protocols |

**Discriminating:** improvement is *within* a capability. Transfer is
*across* generations. They are different claims and need different
evidence.

### 5.5 Candidate emergent capability

**Definition:** a capability that **no ancestor demonstrated**, produced
by the successor, and not explainable by the inherited snapshot alone.

**Detection — all five must hold:**

| # | Condition | Test |
|---|-----------|------|
| 1 | **Novelty** | No ancestor in the lineage scored above baseline on this task set |
| 2 | **Beyond the snapshot** | The successor's score with the snapshot exceeds the score without it by a margin above the pre-registered threshold |
| 3 | **Not memorisation** | The task set was not present in any acquisition split of any generation |
| 4 | **Reproducibility** | A second agent or generation reproduces the performance |
| 5 | **Structural novelty** | The tasks differ in surface form from the ancestors' task sets, so surface transfer cannot explain it |

**A candidate emergent capability is a *candidate*.** Condition 4 is what
distinguishes it from an accident. Until a second agent reproduces it, the
correct label is **"candidate emergent capability, unreproduced"**, and the
record must carry that label.

**Explicitly forbidden:** labelling anything emergent on the basis of a
single agent's single performance. This is the most tempting error in the
entire programme and the one the state machine is designed to prevent:
`Proposed → Demonstrated` requires records, and `Generalized` requires
structural novelty plus reproduction.

---

## 6. Relation to the knowledge lifecycle

| Knowledge claim | Capability |
|-----------------|-----------|
| `Verified` | May be a `required_claim` of a capability |
| `Superseded` / `Invalidated` | The capability that depends on it must be **re-evaluated**; if the claim was load-bearing, the capability is invalidated pending re-demonstration |
| `Rejected` | Never a `required_claim` of a valid capability |
| `Archived` | The capability may remain valid if the claim was merely historical, but the dependency record is retained |

**A capability whose load-bearing knowledge is invalidated cannot remain
`Generalized` without re-demonstration.** This is how accumulated error
propagation becomes visible: when generation N invalidates a claim that
generation N−2's capability depended on, the capability is automatically
flagged for re-evaluation.

---

## 7. Detection of accumulated errors

Across multiple generations, the research programme needs to detect
compounding failure. Three mechanisms:

| Mechanism | Detection |
|-----------|-----------|
| **Stale dependency** | A capability's `required_claim` reached `Superseded`/`Invalidated` after the capability was last demonstrated → flag `dependency_stale` |
| **Performance decay** | Successor's score on the predecessor's task set is below the predecessor's by more than the pre-registered tolerance → flag `decay` |
| **Retirement gap** | A capability demonstrated at generation N is not re-demonstrated at generation N+1 or N+2 → flag `retirement_at_risk` |

These flags are **warnings about state hygiene**, not lifecycle
transitions. A capability does not become `Invalidated` automatically on a
flag; invalidation requires an evaluation record.

---

## 8. Implementation requirements

The engine must:

1. Refuse `Proposed → Demonstrated` without at least one passing
   evaluation record above baseline.
2. Refuse `Demonstrated → Reproduced` without a record from a distinct
   agent.
3. Refuse `Demonstrated → Transferred` without a successor-generation
   record referencing an inherited snapshot.
4. Refuse `… → Generalized` without a structural-novelty task set and a
   reproduction record.
5. Refuse `Invalidated → *` (terminal).
6. Require a counterfactual (snapshot-withheld) evaluation before a
   transfer claim is accepted.
7. Record the five detection measures (§5) as first-class computed
   values, not as free-text annotations.
8. Preserve the audit hash chain.
9. Detect stale knowledge dependencies and flag them.
10. Never allow a capability to be reported as established while its
    state is `Proposed`.

Phase 8's test suite must verify all ten, including the adverse cases:
missing evidence, self-reproduction, unsuccessful demonstration,
snapshot-withheld failure, and a capability whose knowledge dependency was
invalidated.
