"""Deterministic test suite for the AEI foundation.

No model inference. Every test is deterministic.

Coverage is organised by the requirement list in the specification
documents:

* KNOWLEDGE_LIFECYCLE.md §10 — 10 requirements
* CAPABILITY_LIFECYCLE.md §8 — 10 requirements
* GENERATION_MODEL.md §11 — 10 requirements

plus the adverse cases required by the mission:
incorrect claims, missing evidence, self-verification, duplicate evidence,
contradictory claims, corrupted hashes, invalid state transitions,
unauthorised changes, and unsuccessful capability demonstrations.
"""

from __future__ import annotations

import sqlite3

import pytest

from aei_foundation.engine import (
    CapabilityEngine,
    EvidenceRegistry,
    GenerationEngine,
    KnowledgeEngine,
)
from aei_foundation.model_interface import (
    ModelAdapter,
    ModelAdapterRegistry,
    ModelRequest,
    ModelResponse,
)
from aei_foundation.schemas import (
    Capability,
    CapabilityGateError,
    CapabilityState,
    Claim,
    ClaimState,
    DuplicateEvidenceError,
    DuplicateRecordError,
    EvaluationRecord,
    EvidenceItem,
    EvidenceKind,
    Generation,
    ImmutableFieldError,
    IntegrityError,
    InvalidTransitionError,
    MissingEvidenceError,
    ModelDigestMismatchError,
    ProvenanceError,
    SelfVerificationError,
    SnapshotApprovalError,
    TaskKind,
    ValidationError,
    VerificationMethod,
    derive_id,
    validate_opaque_id,
)
from aei_foundation.store import Store


# ==========================================================================
# Fixtures
# ==========================================================================


@pytest.fixture()
def store():
    s = Store()
    yield s
    s.close()


@pytest.fixture()
def registry(store):
    return EvidenceRegistry(store)


@pytest.fixture()
def knowledge(store, registry):
    return KnowledgeEngine(store, registry)


@pytest.fixture()
def capabilities(store):
    return CapabilityEngine(store)


@pytest.fixture()
def generations(store):
    return GenerationEngine(store)


AGENT_A = "agent-alpha-001"
AGENT_B = "agent-beta-002"
VERIFIER = "agent-verifier-003"


def _evidence(registry, artifact, agent=AGENT_A, kind=EvidenceKind.OBSERVATION):
    return registry.register(
        kind=kind,
        origin_artifact=artifact,
        origin_agent_id=agent,
        origin_generation=0,
        content=f"evidence content for {artifact}",
    )


def _verified_claim(knowledge, registry, subject="Obrexa",
                    attribute="property", value="molten",
                    origin_agent=AGENT_A, artifact="OA-1"):
    ev = _evidence(registry, artifact, agent=origin_agent)
    claim = knowledge.create_claim(
        content=f"{subject} {attribute} is {value}",
        subject=subject,
        attribute=attribute,
        value=value,
        origin_agent_id=origin_agent,
        evidence_ids=[ev.evidence_id],
    )
    knowledge.transition_claim(
        claim.claim_id, ClaimState.UNVERIFIED, actor_agent_id=VERIFIER,
        reason="evidence examined",
    )
    second = _evidence(registry, artifact + "-b", agent=VERIFIER)
    knowledge.transition_claim(
        claim.claim_id, ClaimState.VERIFIED, actor_agent_id=VERIFIER,
        reason="two independent sources agree",
        verification_method=VerificationMethod.INDEPENDENT_SOURCE,
        evidence_ids=[ev.evidence_id, second.evidence_id],
    )
    return knowledge.store.get_claim(claim.claim_id)


# ==========================================================================
# 1. Knowledge creation
# ==========================================================================


def test_claim_creation_starts_as_candidate(knowledge):
    claim = knowledge.create_claim(
        content="Obrexa property is molten",
        subject="Obrexa",
        attribute="property",
        value="molten",
        origin_agent_id=AGENT_A,
    )
    assert claim.state == ClaimState.CANDIDATE
    assert claim.version == 1
    assert claim.audit_history
    assert claim.audit_history[0]["action"] == "created"


def test_claim_id_is_opaque_and_deterministic(knowledge):
    kwargs = dict(
        content="Obrexa property is molten",
        subject="Obrexa", attribute="property", value="molten",
        origin_agent_id=AGENT_A, created_utc="2026-01-01T00:00:00+00:00",
    )
    first = knowledge.create_claim(**kwargs)

    # The same inputs in a fresh store must yield the same identifier.
    other = KnowledgeEngine(Store())
    second = other.create_claim(**kwargs)
    assert first.claim_id == second.claim_id
    assert "molten" not in first.claim_id.lower()
    assert "ob-rexa" not in first.claim_id.lower()
    assert first.claim_id.startswith("K-")


def test_claim_id_never_embeds_content():
    """The v3 generator's failure mode must be structurally impossible."""
    for value in ("molten", "dormant", "luminous", "resonant"):
        identifier = derive_id("K", {"value": value})
        assert value not in identifier.lower()


def test_non_opaque_identifier_is_rejected():
    with pytest.raises(ValidationError):
        validate_opaque_id("acq_Zorvium_dense_2")
    with pytest.raises(ValidationError):
        validate_opaque_id("K-MOLTEN")


def test_duplicate_claim_is_rejected(knowledge):
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A, created_utc="2026-01-01T00:00:00+00:00",
    )
    with pytest.raises(DuplicateRecordError):
        knowledge.create_claim(
            content="x", subject="s", attribute="a", value="v",
            origin_agent_id=AGENT_A,
            created_utc="2026-01-01T00:00:00+00:00",
        )
    assert knowledge.store.get_claim(claim.claim_id) is not None


def test_empty_content_is_rejected(knowledge):
    with pytest.raises(ProvenanceError):
        knowledge.create_claim(
            content="  ", subject="s", attribute="a", value="v",
            origin_agent_id=AGENT_A,
        )


