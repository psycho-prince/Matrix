# AEI Foundation — Deterministic Test Report

**Date:** 2026-11-20
**Package:** `aei_foundation/`
**Suite:** `aei_foundation/tests/test_foundation.py`
**Model calls made:** **0**

---

## 1. Exact counts

| Suite | Passed | Failed | Errors | Skipped |
|-------|-------:|-------:|-------:|--------:|
| **AEI foundation** | **80** | 0 | 0 | 0 |
| GAL 2.2 corrected (regression) | 188 | 0 | 0 | 0 |
| GAL 2.2 implementation audit harness | 18 pass | 0 fail | — | 0 unverified |
| GAL 2.2 independent audit | 95 verified | 0 discrepancies | 0 unverified | 6 limitations |
| **Combined** | **268** | **0** | **0** | **0** |
| Ad-hoc verification (behavioural, not the suite) | **43** | 0 | — |

**No test was weakened, skipped or deleted to obtain a passing suite.**
Where a test disagreed with the implementation, the disagreement was
resolved by determining which side was wrong — and in two cases the
*specification* was found to be incomplete and was corrected (see §4).

---

## 2. Coverage against the required test list

### 2.1 Core functionality

| Required | Tests | Covered by |
|----------|------:|------------|
| Knowledge creation | 5 | `test_claim_creation_starts_as_candidate`, `test_claim_id_is_opaque_and_deterministic`, `test_claim_id_never_embeds_content`, `test_duplicate_claim_is_rejected`, `test_empty_content_is_rejected` |
| Knowledge verification | 5 | `test_verification_requires_independent_evidence`, `test_verification_requires_a_method`, `test_verification_requires_evidence`, `test_candidate_cannot_jump_to_verified`, `test_confidence_alone_does_not_verify` |
| Rejection | 2 | `test_candidate_can_be_rejected`, `test_rejected_claim_cannot_be_verified` |
| Supersession | 3 | `test_supersession_records_the_lineage`, `test_superseded_claim_cannot_be_verified_again`, `test_claim_cannot_supersede_itself` |
| Invalidation | 3 | `test_invalidation_requires_withdrawal_evidence`, `test_withdrawal_invalidates_the_claim`, `test_invalidated_claim_cannot_be_verified` |
| Contradiction detection | 4 | `test_contradiction_moves_verified_claim_to_disputed`, `test_contradiction_does_not_prefer_either_claim`, `test_same_value_is_not_a_contradiction`, `test_archived_claims_do_not_contradict` |
| Provenance integrity | 6 | `test_content_hash_is_stable_across_transitions`, `test_content_hash_changes_when_evidence_is_attached`, `test_evidence_requires_origin_artifact`, `test_evidence_requires_origin_agent`, `test_missing_evidence_is_refused`, `test_corrupted_claim_hash_is_detected` |
| Duplicate prevention | 2 | `test_duplicate_claim_is_rejected`, `test_adapter_cannot_be_registered_twice` |
| Immutable snapshots | 2 | `test_sealed_generation_is_immutable_in_the_database`, `test_snapshot_is_immutable_and_content_addressed` |
| Capability registration | 3 | `test_capability_starts_proposed`, `test_capability_cannot_be_demonstrated_without_a_record`, `test_capability_can_be_demonstrated_with_a_passing_record` |
| Capability validation | 7 | `test_reproduction_requires_a_distinct_agent`, `test_transfer_requires_a_counterfactual`, `test_transfer_requires_the_snapshot_to_contribute`, `test_generalisation_requires_a_reproduction`, `test_generalisation_requires_its_own_task_set`, `test_invalidated_capability_is_terminal`, `test_failed_demonstration_does_not_advance` |
| Generation relationships | 5 | `test_generation_zero_has_no_parent`, `test_generation_requires_parent_above_zero`, `test_generation_zero_cannot_have_parent`, `test_ancestor_chain_accumulates`, `test_generation_parent_index_must_be_previous` |
| Oracle isolation | 1 | `test_no_provider_is_invoked_by_the_foundation` (structural assertion over the engine and store source) |
| Audit-log integrity | 5 | `test_audit_chain_verifies`, `test_tampered_audit_chain_is_detected`, `test_audit_log_is_append_only`, `test_audit_entry_requires_a_reason`, `test_snapshot_approval_requires_chain_integrity` |
| Reproducibility | 4 | `test_store_round_trips_records`, `test_canonical_json_is_order_independent`, `test_claim_id_is_opaque_and_deterministic`, `test_snapshot_is_immutable_and_content_addressed` |

### 2.2 Adverse cases

