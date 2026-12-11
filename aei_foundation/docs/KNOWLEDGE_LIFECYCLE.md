# Knowledge Lifecycle Specification

**Version:** 1.0
**Status:** Proposed specification, not yet implemented.
**Scope:** The lifecycle of an individual **knowledge claim** within the AEI
foundation. This document defines the data model, the state machine, the
valid transitions, and the rules that make verification meaningful.

**Companion:** `CAPABILITY_LIFECYCLE.md` — knowledge is not capability. A
claim being *verified* does not mean an agent can *use* it.

---

## 0. Design principles

These are the rules the implementation must enforce, not aspirations.

1. **A model's confidence is not independent verification.** Confidence
   estimates are recorded as metadata. They never confer a state change.
2. **A claim cannot verify itself.** The verifying party must be
   distinguishable from the claiming party, and a self-verification
   attempt must fail with a typed error.
3. **Corroboration is not verification.** Multiple copies of the same
   original model output do not increase verification status. Only
   *independent* evidence sources can contribute. A claim whose evidence
   set contains two items sharing an `origin_artifact` is flagged
   `duplicate_evidence` and cannot advance to `Verified`.
4. **Every state change requires a reason and a provenance record.** No
   transition is possible without both.
5. **Claims are immutable in content.** A claim's content, once created,
   never changes. Revision produces a **new claim** that supersedes the
   old one. This makes every claim's content hash stable and auditable.
6. **Invalid transitions are errors, not warnings.** The engine raises a
   typed exception and records nothing.
7. **Audit history is append-only.** The audit log is a hash chain: each
   entry commits to its predecessor, so any tampering is detectable.
8. **Confidence, salience and usefulness are distinct from validity.** A
   claim can be valid but low-confidence, useful but unverifiable,
   superseded but historically important.

---

## 1. Knowledge claim record

### 1.1 Required fields

| Field | Type | Description |
|-------|------|-------------|
| `claim_id` | opaque string | Unique, content-addressed. **Must not encode the claim's content** — no answer words in the ID. |
| `content` | string | The claim's propositional content, normalised |
| `subject` | string | The entity the claim is about |
| `attribute` | string | The property asserted of the subject |
| `value` | string | The asserted property value |
| `claim_type` | enum | `factual`, `relational`, `procedural`, `negative` (asserts absence) |
| `origin_generation` | int | Generation in which the claim was first asserted |
| `origin_agent_id` | opaque string | Agent that asserted the claim |
| `created_utc` | ISO-8601 | Creation timestamp |
| `evidence_refs` | list of opaque strings | Evidence IDs supporting or refuting the claim |
| `verification_method` | enum or null | How verification was performed: `independent_source`, `adversarial_review`, `cross_generation_check`, `replication`, `none` |
| `verification_status` | enum | Mirrors the claim's lifecycle state (see §2) |
| `confidence` | float or null | 0.0–1.0 estimate. **Metadata only.** Never confers a state. |
| `validity` | enum | `current`, `stale`, `withdrawn`, `never_valid` |
| `version` | int | Monotonic version within the claim's identity lineage |
| `parent_claim_ids` | list | Claims this one was derived from |
| `superseded_by` | opaque string or null | The claim that replaced this one |
| `supersedes` | list | Claims this one replaced |
| `contradiction_refs` | list | Claims asserted to conflict with this one |
| `audit_history` | list of audit entries | Append-only provenance of every change |
| `content_hash` | hex string | SHA-256 over the canonical serialisation of the immutable fields |
| `state` | enum | Lifecycle state (see §2) |

### 1.2 Immutable fields

`claim_id`, `content`, `subject`, `attribute`, `value`, `claim_type`,
`origin_generation`, `origin_agent_id`, `created_utc`, `content_hash`,
`version`.

Attempting to modify any of these on a stored claim raises
`ImmutableFieldError`. Revision is expressed by creating a new claim.

### 1.3 Content hash

```
content_hash = SHA256(canonical_json({
    "claim_type": ..., "subject": ..., "attribute": ...,
    "value": ..., "origin_generation": ..., "origin_agent_id": ...,
    "evidence_refs": sorted(...)
}))
```