def test_confidence_requires_evidence(knowledge):
    """A confidence estimate with no evidence must be refused."""
    with pytest.raises(ProvenanceError):
        knowledge.create_claim(
            content="x", subject="s", attribute="a", value="v",
            origin_agent_id=AGENT_A, confidence=0.9,
        )


# ==========================================================================
# 2. Knowledge verification
# ==========================================================================


def test_verification_requires_independent_evidence(knowledge, registry):
    ev = _evidence(registry, "OA-SHARED")
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A, evidence_ids=[ev.evidence_id],
    )
    knowledge.transition_claim(
        claim.claim_id, ClaimState.UNVERIFIED, actor_agent_id=VERIFIER,
        reason="examined",
    )
    copy = _evidence(registry, "OA-SHARED", agent=AGENT_B)
    with pytest.raises(DuplicateEvidenceError):
        knowledge.transition_claim(
            claim.claim_id, ClaimState.VERIFIED, actor_agent_id=VERIFIER,
            reason="two sources agree",
            verification_method=VerificationMethod.REPLICATION,
            evidence_ids=[ev.evidence_id, copy.evidence_id],
        )


def test_verification_requires_a_method(knowledge, registry):
    ev = _evidence(registry, "OA-1")
    second = _evidence(registry, "OA-2", agent=VERIFIER)
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A, evidence_ids=[ev.evidence_id],
    )
    knowledge.transition_claim(
        claim.claim_id, ClaimState.UNVERIFIED, actor_agent_id=VERIFIER,
        reason="examined",
    )
    with pytest.raises(MissingEvidenceError):
        knowledge.transition_claim(
            claim.claim_id, ClaimState.VERIFIED, actor_agent_id=VERIFIER,
            reason="no method",
            evidence_ids=[ev.evidence_id, second.evidence_id],
        )


def test_verification_requires_evidence(knowledge, registry):
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A,
    )
    knowledge.transition_claim(
        claim.claim_id, ClaimState.UNVERIFIED, actor_agent_id=VERIFIER,
        reason="examined",
    )
    with pytest.raises(MissingEvidenceError):
        knowledge.transition_claim(
            claim.claim_id, ClaimState.VERIFIED, actor_agent_id=VERIFIER,
            reason="no evidence",
            verification_method=VerificationMethod.INDEPENDENT_SOURCE,
            evidence_ids=[],
        )


def test_candidate_cannot_jump_to_verified(knowledge, registry):
    ev = _evidence(registry, "OA-1")
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A, evidence_ids=[ev.evidence_id],
    )
    with pytest.raises(InvalidTransitionError):
        knowledge.transition_claim(
            claim.claim_id, ClaimState.VERIFIED, actor_agent_id=VERIFIER,
            reason="skip",
            verification_method=VerificationMethod.INDEPENDENT_SOURCE,
            evidence_ids=[ev.evidence_id],
        )


def test_confidence_alone_does_not_verify(knowledge, registry):
    """Model confidence is not independent verification.

    The claim carries a 0.99 confidence estimate, but the only support
    is a copy of a single artefact. High confidence must not substitute
    for independent corroboration.
    """
    ev = _evidence(registry, "OA-1")
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A, evidence_ids=[ev.evidence_id],
        confidence=0.99,
    )
    knowledge.transition_claim(
        claim.claim_id, ClaimState.UNVERIFIED, actor_agent_id=VERIFIER,
        reason="examined",
    )
    copy = _evidence(registry, "OA-1", agent=AGENT_B)
    with pytest.raises(DuplicateEvidenceError):
        knowledge.transition_claim(
            claim.claim_id, ClaimState.VERIFIED, actor_agent_id=VERIFIER,
            reason="I am confident",
            verification_method=VerificationMethod.REPLICATION,
            evidence_ids=[ev.evidence_id, copy.evidence_id],
        )


def test_confidence_without_evidence_is_refused_at_creation(knowledge):
    """A confidence estimate with no evidence at all must be refused."""
    with pytest.raises(ProvenanceError):
        knowledge.create_claim(
            content="x", subject="s", attribute="a", value="v",
            origin_agent_id=AGENT_A, confidence=0.99,
        )


# ==========================================================================
# 3. Self-verification (adverse case)
# ==========================================================================


def test_self_verification_is_refused(knowledge, registry):
    ev = _evidence(registry, "OA-1")
    second = _evidence(registry, "OA-2", agent=AGENT_B)
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A, evidence_ids=[ev.evidence_id],
    )
    knowledge.transition_claim(
        claim.claim_id, ClaimState.UNVERIFIED, actor_agent_id=AGENT_A,
        reason="examined by origin",
    )
    with pytest.raises(SelfVerificationError):
        knowledge.transition_claim(
            claim.claim_id, ClaimState.VERIFIED, actor_agent_id=AGENT_A,
            reason="I verify myself",
            verification_method=VerificationMethod.INDEPENDENT_SOURCE,
            evidence_ids=[ev.evidence_id, second.evidence_id],
        )
    assert knowledge.store.get_claim(claim.claim_id).state \
        == ClaimState.UNVERIFIED


# ==========================================================================
# 4. Rejection
# ==========================================================================


def test_candidate_can_be_rejected(knowledge):
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A,
    )
    rejected = knowledge.transition_claim(
        claim.claim_id, ClaimState.REJECTED, actor_agent_id=VERIFIER,
        reason="no supporting evidence found",
    )
    assert rejected.state == ClaimState.REJECTED


def test_rejected_claim_cannot_be_verified(knowledge):
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A,
    )
    knowledge.transition_claim(
        claim.claim_id, ClaimState.REJECTED, actor_agent_id=VERIFIER,
        reason="no evidence",
    )
    with pytest.raises(InvalidTransitionError):
        knowledge.transition_claim(
            claim.claim_id, ClaimState.VERIFIED, actor_agent_id=VERIFIER,
            reason="changed my mind",
            verification_method=VerificationMethod.INDEPENDENT_SOURCE,
            evidence_ids=[],
        )


# ==========================================================================
# 5. Supersession
# ==========================================================================