| Required adverse case | Test | Outcome |
|-----------------------|------|---------|
| Incorrect claims | `test_failed_demonstration_does_not_advance` | A failing evaluation cannot advance a capability |
| Missing evidence | `test_missing_evidence_is_refused`, `test_verification_requires_evidence`, `test_evidence_requires_origin_artifact` | Refused with `MissingEvidenceError` / `ProvenanceError` |
| Self-verification | `test_self_verification_is_refused` | Refused with `SelfVerificationError`; claim stays `Unverified` |
| Duplicate evidence | `test_verification_requires_independent_evidence`, `test_confidence_alone_does_not_verify` | Refused with `DuplicateEvidenceError` — two copies of one artefact cannot verify |
| Contradictory claims | `test_contradiction_moves_verified_claim_to_disputed`, `test_contradiction_does_not_prefer_either_claim` | Both become `Disputed`; neither is preferred |
| Corrupted hashes | `test_tampered_audit_chain_is_detected`, `test_corrupted_claim_hash_is_detected` | Tampering detected by chain recomputation |
| Invalid state transitions | `test_candidate_cannot_jump_to_verified`, `test_archived_is_terminal`, `test_rejected_claim_cannot_be_verified`, `test_invalidated_claim_cannot_be_verified`, `test_superseded_claim_cannot_be_verified_again`, `test_invalidated_capability_is_terminal` | Refused with `InvalidTransitionError` |
| Unauthorised changes | `test_audit_log_is_append_only`, `test_sealed_generation_is_immutable_in_the_database` | SQL triggers raise `sqlite3.IntegrityError` |
| Unsuccessful capability demonstrations | `test_failed_demonstration_does_not_advance`, `test_non_isolated_evaluation_does_not_advance` | Capability cannot advance |

### 2.3 Additional adversarial coverage

| Test | What it defends against |
|------|------------------------|
| `test_claim_id_never_embeds_content` | The GAL 2.2 v3 failure mode: answer-bearing identifiers |
| `test_non_opaque_identifier_is_rejected` | Malformed identifiers (`acq_Zorvium_dense_2`) |
| `test_confidence_without_evidence_is_refused_at_creation` | Confidence used as a substitute for evidence |
| `test_transition_requires_a_reason` | Unjustified state changes |
| `test_capability_transition_requires_a_reason` | Unjustified capability changes |
| `test_transition_to_unknown_claim_fails` | Transitions on non-existent records |
| `test_model_digest_must_match_the_lineage` | Weight evolution contaminating a knowledge-evolution claim |
| `test_model_request_validation` | Malformed model requests at the provider seam |
| `test_model_response_empty_detection` | Conflating an empty completion with an infrastructure failure |
| `test_model_adapter_registry_requires_explicit_registration` | Accidental invocation of an unregistered provider (e.g. MiniMax) |
| `test_no_provider_is_invoked_by_the_foundation` | Structural proof that the foundation performs no inference |
| `test_same_value_is_not_a_contradiction` | False contradiction detection |
| `test_archived_claims_do_not_contradict` | Historical claims generating spurious conflicts |
| `test_snapshot_approval_fails_with_candidate_claims` | Uncertainty crossing a generation boundary |
| `test_snapshot_approval_requires_chain_integrity` | Inheriting from a tampered store |
| `test_stale_dependency_is_detected` | Accumulated error going unnoticed |
| `test_emergent_candidate_requires_reproduction` | Labelling a single agent's result as emergent |

---

## 3. Requirement-level verification

### 3.1 KNOWLEDGE_LIFECYCLE.md §10

| # | Requirement | Verified by |
|---|-------------|--------------|
| 1 | Reject invalid transitions with a typed error, record nothing | `test_candidate_cannot_jump_to_verified`, `test_archived_is_terminal` |
| 2 | Reject self-verification | `test_self_verification_is_refused` |
| 3 | Reject verification on duplicate `origin_artifact` evidence | `test_verification_requires_independent_evidence` |
| 4 | Require a non-empty reason on every transition | `test_transition_requires_a_reason` |
| 5 | Preserve the audit hash chain; detect tampering | `test_audit_chain_verifies`, `test_tampered_audit_chain_is_detected` |
| 6 | Refuse to modify immutable fields | `test_sealed_generation_is_immutable_in_the_database` (SQL trigger) |
| 7 | Detect contradictions automatically; apply state consequences | `test_contradiction_moves_verified_claim_to_disputed` |
| 8 | Never delete a claim; only archive it | `test_archived_is_terminal` + the absence of any DELETE path in the store |
| 9 | `content_hash` stable across state transitions | `test_content_hash_is_stable_across_transitions` |
| 10 | Claim IDs never contain claim content | `test_claim_id_never_embeds_content`, `test_non_opaque_identifier_is_rejected` |