Canonical JSON means: keys sorted, no insignificant whitespace, UTF-8,
`ensure_ascii=False`. The hash covers the *semantic* content and the
evidence set, but not the mutable lifecycle fields. **`version` is
excluded**: it is bumped by semantic transitions, so including it would
make the hash change on exactly the transitions the hash is meant to
survive. A claim's hash therefore survives every state transition and
changes only when the claim's meaning or its evidence set changes.

**Why the hash excludes mutable fields:** it lets a reviewer verify that
two records describe the same claim even after it has been superseded.

### 1.4 Opaque identifiers

`claim_id` is derived from the content hash, e.g. `K-` + first 16 hex
characters. **Identifiers must never embed answer words.** GAL 2.2's v3
generator used IDs like `acq_Zorvium_dense_2`, which leaked answers into
the identifier itself and was caught by that protocol's own leakage
auditor. This specification forbids that pattern and the implementation
must test for it.

---

## 2. Lifecycle states

| State | Meaning | A model may rely on it? |
|-------|---------|-------------------------|
| **Candidate** | Asserted, not yet routed to verification. No evidence examined. | No |
| **Unverified** | Evidence has been examined; the evidence does not support verification. May still be useful as a weak signal. | No |
| **Verified** | Verified by an independent method with sufficient evidence. | Yes |
| **Disputed** | Verified claims in conflict, or a verification claim has been challenged. Retains its prior evidence. | No — treat as contested |
| **Superseded** | Replaced by a later, more current claim. Historically preserved. | No |
| **Invalidated** | The asserted value has been withdrawn or disproven. | No — must not be asserted |
| **Rejected** | Failed verification. Retained for audit, never used. | No |
| **Archived** | No longer active but retained for provenance; e.g. an old generation's claim after consolidation. | No |

### 2.1 State definitions in terms of evidence

| State | Evidence requirement | Verification method required? |
|-------|---------------------|-------------------------------|
| Candidate | none | no |
| Unverified | ≥1 evidence item examined, none sufficient | no |
| Verified | ≥2 **independent** evidence items, or 1 item with a method sufficient alone | yes |
| Disputed | as for prior state, plus ≥1 contradicting claim or challenge | no (inherits prior method) |
| Superseded | ≥1 superseding claim exists | no |
| Invalidated | ≥1 withdrawal or disproof record | no |
| Rejected | verification attempted and failed | yes (attempt recorded) |
| Archived | administrative | no |

**"Independent"** means the evidence items do not share an
`origin_artifact`. Two items copied from one original output are one piece
of evidence, not two.

---

## 3. Valid transitions

```
                     ┌───────────┐
                     │ Candidate │
                     └─────┬─────┘
                           │
              ┌────────────┴────────────┐
              ▼                         ▼
      ┌───────────────┐         ┌───────────────┐
      │   Unverified  │         │    Rejected   │
      └───────┬───────┘         └───────────────┘
              │                         │
              │                         │
              ▼                         │
      ┌───────────────┐                 │
      │    Verified   │◄──────┐         │
      └───┬───────┬───┘       │         │
          │       │           │         │
          │       │      ┌────┴──────┐  │
          │       │      │ Disputed │  │
          │       │      └────┬──────┘  │
          │       │           │         │
          │       │      ┌────┴──────┐  │
          │       │      │  Rejected │◄─┘
          │       │      └───────────┘
          │       │
          ▼       ▼
   ┌────────────┐ ┌──────────────┐ ┌─────────────┐
   │ Superseded │ │  Invalidated │ │  Archived   │
   └────────────┘ └──────────────┘ └─────────────┘
```

### 3.1 Transition table

| From | To | Required condition |
|------|----|--------------------|
| Candidate | Unverified | ≥1 evidence item examined |
| Candidate | Rejected | Verification attempted and failed; reason recorded |
| Candidate | Invalidated | A withdrawal or disproof record exists for the asserted value. A withdrawal must be able to retire **any** live claim, not only a verified one; otherwise an unverified claim asserting a withdrawn value could never be stopped. |
| Unverified | Invalidated | A withdrawal or disproof record exists for the asserted value |
| Unverified | Verified | ≥2 independent evidence items AND a verification method recorded |
| Unverified | Rejected | Verification attempted and failed |
| Unverified | Archived | Administrative; no active use |
| Verified | Disputed | A contradicting claim exists OR a verification challenge is recorded |
| Verified | Superseded | A superseding claim exists and is itself Verified or Unverified |
| Verified | Invalidated | A withdrawal or disproof record exists for the asserted value |
| Verified | Archived | Administrative |
| Disputed | Verified | A re-verification succeeded; the dispute record is retained |
| Disputed | Rejected | Verification failed on re-examination |
| Disputed | Superseded | A superseding claim exists |
| Disputed | Invalidated | A withdrawal or disproof record exists |
| Disputed | Archived | Administrative |
| Superseded | Archived | Administrative, after the superseding generation is sealed |
| Invalidated | Archived | Administrative, after retention period |
| Rejected | Archived | Administrative |
| Archived | — | **Terminal.** No transition out of Archived. |