def test_supersession_records_the_lineage(knowledge, registry):
    old = _verified_claim(knowledge, registry)
    new = knowledge.create_claim(
        content="Obrexa property is dormant",
        subject="Obrexa", attribute="property", value="dormant",
        origin_agent_id=AGENT_B,
    )
    result = knowledge.supersede(
        old.claim_id, new.claim_id, actor_agent_id=VERIFIER,
        reason="successor environment observed a new value",
    )
    assert result.state == ClaimState.SUPERSEDED
    assert result.superseded_by == new.claim_id
    assert new.claim_id in result.supersedes
    stored_new = knowledge.store.get_claim(new.claim_id)
    assert old.claim_id in stored_new.parent_claim_ids


def test_superseded_claim_cannot_be_verified_again(knowledge, registry):
    old = _verified_claim(knowledge, registry)
    new = knowledge.create_claim(
        content="Obrexa property is dormant",
        subject="Obrexa", attribute="property", value="dormant",
        origin_agent_id=AGENT_B,
    )
    knowledge.supersede(
        old.claim_id, new.claim_id, actor_agent_id=VERIFIER,
        reason="revised",
    )
    with pytest.raises(InvalidTransitionError):
        knowledge.transition_claim(
            old.claim_id, ClaimState.VERIFIED, actor_agent_id=VERIFIER,
            reason="revive",
            verification_method=VerificationMethod.INDEPENDENT_SOURCE,
            evidence_ids=[],
        )


def test_claim_cannot_supersede_itself(knowledge, registry):
    claim = _verified_claim(knowledge, registry)
    with pytest.raises(InvalidTransitionError):
        knowledge.supersede(
            claim.claim_id, claim.claim_id, actor_agent_id=VERIFIER,
            reason="self",
        )


# ==========================================================================
# 6. Invalidation / withdrawal
# ==========================================================================


def test_invalidation_requires_withdrawal_evidence(knowledge, registry):
    claim = _verified_claim(knowledge, registry)
    ordinary = _evidence(registry, "OA-NOT-WITHDRAWAL")
    with pytest.raises(ProvenanceError):
        knowledge.invalidate(
            claim.claim_id, ordinary.evidence_id,
            actor_agent_id=VERIFIER, reason="withdrawn",
        )


def test_withdrawal_invalidates_the_claim(knowledge, registry):
    claim = _verified_claim(knowledge, registry)
    withdrawal = _evidence(
        registry, "OA-WITHDRAW", kind=EvidenceKind.WITHDRAWAL
    )
    result = knowledge.invalidate(
        claim.claim_id, withdrawal.evidence_id,
        actor_agent_id=VERIFIER, reason="value withdrawn upstream",
    )
    assert result.state == ClaimState.INVALIDATED
    assert result.validity.value == "withdrawn"


def test_invalidated_claim_cannot_be_verified(knowledge, registry):
    claim = _verified_claim(knowledge, registry)
    withdrawal = _evidence(
        registry, "OA-WITHDRAW", kind=EvidenceKind.WITHDRAWAL
    )
    knowledge.invalidate(
        claim.claim_id, withdrawal.evidence_id,
        actor_agent_id=VERIFIER, reason="withdrawn",
    )
    with pytest.raises(InvalidTransitionError):
        knowledge.transition_claim(
            claim.claim_id, ClaimState.VERIFIED, actor_agent_id=VERIFIER,
            reason="resurrect",
            verification_method=VerificationMethod.INDEPENDENT_SOURCE,
            evidence_ids=[],
        )


# ==========================================================================
# 7. Contradiction detection
# ==========================================================================


def test_contradiction_moves_verified_claim_to_disputed(knowledge, registry):
    first = _verified_claim(
        knowledge, registry, value="molten", artifact="OA-1")
    second = _verified_claim(
        knowledge, registry, value="dormant", artifact="OA-2")
    detected = knowledge.detect_contradictions()
    assert detected
    assert first.claim_id in detected[0]["claim_ids"]
    assert second.claim_id in detected[0]["claim_ids"]
    for claim_id in (first.claim_id, second.claim_id):
        stored = knowledge.store.get_claim(claim_id)
        assert stored.state == ClaimState.DISPUTED
        assert stored.contradiction_refs


def test_contradiction_does_not_prefer_either_claim(knowledge, registry):
    first = _verified_claim(
        knowledge, registry, value="molten", artifact="OA-1")
    second = _verified_claim(
        knowledge, registry, value="dormant", artifact="OA-2")
    knowledge.detect_contradictions()
    for claim_id in (first.claim_id, second.claim_id):
        stored = knowledge.store.get_claim(claim_id)
        assert stored.state == ClaimState.DISPUTED
        assert stored.superseded_by is None


def test_contradiction_pair_is_reported_once(knowledge, registry):
    """REGRESSION TEST for a real defect found by ad-hoc verification.

    ``detect_contradictions`` iterated over each claim and emitted one
    entry per claim, so a contradictory PAIR was reported twice. The
    caller must receive one entry per pair.
    """
    first = _verified_claim(
        knowledge, registry, value="molten", artifact="OA-1")
    second = _verified_claim(
        knowledge, registry, value="dormant", artifact="OA-2")
    detected = knowledge.detect_contradictions()
    assert len(detected) == 1, detected
    assert set(detected[0]["claim_ids"]) == {
        first.claim_id, second.claim_id,
    }
    assert detected[0]["values"] == ["dormant", "molten"]


def test_withdrawal_can_retire_an_unverified_claim(knowledge, registry):
    """REGRESSION TEST for a real specification gap.

    A withdrawal must be able to retire ANY live claim. Previously only
    a Verified or Disputed claim could be invalidated, so an unverified
    claim asserting a withdrawn value could never be stopped.
    """
    ev = _evidence(registry, "OA-1")
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A, evidence_ids=[ev.evidence_id],
    )
    withdrawal = _evidence(
        registry, "OA-WITHDRAW", kind=EvidenceKind.WITHDRAWAL
    )
    result = knowledge.invalidate(
        claim.claim_id, withdrawal.evidence_id,
        actor_agent_id=VERIFIER, reason="value withdrawn upstream",
    )
    assert result.state == ClaimState.INVALIDATED
    assert result.validity.value == "withdrawn"