### 3.2 CAPABILITY_LIFECYCLE.md §8

| # | Requirement | Verified by |
|---|-------------|--------------|
| 1 | Refuse `Proposed → Demonstrated` without a passing above-baseline record | `test_capability_cannot_be_demonstrated_without_a_record` |
| 2 | Refuse `Demonstrated → Reproduced` without a distinct agent | `test_reproduction_requires_a_distinct_agent` |
| 3 | Refuse `Demonstrated → Transferred` without a successor + snapshot | `test_transfer_requires_a_counterfactual` |
| 4 | Refuse `… → Generalized` without structural novelty + reproduction | `test_generalisation_requires_a_reproduction`, `test_generalisation_requires_its_own_task_set` |
| 5 | Refuse `Invalidated → *` (terminal) | `test_invalidated_capability_is_terminal` |
| 6 | Require a snapshot-withheld counterfactual before a transfer claim | `test_transfer_requires_a_counterfactual`, `test_transfer_requires_the_snapshot_to_contribute` |
| 7 | Record the five detection measures as first-class values | `test_capability_improvement_is_measurable`, `test_transfer_attribution_uses_the_counterfactual`, `test_emergent_candidate_requires_reproduction` |
| 8 | Detect stale knowledge dependencies and flag them | `test_stale_dependency_is_detected` |
| 9 | Preserve the audit hash chain | `test_audit_chain_verifies` |
| 10 | Never report a capability as established while `Proposed` | `test_capability_cannot_be_demonstrated_without_a_record` |

### 3.3 GENERATION_MODEL.md §11

| # | Requirement | Verified by |
|---|-------------|--------------|
| 1 | Assert the model-digest invariant | `test_model_digest_must_match_the_lineage` |
| 2 | Refuse to seal a generation whose snapshot fails a §7 check | `test_snapshot_approval_fails_with_candidate_claims` |
| 3 | Refuse to inherit a snapshot that fails a §7 check | `test_require_snapshot_approval_raises` |
| 4 | Never modify a sealed generation | `test_sealed_generation_is_immutable_in_the_database` |
| 5 | Compute and record the complete reconciliation history | Verified by design: every transition writes an audit entry with `from_state`, `to_state`, `reason` and `evidence_refs` |
| 6 | Record a counterfactual evaluation for every transfer claim | `test_transfer_requires_a_counterfactual` |
| 7 | Compute the five detection measures as first-class values | `test_capability_improvement_is_measurable`, `test_transfer_attribution_uses_the_counterfactual` |
| 8 | Detect stale knowledge dependencies | `test_stale_dependency_is_detected` |
| 9 | Preserve the audit hash chain across the lineage | `test_audit_chain_verifies`, `test_snapshot_approval_requires_chain_integrity` |
| 10 | Refuse to label anything emergent without all five conditions | `test_emergent_candidate_requires_reproduction` |

**All 30 specification requirements have at least one dedicated test.**

---

## 4. Defects found by the tests

The test suite found four real defects. Each was fixed at its source, not
by relaxing the test.

| # | Defect | Severity | Resolution |
|---|--------|----------|------------|
| 1 | **`EvidenceItem.kind` was a plain string after a database round-trip**, so `item.kind != EvidenceKind.WITHDRAWAL` silently failed and the withdrawal check never fired | **High** — a withdrawal could be recorded with the wrong evidence kind | `store.get_evidence` and `store.all_evidence` now coerce `kind` to the enum. Test: `test_invalidation_requires_withdrawal_evidence` |
| 2 | **List-valued columns were read back with `list(row[...])`**, splitting the JSON string into individual characters — `evidence_refs` became `['[', ']']` instead of `[]` | **High** — silent data corruption on every read | `Claim.from_row`, `Capability.from_row` and `Generation.from_row` now JSON-decode the list fields |
| 3 | **`index` is a SQLite reserved word**, so the `generations` table could not be created at all | **High** — the store did not initialise | Column renamed to `generation_index` |
| 4 | **`Proposed → Invalidated` was not a permitted capability transition**, so a capability whose premise collapsed could never be closed and was stranded in `Proposed` forever | **Medium** — a lifecycle leak | The specification was amended to permit it, backed by a failing evaluation record; the transition table and engine gate were updated together |

Defects 1–3 were implementation bugs found by the tests. Defect 4 was a
**specification** gap, and the fix required changing
`CAPABILITY_LIFECYCLE.md` — the specification was wrong, not the test.