### 3.2 Explicitly forbidden transitions

| Forbidden | Why |
|-----------|-----|
| Candidate → Verified | No evidence may have been examined |
| Unverified → Disputed | A dispute requires a prior verified state to dispute |
| Superseded → Verified | A superseded claim's successor is a different claim; reviving the old one would break the lineage |
| Invalidated → Verified | A withdrawn value must not be resurrected; a new claim must be created |
| Candidate → Verified | No evidence may have been examined (a withdrawal may still invalidate it) |
| Rejected → Verified | A rejected claim must not be revived; a new claim must be created with fresh evidence |
| Archived → anything | Terminal |
| Any → Candidate | No regression to the initial state |
| Verified → Verified | No self-transition; a "re-verification" that produces a different value creates a superseding claim |

### 3.3 Terminal-state and monotonicity rules

* `Rejected`, `Invalidated` and `Archived` are **absorbing for
  verification purposes**: a claim in one of these states can never return
  to `Verified`. New knowledge about the same subject creates a new claim.
* `Superseded` is **absorbing** in the same sense.
* Only `Verified ↔ Disputed` is bidirectional.
* A claim's `version` increments on every transition that changes its
  semantic status (`Verified`, `Superseded`, `Invalidated`), and does not
  increment on administrative transitions.

---

## 4. Verification rules

### 4.1 Independence

```
def is_independent(evidence_ids, evidence_registry) -> bool:
    artifacts = {evidence_registry[e].origin_artifact for e in evidence_ids}
    return len(artifacts) == len(evidence_ids)
```

If two evidence items share an `origin_artifact`, they are copies. The
claim cannot advance to `Verified` on them. The attempt raises
`DuplicateEvidenceError` and records the attempt in the audit log.

### 4.2 Self-verification

```
def may_verify(claim, verifier_agent_id) -> bool:
    return verifier_agent_id != claim.origin_agent_id
```

A self-verification attempt raises `SelfVerificationError`.

**Why this matters for the research programme:** an agent that can verify
its own output has no verification mechanism at all. GAL 2.2's audit
found the v3 generator never set `verified=True`, which silently disabled
the entire D/E contrast; a self-verification loophole would produce the
same failure invisibly.

### 4.3 Verification methods

| Method | What it requires | Independent by construction? |
|--------|------------------|------------------------------|
| `independent_source` | An evidence item from a different acquisition context than the claim's origin | yes, if the source is distinct |
| `adversarial_review` | A distinct agent attempted to refute the claim and failed | yes — the refuter must differ from the claimer |
| `cross_generation_check` | The claim was re-derived independently in a later generation | yes — different generation, different memory |
| `replication` | The claim was re-derived from the same evidence by a distinct agent | **not automatically** — must check `origin_artifact` independence |
| `none` | No verification performed | no |

### 4.4 Confidence

`confidence` is a float in [0.0, 1.0] or null. It is:

* **recorded** on every claim;
* **never** a precondition for a state change;
* **never** used to break a tie in verification;
* **never** aggregated across copies of the same origin artifact to
  manufacture confidence.

---

## 5. Contradiction detection

Two claims contradict when they assert different values for the same
`(subject, attribute)` pair, and neither is currently `Superseded`,
`Invalidated`, `Rejected` or `Archived`.

On detection:

1. Both claims receive a `contradiction_refs` entry naming the other.
2. If either is `Verified`, it transitions to `Disputed`.
3. A `ContradictionDetected` audit entry is written for each affected
   claim.
4. **Neither claim is automatically preferred.** Conflict resolution
   requires evidence and an explicit reason.

**Negative claims** (`claim_type = "negative"`, asserting absence) do not
contradict positive claims; they are handled by the withdrawal mechanism.

---

## 6. Withdrawal and invalidation