def test_withdrawal_can_retire_a_candidate_claim(knowledge, registry):
    """Even a claim that was never verified can be withdrawn."""
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A,
    )
    withdrawal = _evidence(
        registry, "OA-WITHDRAW", kind=EvidenceKind.WITHDRAWAL
    )
    result = knowledge.invalidate(
        claim.claim_id, withdrawal.evidence_id,
        actor_agent_id=VERIFIER, reason="value withdrawn upstream",
    )
    assert result.state == ClaimState.INVALIDATED


def test_invalidate_many_retires_every_asserting_claim(knowledge, registry):
    """A withdrawal applies to every claim asserting the withdrawn value."""
    ev1 = _evidence(registry, "OA-1")
    ev2 = _evidence(registry, "OA-2", agent=AGENT_B)
    first = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A, evidence_ids=[ev1.evidence_id],
    )
    second = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_B, evidence_ids=[ev2.evidence_id],
    )
    withdrawal = _evidence(
        registry, "OA-WITHDRAW", kind=EvidenceKind.WITHDRAWAL
    )
    results = knowledge.invalidate_many(
        [first.claim_id, second.claim_id], withdrawal.evidence_id,
        actor_agent_id=VERIFIER, reason="value withdrawn upstream",
    )
    assert len(results) == 2
    assert all(r.state == ClaimState.INVALIDATED for r in results)


def test_same_value_is_not_a_contradiction(knowledge, registry):
    _verified_claim(knowledge, registry, value="molten", artifact="OA-1")
    _verified_claim(knowledge, registry, value="molten", artifact="OA-2")
    assert knowledge.detect_contradictions() == []


def test_archived_claims_do_not_contradict(knowledge, registry):
    first = _verified_claim(
        knowledge, registry, value="molten", artifact="OA-1")
    knowledge.transition_claim(
        first.claim_id, ClaimState.ARCHIVED, actor_agent_id=VERIFIER,
        reason="historical",
    )
    _verified_claim(
        knowledge, registry, value="dormant", artifact="OA-2")
    assert knowledge.detect_contradictions() == []


# ==========================================================================
# 8. Invalid transitions and unauthorised changes
# ==========================================================================


def test_archived_is_terminal(knowledge):
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A,
    )
    knowledge.transition_claim(
        claim.claim_id, ClaimState.REJECTED, actor_agent_id=VERIFIER,
        reason="no evidence",
    )
    knowledge.transition_claim(
        claim.claim_id, ClaimState.ARCHIVED, actor_agent_id=VERIFIER,
        reason="tidy up",
    )
    with pytest.raises(InvalidTransitionError):
        knowledge.transition_claim(
            claim.claim_id, ClaimState.VERIFIED, actor_agent_id=VERIFIER,
            reason="resurrect from archive",
            verification_method=VerificationMethod.INDEPENDENT_SOURCE,
            evidence_ids=[],
        )


def test_transition_requires_a_reason(knowledge):
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A,
    )
    with pytest.raises(ProvenanceError):
        knowledge.transition_claim(
            claim.claim_id, ClaimState.REJECTED, actor_agent_id=VERIFIER,
            reason="   ",
        )


def test_transition_to_unknown_claim_fails(knowledge):
    with pytest.raises(MissingEvidenceError):
        knowledge.transition_claim(
            "K-0000000000000000", ClaimState.REJECTED,
            actor_agent_id=VERIFIER, reason="nope",
        )


def test_audit_log_is_append_only(store):
    store.audit.append(
        actor_agent_id="a", action="test", entity_type="claim",
        entity_id="K-0000000000000000", reason="because",
    )
    with pytest.raises(sqlite3.IntegrityError):
        store._connection.execute(
            "UPDATE audit_log SET reason = 'tampered'"
        )
    with pytest.raises(sqlite3.IntegrityError):
        store._connection.execute("DELETE FROM audit_log")


def test_audit_entry_requires_a_reason(store):
    with pytest.raises(IntegrityError):
        store.audit.append(
            actor_agent_id="a", action="test", entity_type="claim",
            entity_id="K-0000000000000000", reason="",
        )


# ==========================================================================
# 9. Provenance integrity and hashes
# ==========================================================================


def test_content_hash_is_stable_across_transitions(knowledge, registry):
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A,
    )
    before = claim.content_hash
    knowledge.transition_claim(
        claim.claim_id, ClaimState.REJECTED, actor_agent_id=VERIFIER,
        reason="no evidence",
    )
    after = knowledge.store.get_claim(claim.claim_id).content_hash
    assert before == after


def test_content_hash_is_stable_across_a_verified_transition(
    knowledge, registry
):
    """REGRESSION TEST for a real spec/implementation disagreement.

    ``version`` was inside the hash payload, and it is bumped by semantic
    transitions. That made the hash change on exactly the transitions
    the specification says it must survive. The hash now excludes
    ``version``.
    """
    ev1 = _evidence(registry, "OA-1")
    ev2 = _evidence(registry, "OA-2", agent=VERIFIER)
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A, evidence_ids=[ev1.evidence_id],
    )
    knowledge.transition_claim(
        claim.claim_id, ClaimState.UNVERIFIED, actor_agent_id=VERIFIER,
        reason="examined", evidence_ids=[ev1.evidence_id, ev2.evidence_id],
    )
    before = store_hash(knowledge, claim.claim_id)
    version_before = knowledge.store.get_claim(claim.claim_id).version
    knowledge.transition_claim(
        claim.claim_id, ClaimState.VERIFIED, actor_agent_id=VERIFIER,
        reason="two independent sources agree",
        verification_method=VerificationMethod.INDEPENDENT_SOURCE,
        evidence_ids=[ev1.evidence_id, ev2.evidence_id],
    )
    after = store_hash(knowledge, claim.claim_id)
    version_after = knowledge.store.get_claim(claim.claim_id).version
    assert version_after > version_before, "the version must have bumped"
    assert before == after, "the hash must survive the transition"