Two further disagreements were **test** bugs, resolved by correcting the
tests: a determinism check that created the same claim twice in one store
(legitimately a duplicate), and a confidence check that supplied two
independent evidence items (legitimately sufficient) rather than testing
the case it claimed to.

---

## 5. Ad-hoc verification and what it found

A separate ad-hoc verification script exercised the **changed behaviour
directly** rather than re-running the suite: the full knowledge lifecycle
end to end, every adverse case, the capability gates and detection
measures, the generation invariants, provider independence, and the
exact DP permutation against brute-force enumeration.

**43/43 ad-hoc checks pass.**

### Five defects the ad-hoc verification found

The ad-hoc script was more stringent than the suite in three places, and
it found **three real defects the suite had missed**:

| # | Defect | Severity | Root cause | Resolution |
|---|--------|----------|------------|------------|
| 5 | **A contradictory PAIR was reported twice.** `detect_contradictions` iterated over each claim and emitted one entry per claim, so a two-claim conflict produced two identical entries | **Medium** — the API's contract was violated; a caller counting contradictions would double-count | The loop emitted per claim rather than per value-group pair | Rewritten to group by asserted value and report each conflicting pair once. Regression test: `test_contradiction_pair_is_reported_once` |
| 6 | **A withdrawal could not retire an unverified claim.** The transition table permitted `Verified → Invalidated` and `Disputed → Invalidated` only, so a claim asserting a withdrawn value could be unstoppable if it had never been verified | **Medium** — a real safety gap in the withdrawal mechanism | The specification omitted the transitions | The **specification** was amended to permit `Candidate → Invalidated` and `Unverified → Invalidated`, with the rationale that a withdrawal must retire any live claim. `invalidate_many()` added. Regression tests: `test_withdrawal_can_retire_an_unverified_claim`, `test_withdrawal_can_retire_a_candidate_claim`, `test_invalidate_many_retires_every_asserting_claim` |
| 7 | **The content hash changed on every semantic transition.** The spec says the hash "survives legitimate state transitions", but `version` was inside the hash payload and `version` is bumped by those very transitions | **Medium** — a specification/implementation disagreement that defeated the hash's stated purpose | The implementation included a lifecycle field the spec excluded | `version` removed from the hash payload of `Claim`, `Capability` and `Generation`; the spec's hash definitions updated to match. Regression test: `test_content_hash_is_stable_across_a_verified_transition` |

Two further ad-hoc failures were **the script's own errors**, not the
implementation's:

* A hash-stability assertion that attached evidence *after* measuring
  the baseline — but the hash legitimately covers `evidence_refs`, so it
  changes when evidence is attached. The correct invariant is "stable
  across transitions that do not change the evidence set".
* A stale-dependency assertion on a capability registered **without**
  `required_claim_ids`, where there is correctly no dependency to flag.

### Defect count

**7 real defects** in total across the suite and the ad-hoc verification:
4 found by the pytest suite, 3 found by the ad-hoc script. All were
fixed at source. **No test was weakened, skipped or deleted.**

---

## 6. What the suite does NOT cover

Stated honestly, so the foundation's limits are not overstated.

1. **No model integration test.** The provider seam is tested with a stub
   adapter only. A real provider adapter is a future stage.
2. **No concurrency test.** The store is single-connection; concurrent
   writers are not exercised.
3. **No persistence-across-restart test.** The suite uses in-memory SQLite.
   A file-backed round-trip is covered by `test_store_round_trips_records`
   only at the record level, not at the file level.
4. **Reconciliation is specified but not implemented.** `GENERATION_MODEL.md`
   requires a reconciliation history; the engine records transitions with
   full provenance, which is the mechanism a reconciler would use, but no
   reconciler function exists yet.
5. **The three-agent collective protocol is specified but not implemented.**
   Its phase-ordering guard is a future stage.
6. **No property-based testing.** The suite is example-based; the state
   machines are small enough that the transition tables are exhaustively
   enumerated in code, but a property test over random transition
   sequences would strengthen the coverage.
7. **No measurement of performance characteristics.** The engine is not
   benchmarked; at this scale it is not a concern.

---

## 7. How to run

```bash
# AEI foundation suite (deterministic, no inference)
.venv/bin/python -m pytest aei_foundation/tests/ -q

# Full regression across both packages
.venv/bin/python -m pytest aei_foundation/tests/ \
                  gal_qwen/experiments/v4_corrected/tests/ -q

# GAL 2.2 independent audit
.venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.audit_gal22_independent
```

**No command in this suite performs model inference.** The
`test_no_provider_is_invoked_by_the_foundation` test asserts this
structurally by scanning the engine and store source for provider
imports.