A withdrawal record asserts that a previously asserted value no longer
holds.

1. The withdrawal is registered as an evidence item with
   `evidence_kind = "withdrawal"`.
2. The target claim transitions to `Invalidated` with the withdrawal's
   evidence ID and reason. The permitted source states are `Candidate`,
   `Unverified`, `Verified` and `Disputed`: a withdrawal must be able to
   retire **any** live claim. A claim that was never verified may still
   assert a withdrawn value, and must be stoppable.
3. A `negative` claim asserting the absence of the value may be created
   separately, which is how a successor records "this property is now
   unknown" rather than inheriting a stale value.
4. The invalidated claim is retained in full. **Invalidation never
   deletes knowledge**; it records that the knowledge is no longer
   current.

This is the mechanism GAL 2.2's `(WDR)` marker was trying to exercise, and
the reason its wording mattered: a withdrawal must be represented in a
form the successor can act on unambiguously.

---

## 7. Audit history

Every claim carries an append-only list of audit entries. Each entry:

| Field | Description |
|-------|-------------|
| `entry_id` | Opaque, sequential within the claim |
| `timestamp_utc` | When the change occurred |
| `actor_agent_id` | Who caused it |
| `action` | `created`, `transitioned`, `evidence_attached`, `contradiction_detected`, `verification_attempted`, `verification_failed` |
| `from_state` / `to_state` | For transitions |
| `reason` | **Mandatory**, non-empty, human-readable |
| `evidence_refs` | Evidence IDs considered |
| `details` | Method-specific payload |
| `prev_entry_hash` | Hash of the previous entry |
| `entry_hash` | SHA-256 over the entry plus `prev_entry_hash` |

The chain makes the history tamper-evident: altering any entry changes
its hash and breaks every subsequent link.

---

## 8. Evidence provenance registry

A separate, append-only registry of evidence items.

| Field | Description |
|-------|-------------|
| `evidence_id` | Opaque, content-addressed |
| `kind` | `observation`, `source_citation`, `refutation_attempt`, `withdrawal`, `derivation` |
| `origin_artifact` | **The identity of the underlying artefact.** Two evidence items with the same `origin_artifact` are copies of one source. This is the field the independence rule reads. |
| `origin_agent_id` | Who produced it |
| `origin_generation` | When it was produced |
| `content` | The evidence content |
| `content_hash` | SHA-256 of the canonical content |
| `created_utc` | Timestamp |

**The `origin_artifact` field is the single most important design
decision in this registry.** It makes "multiple copies agree" detectable
and therefore worthless as verification — which is exactly the property
that distinguishes independent corroboration from echo.

---

## 9. Example transitions

```
1. Agent A (gen 0) observes "Obrexa is molten".
   → Claim K-a1f3 created, state Candidate, evidence E-001 (origin_artifact OA-77).

2. Verification stage examines E-001 and one independent source E-002
   (origin_artifact OA-91), method independent_source.
   → Candidate → Unverified → Verified. Audit entries written.

3. Agent B (gen 1) observes "Obrexa is dormant" (evidence E-003,
   origin_artifact OA-88).
   → No automatic contradiction yet; the claims are on different subjects?
     No — same (Obrexa, property). Contradiction detected.
   → K-a1f3: Verified → Disputed.

4. Reconciliation decides E-003 supersedes E-001 for this subject.
   → New claim K-b7d2 created (value "dormant", supersedes K-a1f3),
     state Candidate, evidence E-001 + E-003.
   → K-a1f3: Disputed → Superseded.

5. Gen 2 inherits both. It reads K-b7d2 as current and K-a1f3 as history.
   → The stale value is never presented as current.
```

Step 5 is the entire point of the lifecycle: **the successor inherits
knowledge with its currency already resolved.**

---

## 10. Requirements for the implementation

The engine must:

1. Reject any transition not in §3.1 with a typed error, and record
   nothing.
2. Reject self-verification.
3. Reject verification on duplicate `origin_artifact` evidence.
4. Require a non-empty reason on every transition.
5. Preserve the audit hash chain and detect tampering.
6. Refuse to modify immutable fields.
7. Detect contradictions automatically and apply the state consequences.
8. Never delete a claim; only archive it.
9. Guarantee that `content_hash` is stable across state transitions.
10. Guarantee that claim IDs never contain claim content.

These are the properties Phase 8's test suite must verify, including
adverse cases.