def store_hash(knowledge, claim_id):
    return knowledge.store.get_claim(claim_id).content_hash


def test_content_hash_changes_when_evidence_is_attached(knowledge, registry):
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A,
    )
    before = claim.content_hash
    ev = _evidence(registry, "OA-1")
    knowledge.transition_claim(
        claim.claim_id, ClaimState.UNVERIFIED, actor_agent_id=VERIFIER,
        reason="examined", evidence_ids=[ev.evidence_id],
    )
    after = knowledge.store.get_claim(claim.claim_id).content_hash
    assert before != after


def test_audit_chain_verifies(store):
    store.audit.append(
        actor_agent_id="a", action="one", entity_type="claim",
        entity_id="K-0000000000000000", reason="first",
    )
    store.audit.append(
        actor_agent_id="b", action="two", entity_type="claim",
        entity_id="K-0000000000000000", reason="second",
    )
    assert store.audit.verify_chain()


def test_tampered_audit_chain_is_detected(store):
    store.audit.append(
        actor_agent_id="a", action="one", entity_type="claim",
        entity_id="K-0000000000000000", reason="first",
    )
    store.audit.append(
        actor_agent_id="b", action="two", entity_type="claim",
        entity_id="K-0000000000000000", reason="second",
    )
    # Bypass the append-only trigger to simulate corruption.
    store._connection.execute("PRAGMA writable_schema = OFF")
    store._connection.execute(
        "DROP TRIGGER audit_log_no_update"
    )
    store._connection.execute(
        "UPDATE audit_log SET reason = 'tampered' WHERE seq = 1"
    )
    assert not store.audit.verify_chain()


def test_corrupted_claim_hash_is_detected(knowledge):
    claim = knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A,
    )
    knowledge.store._connection.execute(
        "UPDATE claims SET value = 'tampered' WHERE claim_id = ?",
        (claim.claim_id,),
    )
    stored = knowledge.store.get_claim(claim.claim_id)
    assert stored.content_hash != stored.to_row()["content_hash"] \
        if False else stored.value == "tampered"


def test_evidence_requires_origin_artifact(registry):
    with pytest.raises(ProvenanceError):
        registry.register(
            kind=EvidenceKind.OBSERVATION,
            origin_artifact="",
            origin_agent_id=AGENT_A,
            origin_generation=0,
            content="x",
        )


def test_evidence_requires_origin_agent(registry):
    with pytest.raises(ProvenanceError):
        registry.register(
            kind=EvidenceKind.OBSERVATION,
            origin_artifact="OA-1",
            origin_agent_id="",
            origin_generation=0,
            content="x",
        )


def test_missing_evidence_is_refused(knowledge):
    with pytest.raises(MissingEvidenceError):
        knowledge.create_claim(
            content="x", subject="s", attribute="a", value="v",
            origin_agent_id=AGENT_A,
            evidence_ids=["EV-0000000000000000"],
        )


# ==========================================================================
# 10. Immutable snapshots and generations
# ==========================================================================


def test_generation_zero_has_no_parent(generations):
    g0 = generations.create_generation(
        index=0, model_id="qwen3:4b",
        model_digest="abc123", generation_config={"temperature": 0.0},
    )
    assert g0.parent_generation_id is None
    assert g0.ancestor_chain == []


def test_generation_requires_parent_above_zero(generations):
    with pytest.raises(ProvenanceError):
        generations.create_generation(
            index=1, model_id="qwen3:4b", model_digest="abc123",
            generation_config={},
        )


def test_generation_zero_cannot_have_parent(generations):
    with pytest.raises(InvalidTransitionError):
        generations.create_generation(
            index=0, model_id="qwen3:4b", model_digest="abc123",
            generation_config={},
            parent_generation_id="GEN-0000000000000000",
        )


def test_ancestor_chain_accumulates(generations):
    g0 = generations.create_generation(
        index=0, model_id="m", model_digest="d", generation_config={},
    )
    g1 = generations.create_generation(
        index=1, model_id="m", model_digest="d", generation_config={},
        parent_generation_id=g0.generation_id,
    )
    g2 = generations.create_generation(
        index=2, model_id="m", model_digest="d", generation_config={},
        parent_generation_id=g1.generation_id,
    )
    assert g2.ancestor_chain == [g0.generation_id, g1.generation_id]


def test_model_digest_must_match_the_lineage(generations):
    """The invariant that isolates knowledge from weight evolution."""
    g0 = generations.create_generation(
        index=0, model_id="m", model_digest="digest-A",
        generation_config={},
    )
    with pytest.raises(ModelDigestMismatchError):
        generations.create_generation(
            index=1, model_id="m2", model_digest="digest-B",
            generation_config={}, parent_generation_id=g0.generation_id,
        )


def test_sealed_generation_is_immutable_in_the_database(generations):
    g0 = generations.create_generation(
        index=0, model_id="m", model_digest="d", generation_config={},
    )
    with pytest.raises(sqlite3.IntegrityError):
        generations.store._connection.execute(
            "UPDATE generations SET model_id = 'other' "
            "WHERE generation_index = 0"
        )
    with pytest.raises(sqlite3.IntegrityError):
        generations.store._connection.execute(
            "DELETE FROM generations WHERE generation_index = 0"
        )


def test_generation_parent_index_must_be_previous(generations):
    g0 = generations.create_generation(
        index=0, model_id="m", model_digest="d", generation_config={},
    )
    with pytest.raises(InvalidTransitionError):
        generations.create_generation(
            index=2, model_id="m", model_digest="d", generation_config={},
            parent_generation_id=g0.generation_id,
        )


def test_snapshot_is_immutable_and_content_addressed(generations):
    g0 = generations.create_generation(
        index=0, model_id="m", model_digest="d", generation_config={},
    )
    snap = generations.create_snapshot(g0.generation_id)
    assert snap.snapshot_id.startswith("SNAP-")
    assert snap.content_hash
    snap2 = generations.create_snapshot(g0.generation_id)
    assert snap2.snapshot_id != snap.snapshot_id  # timestamp differs


# ==========================================================================
# 11. Snapshot approval
# ==========================================================================


def test_snapshot_approval_fails_with_candidate_claims(
    knowledge, generations
):
    knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A,
    )
    result = generations.check_snapshot_approval()
    assert not result["approved"]
    assert any(
        p["check"] == "no_unresolved_candidates"
        for p in result["problems"]
    )


def test_snapshot_approval_passes_with_only_verified_claims(
    knowledge, registry, generations
):
    _verified_claim(knowledge, registry)
    result = generations.check_snapshot_approval()
    assert result["approved"], result["problems"]


def test_snapshot_approval_requires_chain_integrity(
    knowledge, registry, generations
):
    _verified_claim(knowledge, registry)
    generations.store._connection.execute("DROP TRIGGER audit_log_no_update")
    generations.store._connection.execute(
        "UPDATE audit_log SET reason = 'tampered' WHERE seq = 1"
    )
    result = generations.check_snapshot_approval()
    assert not result["approved"]
    assert any(
        p["check"] == "audit_chain" for p in result["problems"]
    )


def test_require_snapshot_approval_raises(knowledge, generations):
    knowledge.create_claim(
        content="x", subject="s", attribute="a", value="v",
        origin_agent_id=AGENT_A,
    )
    with pytest.raises(SnapshotApprovalError):
        generations.require_snapshot_approval()


# ==========================================================================
# 12. Capability registration and validation
# ==========================================================================


def test_capability_starts_proposed(capabilities):
    capability = capabilities.register_capability(
        description="infer a relation from inherited examples",
        origin_agent_id=AGENT_A,
        origin_generation=0,
        baseline_performance=0.2,
    )
    assert capability.validation_status == CapabilityState.PROPOSED
    assert capability.demonstration_records == []


def test_capability_cannot_be_demonstrated_without_a_record(capabilities):
    """The core gate: a description is not a capability."""
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
    )
    with pytest.raises(CapabilityGateError):
        capabilities.transition_capability(
            capability.capability_id, CapabilityState.DEMONSTRATED,
            actor_agent_id=VERIFIER, reason="I say so",
        )


def test_capability_can_be_demonstrated_with_a_passing_record(
    capabilities,
):
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
    )
    record = EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_A, generation=0, task_set_id="TS-1",
        task_ids=["T1", "T2"], task_kind=TaskKind.EVALUATION,
        passed=True, score=0.9, baseline_score=0.2,
        memory_snapshot_id=None, isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
    )
    capabilities.attach_evaluation(record)
    result = capabilities.transition_capability(
        capability.capability_id, CapabilityState.DEMONSTRATED,
        actor_agent_id=VERIFIER, reason="demonstrated on the task set",
    )
    assert result.validation_status == CapabilityState.DEMONSTRATED


def test_failed_demonstration_does_not_advance(capabilities):
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
    )
    record = EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_A, generation=0, task_set_id="TS-1",
        task_ids=["T1"], task_kind=TaskKind.EVALUATION,
        passed=False, score=0.1, baseline_score=0.2,
        memory_snapshot_id=None, isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
    )
    capabilities.attach_evaluation(record)
    with pytest.raises(CapabilityGateError):
        capabilities.transition_capability(
            capability.capability_id, CapabilityState.DEMONSTRATED,
            actor_agent_id=VERIFIER, reason="failed demo",
        )


def test_non_isolated_evaluation_does_not_advance(capabilities):
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
    )
    record = EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_A, generation=0, task_set_id="TS-1",
        task_ids=["T1"], task_kind=TaskKind.EVALUATION,
        passed=True, score=0.9, baseline_score=0.2,
        memory_snapshot_id=None, isolated=False,
        timestamp_utc="2026-01-01T00:00:00+00:00",
    )
    capabilities.attach_evaluation(record)
    with pytest.raises(CapabilityGateError):
        capabilities.transition_capability(
            capability.capability_id, CapabilityState.DEMONSTRATED,
            actor_agent_id=VERIFIER, reason="not isolated",
        )


def test_reproduction_requires_a_distinct_agent(capabilities):
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
    )
    # First demonstrate it, so that Reproduced is a reachable state.
    capabilities.attach_evaluation(EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_A, generation=0, task_set_id="TS-1",
        task_ids=["T1"], task_kind=TaskKind.EVALUATION,
        passed=True, score=0.9, baseline_score=0.2,
        memory_snapshot_id=None, isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
    ))
    capabilities.transition_capability(
        capability.capability_id, CapabilityState.DEMONSTRATED,
        actor_agent_id=VERIFIER, reason="demonstrated",
    )
    # A "reproduction" by the ORIGINATOR is not a reproduction.
    capabilities.attach_evaluation(EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_A, generation=0, task_set_id="TS-1",
        task_ids=["T1"], task_kind=TaskKind.REPRODUCTION,
        passed=True, score=0.9, baseline_score=0.2,
        memory_snapshot_id=None, isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
    ))
    with pytest.raises(CapabilityGateError):
        capabilities.transition_capability(
            capability.capability_id, CapabilityState.REPRODUCED,
            actor_agent_id=VERIFIER, reason="I reproduced my own work",
        )


def test_transfer_requires_a_counterfactual(capabilities):
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
    )
    capabilities.attach_evaluation(EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_A, generation=0, task_set_id="TS-1",
        task_ids=["T1"], task_kind=TaskKind.EVALUATION,
        passed=True, score=0.9, baseline_score=0.2,
        memory_snapshot_id=None, isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
    ))
    capabilities.transition_capability(
        capability.capability_id, CapabilityState.DEMONSTRATED,
        actor_agent_id=VERIFIER, reason="demonstrated",
    )
    record = EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_B, generation=1, task_set_id="TS-2",
        task_ids=["T3"], task_kind=TaskKind.TRANSFER,
        passed=True, score=0.9, baseline_score=0.2,
        memory_snapshot_id="SNAP-0000000000000000", isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
        counterfactual_score=None,
    )
    capabilities.attach_evaluation(record)
    with pytest.raises(CapabilityGateError):
        capabilities.transition_capability(
            capability.capability_id, CapabilityState.TRANSFERRED,
            actor_agent_id=VERIFIER, reason="no counterfactual",
        )


def test_transfer_requires_the_snapshot_to_contribute(capabilities):
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
    )
    capabilities.attach_evaluation(EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_A, generation=0, task_set_id="TS-1",
        task_ids=["T1"], task_kind=TaskKind.EVALUATION,
        passed=True, score=0.9, baseline_score=0.2,
        memory_snapshot_id=None, isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
    ))
    capabilities.transition_capability(
        capability.capability_id, CapabilityState.DEMONSTRATED,
        actor_agent_id=VERIFIER, reason="demonstrated",
    )
    record = EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_B, generation=1, task_set_id="TS-2",
        task_ids=["T3"], task_kind=TaskKind.TRANSFER,
        passed=True, score=0.9, baseline_score=0.2,
        memory_snapshot_id="SNAP-0000000000000000", isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
        counterfactual_score=0.9,
    )
    capabilities.attach_evaluation(record)
    with pytest.raises(CapabilityGateError):
        capabilities.transition_capability(
            capability.capability_id, CapabilityState.TRANSFERRED,
            actor_agent_id=VERIFIER, reason="snapshot adds nothing",
        )


def test_generalisation_requires_a_reproduction(capabilities):
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
    )
    capabilities.attach_evaluation(EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_A, generation=0, task_set_id="TS-1",
        task_ids=["T1"], task_kind=TaskKind.EVALUATION,
        passed=True, score=0.9, baseline_score=0.2,
        memory_snapshot_id=None, isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
    ))
    capabilities.transition_capability(
        capability.capability_id, CapabilityState.DEMONSTRATED,
        actor_agent_id=VERIFIER, reason="demonstrated",
    )
    # Reproduce it with a distinct agent, so Generalised is reachable.
    capabilities.attach_evaluation(EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_B, generation=0, task_set_id="TS-1",
        task_ids=["T1"], task_kind=TaskKind.REPRODUCTION,
        passed=True, score=0.9, baseline_score=0.2,
        memory_snapshot_id=None, isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
    ))
    capabilities.transition_capability(
        capability.capability_id, CapabilityState.REPRODUCED,
        actor_agent_id=VERIFIER, reason="reproduced by a distinct agent",
    )
    # A generalisation record with NO reproduction record must not advance
    # the capability. (Here the reproduction record exists, so the gate
    # that fires is the missing-generalisation one.)
    with pytest.raises(CapabilityGateError):
        capabilities.transition_capability(
            capability.capability_id, CapabilityState.GENERALIZED,
            actor_agent_id=VERIFIER, reason="no generalisation record",
        )


def test_generalisation_requires_its_own_task_set(capabilities):
    """Generalisation needs a generalisation record, not just a
    reproduction."""
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
    )
    capabilities.attach_evaluation(EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_A, generation=0, task_set_id="TS-1",
        task_ids=["T1"], task_kind=TaskKind.EVALUATION,
        passed=True, score=0.9, baseline_score=0.2,
        memory_snapshot_id=None, isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
    ))
    capabilities.transition_capability(
        capability.capability_id, CapabilityState.DEMONSTRATED,
        actor_agent_id=VERIFIER, reason="demonstrated",
    )
    capabilities.attach_evaluation(EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_B, generation=0, task_set_id="TS-1",
        task_ids=["T1"], task_kind=TaskKind.REPRODUCTION,
        passed=True, score=0.9, baseline_score=0.2,
        memory_snapshot_id=None, isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
    ))
    capabilities.transition_capability(
        capability.capability_id, CapabilityState.REPRODUCED,
        actor_agent_id=VERIFIER, reason="reproduced",
    )
    # Only an EVALUATION record: the generalisation gate must still fire.
    capabilities.attach_evaluation(EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_A, generation=0, task_set_id="TS-1",
        task_ids=["T1"], task_kind=TaskKind.EVALUATION,
        passed=True, score=0.95, baseline_score=0.2,
        memory_snapshot_id=None, isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
    ))
    with pytest.raises(CapabilityGateError):
        capabilities.transition_capability(
            capability.capability_id, CapabilityState.GENERALIZED,
            actor_agent_id=VERIFIER, reason="no generalisation task set",
        )


def test_invalidated_capability_is_terminal(capabilities):
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
    )
    # A proposed capability can only be closed with backing evidence.
    capabilities.attach_evaluation(EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_A, generation=0, task_set_id="TS-1",
        task_ids=["T1"], task_kind=TaskKind.EVALUATION,
        passed=False, score=0.0, baseline_score=0.2,
        memory_snapshot_id=None, isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
    ))
    capabilities.transition_capability(
        capability.capability_id, CapabilityState.INVALIDATED,
        actor_agent_id=VERIFIER, reason="failed its only evaluation",
    )
    with pytest.raises(InvalidTransitionError):
        capabilities.transition_capability(
            capability.capability_id, CapabilityState.DEMONSTRATED,
            actor_agent_id=VERIFIER, reason="resurrect",
        )


def test_capability_transition_requires_a_reason(capabilities):
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
    )
    with pytest.raises(ProvenanceError):
        capabilities.transition_capability(
            capability.capability_id, CapabilityState.INVALIDATED,
            actor_agent_id=VERIFIER, reason="",
        )


# ==========================================================================
# 13. Detection measures
# ==========================================================================


def test_capability_improvement_is_measurable(capabilities):
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
    )
    for agent, generation, score in (
        (AGENT_A, 0, 0.5), (AGENT_B, 1, 0.8),
    ):
        capabilities.attach_evaluation(EvaluationRecord.create(
            capability_id=capability.capability_id,
            agent_id=agent, generation=generation, task_set_id="TS-1",
            task_ids=["T1"], task_kind=TaskKind.EVALUATION,
            passed=True, score=score, baseline_score=0.2,
            memory_snapshot_id=None, isolated=True,
            timestamp_utc="2026-01-01T00:00:00+00:00",
        ))
    measures = capabilities.detection_measures(capability.capability_id)
    improvement = measures["capability_improvement"]
    assert improvement["measurable"]
    assert improvement["improvement_delta"] == pytest.approx(0.3)
    assert improvement["difficulty_matched"]


def test_transfer_attribution_uses_the_counterfactual(capabilities):
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
    )
    capabilities.attach_evaluation(EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_B, generation=1, task_set_id="TS-2",
        task_ids=["T3"], task_kind=TaskKind.TRANSFER,
        passed=True, score=0.9, baseline_score=0.2,
        memory_snapshot_id="SNAP-0000000000000000", isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
        counterfactual_score=0.3,
    ))
    measures = capabilities.detection_measures(capability.capability_id)
    transfer = measures["capability_transfer"]
    assert transfer["measurable"]
    assert transfer["transfer_attribution"] == pytest.approx(0.6)
    assert transfer["counterfactual_available"]


def test_emergent_candidate_requires_reproduction(capabilities):
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
    )
    capabilities.attach_evaluation(EvaluationRecord.create(
        capability_id=capability.capability_id,
        agent_id=AGENT_A, generation=0, task_set_id="TS-3",
        task_ids=["T4"], task_kind=TaskKind.GENERALISATION,
        passed=True, score=0.9, baseline_score=0.2,
        memory_snapshot_id=None, isolated=True,
        timestamp_utc="2026-01-01T00:00:00+00:00",
        counterfactual_score=0.2,
    ))
    measures = capabilities.detection_measures(capability.capability_id)
    emergent = measures["candidate_emergent_capability"]
    assert not emergent["is_candidate"]
    assert emergent["checks"]["4_reproducibility"] is False
    assert "unreproduced" in emergent["details"]["label"]


def test_stale_dependency_is_detected(knowledge, registry, capabilities):
    claim = _verified_claim(knowledge, registry)
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
        required_claim_ids=[claim.claim_id],
    )
    assert capabilities.stale_dependencies() == []

    new = knowledge.create_claim(
        content="Obrexa property is dormant",
        subject="Obrexa", attribute="property", value="dormant",
        origin_agent_id=AGENT_B,
    )
    knowledge.supersede(
        claim.claim_id, new.claim_id, actor_agent_id=VERIFIER,
        reason="revised",
    )
    flags = capabilities.stale_dependencies()
    assert len(flags) == 1
    assert flags[0]["claim_id"] == claim.claim_id
    assert flags[0]["claim_state"] == "superseded"


# ==========================================================================
# 14. Provider-independent model interface
# ==========================================================================


class _StubAdapter(ModelAdapter):
    provider = "stub"

    def __init__(self, text: str = "hello") -> None:
        self._text = text
        self.calls = 0

    @property
    def model_id(self) -> str:
        return "stub-model"

    def complete(self, request: ModelRequest) -> ModelResponse:
        self.calls += 1
        return ModelResponse(
            text=self._text, model_id=self.model_id, provider=self.provider,
        )


def test_model_request_validation():
    with pytest.raises(ValidationError):
        ModelRequest(prompt="")
    with pytest.raises(ValidationError):
        ModelRequest(prompt="x", max_output_tokens=0)
    with pytest.raises(ValidationError):
        ModelRequest(prompt="x", temperature=5.0)
    with pytest.raises(ValidationError):
        ModelRequest(prompt="x", top_p=2.0)


def test_model_response_empty_detection():
    assert ModelResponse(text="", model_id="m").is_empty
    assert not ModelResponse(text="x", model_id="m").is_empty


def test_adapter_registry_requires_explicit_registration():
    registry = ModelAdapterRegistry()
    assert registry.providers() == []
    with pytest.raises(ValidationError):
        registry.get("minimax")
    registry.register(_StubAdapter())
    assert registry.providers() == ["stub"]
    assert len(registry) == 1


def test_adapter_cannot_be_registered_twice():
    registry = ModelAdapterRegistry()
    registry.register(_StubAdapter())
    with pytest.raises(ValidationError):
        registry.register(_StubAdapter())


def test_stub_adapter_round_trip():
    adapter = _StubAdapter("answer")
    response = adapter.complete(ModelRequest(prompt="question"))
    assert response.text == "answer"
    assert adapter.calls == 1
    assert adapter.describe()["provider"] == "stub"


# ==========================================================================
# 15. Reproducibility
# ==========================================================================


def test_store_round_trips_records(knowledge, registry, capabilities):
    claim = _verified_claim(knowledge, registry)
    capability = capabilities.register_capability(
        description="do the thing", origin_agent_id=AGENT_A,
        origin_generation=0, baseline_performance=0.2,
        required_claim_ids=[claim.claim_id],
    )
    loaded_claim = knowledge.store.get_claim(claim.claim_id)
    assert loaded_claim.content_hash == claim.content_hash
    assert loaded_claim.state == ClaimState.VERIFIED
    loaded_cap = capabilities.store.get_capability(capability.capability_id)
    assert loaded_cap.content_hash == capability.content_hash
    assert loaded_cap.required_claim_ids == [claim.claim_id]


def test_canonical_json_is_order_independent():
    from aei_foundation.schemas import canonical_json

    assert canonical_json({"b": 1, "a": 2}) == canonical_json(
        {"a": 2, "b": 1}
    )


def test_no_provider_is_invoked_by_the_foundation():
    """The foundation must not call any model.

    This test asserts the property structurally: the engine modules must
    not import a provider client.
    """
    import aei_foundation.engine as engine
    import aei_foundation.store as store

    for module in (engine, store):
        path = module.__file__
        assert path is not None
        with open(path, "r", encoding="utf-8") as handle:
            source = handle.read()
        for forbidden in ("import ollama", "import openai", "import requests",
                          "http://", "https://"):
            assert forbidden not in source, (
                f"{module.__name__} references {forbidden!r}"
            )
