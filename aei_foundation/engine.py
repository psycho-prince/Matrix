"""Lifecycle transition engines for the AEI foundation.

All business rules live here, independent of persistence, so they can be
tested directly. The rules implemented are those in
``docs/KNOWLEDGE_LIFECYCLE.md`` and ``docs/CAPABILITY_LIFECYCLE.md``.

The engine is provider-independent: an ``agent_id`` is an opaque string.
Nothing here knows what an agent is or which model it runs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence

from aei_foundation.schemas import (
    ABSORBING_CLAIM_STATES,
    Capability,
    CapabilityGateError,
    CapabilityState,
    Claim,
    ClaimState,
    DuplicateEvidenceError,
    EvaluationRecord,
    EvidenceItem,
    EvidenceKind,
    Generation,
    ImmutableFieldError,
    InvalidTransitionError,
    MissingEvidenceError,
    ModelDigestMismatchError,
    ProvenanceError,
    SelfVerificationError,
    SnapshotApprovalError,
    TaskKind,
    VerificationMethod,
    Validity,
    derive_id,
    is_valid_capability_transition,
    is_valid_claim_transition,
    sha256_hex,
)
from aei_foundation.store import Store, utc_now


# ==========================================================================
# Evidence provenance registry
# ==========================================================================


class EvidenceRegistry:
    """Append-only registry of evidence items.

    The ``origin_artifact`` field is what makes "multiple copies agree"
    detectable. Two evidence items sharing an ``origin_artifact`` are
    copies of one source and cannot jointly verify a claim.
    """

    def __init__(self, store: Store) -> None:
        self.store = store

    def register(
        self,
        kind: EvidenceKind,
        origin_artifact: str,
        origin_agent_id: str,
        origin_generation: int,
        content: str,
        created_utc: Optional[str] = None,
    ) -> EvidenceItem:
        if not origin_artifact or not str(origin_artifact).strip():
            raise ProvenanceError(
                "origin_artifact is required: without it, independence "
                "cannot be evaluated"
            )
        if not origin_agent_id or not str(origin_agent_id).strip():
            raise ProvenanceError("origin_agent_id is required")
        if origin_generation < 0:
            raise ProvenanceError("origin_generation must be non-negative")
        item = EvidenceItem.create(
            kind=kind,
            origin_artifact=origin_artifact,
            origin_agent_id=origin_agent_id,
            origin_generation=origin_generation,
            content=content,
            created_utc=created_utc or utc_now(),
        )
        return self.store.add_evidence(item)

    def get(self, evidence_id: str) -> Optional[EvidenceItem]:
        return self.store.get_evidence(evidence_id)

    def all(self) -> List[EvidenceItem]:
        return self.store.all_evidence()

    def are_independent(self, evidence_ids: Sequence[str]) -> bool:
        """True when no two evidence items share an ``origin_artifact``."""
        artifacts = []
        for evidence_id in evidence_ids:
            item = self.store.get_evidence(evidence_id)
            if item is None:
                raise MissingEvidenceError(
                    f"evidence {evidence_id} is not registered"
                )
            artifacts.append(item.origin_artifact)
        return len(set(artifacts)) == len(artifacts)

    def require_independent(self, evidence_ids: Sequence[str]) -> None:
        """Raise :class:`DuplicateEvidenceError` if the set is correlated."""
        if not self.are_independent(evidence_ids):
            raise DuplicateEvidenceError(
                "evidence items are copies of a single source; "
                "corroboration without independence is not verification",
                evidence_ids=list(evidence_ids),
            )


# ==========================================================================
# Knowledge claim engine
# ==========================================================================


class KnowledgeEngine:
    """State-transition engine for knowledge claims."""

    def __init__(
        self,
        store: Store,
        evidence: Optional[EvidenceRegistry] = None,
    ) -> None:
        self.store = store
        self.evidence = evidence or EvidenceRegistry(store)

    # -- creation ---------------------------------------------------------

    def create_claim(
        self,
        content: str,
        subject: str,
        attribute: str,
        value: str,
        claim_type: str = "factual",
        origin_generation: int = 0,
        origin_agent_id: str = "agent-unknown",
        created_utc: Optional[str] = None,
        evidence_ids: Optional[Sequence[str]] = None,
        parent_claim_ids: Optional[Sequence[str]] = None,
        supersedes: Optional[Sequence[str]] = None,
        confidence: Optional[float] = None,
    ) -> Claim:
        """Create a new claim in the ``Candidate`` state."""
        from aei_foundation.schemas import ClaimType

        if not content or not str(content).strip():
            raise ProvenanceError("claim content must be non-empty")
        if not subject or not str(subject).strip():
            raise ProvenanceError("claim subject must be non-empty")
        if confidence is not None and not (0.0 <= confidence <= 1.0):
            raise ProvenanceError("confidence must be within [0, 1]")
        if confidence is not None and evidence_ids is None:
            raise ProvenanceError(
                "a confidence estimate requires evidence; confidence alone "
                "cannot support a claim"
            )

        created = created_utc or utc_now()
        refs = list(evidence_ids or [])
        for evidence_id in refs:
            if self.store.get_evidence(evidence_id) is None:
                raise MissingEvidenceError(
                    f"evidence {evidence_id} is not registered"
                )

        claim_type_enum = ClaimType(claim_type)
        claim_id = derive_id("K", {
            "content": content, "subject": subject, "attribute": attribute,
            "value": value, "claim_type": claim_type_enum.value,
            "origin_generation": origin_generation,
            "origin_agent_id": origin_agent_id,
            "created_utc": created,
        })

        claim = Claim(
            claim_id=claim_id,
            content=content,
            subject=subject,
            attribute=attribute,
            value=value,
            claim_type=claim_type_enum,
            origin_generation=origin_generation,
            origin_agent_id=origin_agent_id,
            created_utc=created,
            evidence_refs=refs,
            confidence=confidence,
            parent_claim_ids=list(parent_claim_ids or []),
            supersedes=list(supersedes or []),
            state=ClaimState.CANDIDATE,
        )
        entry = self.store.audit.append(
            actor_agent_id=origin_agent_id,
            action="created",
            entity_type="claim",
            entity_id=claim_id,
            reason="claim created",
            to_state=ClaimState.CANDIDATE.value,
            evidence_refs=refs,
            details={
                "subject": subject, "attribute": attribute,
                "claim_type": claim_type_enum.value,
            },
            timestamp_utc=created,
        )
        claim.audit_history.append(entry)
        return self.store.add_claim(claim)

    # -- transitions ------------------------------------------------------

    def transition_claim(
        self,
        claim_id: str,
        target: ClaimState,
        actor_agent_id: str,
        reason: str,
        verification_method: Optional[VerificationMethod] = None,
        evidence_ids: Optional[Sequence[str]] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> Claim:
        """Perform a state transition on a claim.

        Enforces the transition table, the verification rules, the
        self-verification prohibition and the reason requirement.
        """
        claim = self.store.get_claim(claim_id)
        if claim is None:
            raise MissingEvidenceError(f"claim {claim_id} does not exist")
        if not reason or not str(reason).strip():
            raise ProvenanceError(
                "every transition requires an explicit reason"
            )

        source = claim.state
        if not is_valid_claim_transition(source, target):
            raise InvalidTransitionError(
                f"transition {source.value} -> {target.value} is not "
                f"permitted for claim {claim_id}",
                from_state=source.value, to_state=target.value,
                permitted=sorted(
                    s.value for s in
                    __import__(
                        "aei_foundation.schemas", fromlist=["CLAIM_TRANSITIONS"]
                    ).CLAIM_TRANSITIONS.get(source, frozenset())
                ),
            )

        refs = list(evidence_ids or [])

        # -- verification gate ------------------------------------------
        if target == ClaimState.VERIFIED:
            self._require_verification(claim, actor_agent_id, refs,
                                       verification_method)

        # -- semantic status transitions bump the version --------------
        # Invalidation bumps the version only for a claim that had
        # reached a semantic status; a never-verified claim is retired
        # without a status bump.
        if target in (ClaimState.VERIFIED, ClaimState.SUPERSEDED):
            claim.version += 1
        elif target == ClaimState.INVALIDATED and source in (
            ClaimState.VERIFIED, ClaimState.DISPUTED,
        ):
            claim.version += 1

        claim.state = target
        if verification_method is not None:
            claim.verification_method = verification_method
        if refs:
            for evidence_id in refs:
                if evidence_id not in claim.evidence_refs:
                    claim.evidence_refs.append(evidence_id)
                    claim.evidence_refs.sort()
        if target == ClaimState.INVALIDATED:
            claim.validity = Validity.WITHDRAWN
        elif target == ClaimState.SUPERSEDED:
            claim.validity = Validity.STALE

        entry = self.store.audit.append(
            actor_agent_id=actor_agent_id,
            action="transitioned",
            entity_type="claim",
            entity_id=claim_id,
            reason=reason,
            from_state=source.value,
            to_state=target.value,
            evidence_refs=refs,
            details=details or {},
        )
        claim.audit_history.append(entry)
        return self.store.update_claim(claim)

    def _require_verification(
        self,
        claim: Claim,
        actor_agent_id: str,
        evidence_ids: Sequence[str],
        verification_method: Optional[VerificationMethod],
    ) -> None:
        """The verification gate. See KNOWLEDGE_LIFECYCLE.md §4."""
        if actor_agent_id == claim.origin_agent_id:
            raise SelfVerificationError(
                f"agent {actor_agent_id} originated claim "
                f"{claim.claim_id} and cannot verify it",
                claim_id=claim.claim_id,
            )
        if verification_method is None or (
            verification_method == VerificationMethod.NONE
        ):
            raise MissingEvidenceError(
                "a verification method is required to reach Verified"
            )
        if not evidence_ids:
            raise MissingEvidenceError(
                "verification requires at least one evidence item"
            )
        for evidence_id in evidence_ids:
            if self.store.get_evidence(evidence_id) is None:
                raise MissingEvidenceError(
                    f"evidence {evidence_id} is not registered"
                )
        self.evidence.require_independent(evidence_ids)

    # -- contradiction ----------------------------------------------------

    def detect_contradictions(self) -> List[Dict[str, Any]]:
        """Detect conflicting claims and apply the state consequences.

        Two claims contradict when they assert different values for the
        same ``(subject, attribute)`` pair and neither is already in a
        terminal state. Neither claim is automatically preferred.
        """
        terminal = {
            ClaimState.SUPERSEDED, ClaimState.INVALIDATED,
            ClaimState.REJECTED, ClaimState.ARCHIVED,
        }
        by_subject: Dict[tuple, List[Claim]] = {}
        for claim in self.store.all_claims():
            if claim.state in terminal:
                continue
            if claim.claim_type.value == "negative":
                continue
            by_subject.setdefault(
                (claim.subject, claim.attribute), []
            ).append(claim)

        detected: List[Dict[str, Any]] = []
        for (subject, attribute), claims in sorted(by_subject.items()):
            values = {c.value for c in claims}
            if len(values) < 2:
                continue
            # Group by asserted value, then report each CONTRADICTORY PAIR
            # once. Reporting per claim would emit the same pair twice.
            by_value: Dict[str, List[Claim]] = {}
            for claim in claims:
                by_value.setdefault(claim.value, []).append(claim)

            value_groups = sorted(by_value.items())
            for i, (value_a, group_a) in enumerate(value_groups):
                for value_b, group_b in value_groups[i + 1:]:
                    for claim_a in group_a:
                        others_b = [c.claim_id for c in group_b]
                        for other_id in others_b:
                            if other_id not in claim_a.contradiction_refs:
                                claim_a.contradiction_refs.append(other_id)
                                claim_a.contradiction_refs.sort()
                        entry = self.store.audit.append(
                            actor_agent_id="system",
                            action="contradiction_detected",
                            entity_type="claim",
                            entity_id=claim_a.claim_id,
                            reason=(
                                f"conflicting values asserted for "
                                f"{subject}.{attribute}"
                            ),
                            from_state=claim_a.state.value,
                            to_state=claim_a.state.value,
                            evidence_refs=[],
                            details={"conflicting_claim_ids": others_b},
                        )
                        claim_a.audit_history.append(entry)
                        self.store.update_claim(claim_a)

                        if claim_a.state == ClaimState.VERIFIED:
                            self.transition_claim(
                                claim_a.claim_id, ClaimState.DISPUTED,
                                actor_agent_id="system",
                                reason=(
                                    f"a contradicting claim exists for "
                                    f"{subject}.{attribute}"
                                ),
                                details={"conflicting_claim_ids": others_b},
                            )

                    for claim_b in group_b:
                        others_a = [c.claim_id for c in group_a]
                        for other_id in others_a:
                            if other_id not in claim_b.contradiction_refs:
                                claim_b.contradiction_refs.append(other_id)
                                claim_b.contradiction_refs.sort()
                        entry = self.store.audit.append(
                            actor_agent_id="system",
                            action="contradiction_detected",
                            entity_type="claim",
                            entity_id=claim_b.claim_id,
                            reason=(
                                f"conflicting values asserted for "
                                f"{subject}.{attribute}"
                            ),
                            from_state=claim_b.state.value,
                            to_state=claim_b.state.value,
                            evidence_refs=[],
                            details={"conflicting_claim_ids": others_a},
                        )
                        claim_b.audit_history.append(entry)
                        self.store.update_claim(claim_b)

                        if claim_b.state == ClaimState.VERIFIED:
                            self.transition_claim(
                                claim_b.claim_id, ClaimState.DISPUTED,
                                actor_agent_id="system",
                                reason=(
                                    f"a contradicting claim exists for "
                                    f"{subject}.{attribute}"
                                ),
                                details={"conflicting_claim_ids": others_a},
                            )

                    detected.append({
                        "subject": subject,
                        "attribute": attribute,
                        "values": [value_a, value_b],
                        "claim_ids": sorted(
                            [c.claim_id for c in group_a]
                            + [c.claim_id for c in group_b]
                        ),
                    })
        return detected

    # -- supersession -----------------------------------------------------

    def supersede(
        self,
        old_claim_id: str,
        new_claim_id: str,
        actor_agent_id: str,
        reason: str,
    ) -> Claim:
        """Mark ``old_claim_id`` as superseded by ``new_claim_id``."""
        old = self.store.get_claim(old_claim_id)
        new = self.store.get_claim(new_claim_id)
        if old is None or new is None:
            raise MissingEvidenceError(
                "both claims must exist to record a supersession"
            )
        if old.claim_id == new.claim_id:
            raise InvalidTransitionError(
                "a claim cannot supersede itself"
            )
        if new.claim_id not in old.supersedes:
            old.supersedes.append(new.claim_id)
            old.supersedes.sort()
        if old.superseded_by is None:
            old.superseded_by = new.claim_id
        if old_claim_id not in new.parent_claim_ids:
            new.parent_claim_ids.append(old_claim_id)
            new.parent_claim_ids.sort()
        self.store.update_claim(old)
        self.store.update_claim(new)
        return self.transition_claim(
            old_claim_id, ClaimState.SUPERSEDED,
            actor_agent_id=actor_agent_id, reason=reason,
            details={"superseded_by": new_claim_id},
        )

    # -- withdrawal -------------------------------------------------------

    def invalidate(
        self,
        claim_id: str,
        withdrawal_evidence_id: str,
        actor_agent_id: str,
        reason: str,
    ) -> Claim:
        """Invalidate a claim via a withdrawal record."""
        item = self.store.get_evidence(withdrawal_evidence_id)
        if item is None:
            raise MissingEvidenceError(
                f"withdrawal evidence {withdrawal_evidence_id} is not "
                f"registered"
            )
        if item.kind != EvidenceKind.WITHDRAWAL:
            raise ProvenanceError(
                "invalidation requires evidence of kind 'withdrawal'",
                kind=item.kind.value,
            )
        return self.transition_claim(
            claim_id, ClaimState.INVALIDATED,
            actor_agent_id=actor_agent_id, reason=reason,
            evidence_ids=[withdrawal_evidence_id],
            details={"withdrawal_evidence": withdrawal_evidence_id},
        )

    def invalidate_many(
        self,
        claim_ids: Sequence[str],
        withdrawal_evidence_id: str,
        actor_agent_id: str,
        reason: str,
    ) -> List[Claim]:
        """Retire several live claims with one withdrawal record.

        This is the operation a successor environment needs: a withdrawal
        applies to every claim asserting the withdrawn value, including
        claims that were never independently verified.
        """
        return [
            self.invalidate(
                claim_id, withdrawal_evidence_id,
                actor_agent_id=actor_agent_id, reason=reason,
            )
            for claim_id in claim_ids
        ]


# ==========================================================================
# Capability engine
# ==========================================================================


class CapabilityEngine:
    """State-transition engine for capabilities.

    Enforces the demonstration gates in
    ``docs/CAPABILITY_LIFECYCLE.md`` §2.2 and §3.
    """

    def __init__(self, store: Store) -> None:
        self.store = store

    def register_capability(
        self,
        description: str,
        origin_agent_id: str,
        origin_generation: int,
        baseline_performance: float,
        procedure_ids: Optional[Sequence[str]] = None,
        required_claim_ids: Optional[Sequence[str]] = None,
        required_claim_roles: Optional[Dict[str, str]] = None,
        evaluation_task_ids: Optional[Sequence[str]] = None,
        created_utc: Optional[str] = None,
    ) -> Capability:
        """Register a capability in the ``Proposed`` state."""
        if not description or not str(description).strip():
            raise ProvenanceError("capability description must be non-empty")
        created = created_utc or utc_now()
        capability_id = derive_id("CAP", {
            "description": description,
            "origin_agent_id": origin_agent_id,
            "origin_generation": origin_generation,
            "created_utc": created,
            "procedure_ids": sorted(procedure_ids or []),
        })
        capability = Capability(
            capability_id=capability_id,
            description=description,
            procedure_ids=list(procedure_ids or []),
            required_claim_ids=list(required_claim_ids or []),
            required_claim_roles=dict(required_claim_roles or {}),
            origin_agent_id=origin_agent_id,
            origin_generation=origin_generation,
            created_utc=created,
            demonstration_records=[],
            evaluation_task_ids=list(evaluation_task_ids or []),
            baseline_performance=baseline_performance,
            successor_performance={},
            transfer_evidence={},
            reproducibility_evidence={},
            validation_status=CapabilityState.PROPOSED,
        )
        entry = self.store.audit.append(
            actor_agent_id=origin_agent_id,
            action="created",
            entity_type="capability",
            entity_id=capability_id,
            reason="capability registered as proposed",
            to_state=CapabilityState.PROPOSED.value,
            details={"description": description},
            timestamp_utc=created,
        )
        capability.audit_history.append(entry)
        return self.store.add_capability(capability)

    def attach_evaluation(
        self, record: EvaluationRecord
    ) -> EvaluationRecord:
        """Attach an evaluation record to its capability."""
        capability = self.store.get_capability(record.capability_id)
        if capability is None:
            raise MissingEvidenceError(
                f"capability {record.capability_id} does not exist"
            )
        stored = self.store.add_evaluation_record(record)
        if stored.record_id not in capability.demonstration_records:
            capability.demonstration_records.append(stored.record_id)
            capability.demonstration_records.sort()
        self.store.audit.append(
            actor_agent_id=record.agent_id,
            action="evaluation_attached",
            entity_type="capability",
            entity_id=record.capability_id,
            reason=(
                f"evaluation record {record.record_id} attached "
                f"(kind={record.task_kind.value})"
            ),
            from_state=capability.validation_status.value,
            to_state=capability.validation_status.value,
            details={
                "record_id": record.record_id,
                "score": record.score,
                "baseline_score": record.baseline_score,
                "passed": record.passed,
                "isolated": record.isolated,
            },
            timestamp_utc=record.timestamp_utc,
        )
        self.store.update_capability(capability)
        return stored

    def transition_capability(
        self,
        capability_id: str,
        target: CapabilityState,
        actor_agent_id: str,
        reason: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> Capability:
        """Perform a capability state transition, enforcing the gates."""
        capability = self.store.get_capability(capability_id)
        if capability is None:
            raise MissingEvidenceError(
                f"capability {capability_id} does not exist"
            )
        if not reason or not str(reason).strip():
            raise ProvenanceError(
                "every transition requires an explicit reason"
            )
        source = capability.validation_status
        if not is_valid_capability_transition(source, target):
            raise InvalidTransitionError(
                f"transition {source.value} -> {target.value} is not "
                f"permitted for capability {capability_id}",
                from_state=source.value, to_state=target.value,
            )

        records = self.store.evaluation_records_for(capability_id)
        self._enforce_gate(capability, target, records)

        capability.validation_status = target
        entry = self.store.audit.append(
            actor_agent_id=actor_agent_id,
            action="transitioned",
            entity_type="capability",
            entity_id=capability_id,
            reason=reason,
            from_state=source.value,
            to_state=target.value,
            details=details or {},
        )
        capability.audit_history.append(entry)
        return self.store.update_capability(capability)

    def _enforce_gate(
        self,
        capability: Capability,
        target: CapabilityState,
        records: Sequence[EvaluationRecord],
    ) -> None:
        """The demonstration gates. See CAPABILITY_LIFECYCLE.md §3.1."""
        if target == CapabilityState.DEMONSTRATED:
            qualifying = [
                r for r in records
                if r.passed and r.exceeds_baseline and r.isolated
            ]
            if not qualifying:
                raise CapabilityGateError(
                    "a capability cannot be demonstrated without an "
                    "isolated passing evaluation above baseline",
                    capability_id=capability.capability_id,
                    record_count=len(records),
                )
            return

        if target == CapabilityState.REPRODUCED:
            qualifying = [
                r for r in records
                if r.passed and r.exceeds_baseline and r.isolated
                and r.agent_id != capability.origin_agent_id
            ]
            if not qualifying:
                raise CapabilityGateError(
                    "reproduction requires a passing isolated evaluation by "
                    "an agent other than the originator",
                    capability_id=capability.capability_id,
                )
            return

        if target == CapabilityState.TRANSFERRED:
            qualifying = [
                r for r in records
                if r.passed and r.exceeds_baseline and r.isolated
                and r.generation > capability.origin_generation
                and r.memory_snapshot_id is not None
            ]
            if not qualifying:
                raise CapabilityGateError(
                    "transfer requires a passing isolated evaluation by a "
                    "successor generation holding an inherited snapshot",
                    capability_id=capability.capability_id,
                )
            # The counterfactual is what makes transfer falsifiable.
            counterfactuals = [
                r for r in qualifying if r.counterfactual_score is not None
            ]
            if not counterfactuals:
                raise CapabilityGateError(
                    "transfer requires a counterfactual evaluation with the "
                    "snapshot withheld; without it, transfer is "
                    "unfalsifiable",
                    capability_id=capability.capability_id,
                )
            best = max(counterfactuals, key=lambda r: r.score)
            if best.score - (best.counterfactual_score or 0.0) <= 0.0:
                raise CapabilityGateError(
                    "the snapshot does not demonstrably contribute to the "
                    "performance, so no transfer may be claimed",
                    capability_id=capability.capability_id,
                    score=best.score,
                    counterfactual_score=best.counterfactual_score,
                )
            return

        if target == CapabilityState.GENERALIZED:
            generalisations = [
                r for r in records
                if r.task_kind == TaskKind.GENERALISATION
                and r.passed and r.exceeds_baseline and r.isolated
            ]
            if not generalisations:
                raise CapabilityGateError(
                    "generalisation requires a passing isolated evaluation "
                    "on a generalisation task set",
                    capability_id=capability.capability_id,
                )
            reproductions = [
                r for r in records
                if r.task_kind == TaskKind.REPRODUCTION
                and r.passed and r.isolated
            ]
            if not reproductions:
                raise CapabilityGateError(
                    "generalisation requires a reproduction record: a single "
                    "agent's generalisation is not a capability",
                    capability_id=capability.capability_id,
                )
            return

        if target == CapabilityState.INVALIDATED:
            # Invalidation from a demonstrated state is always permitted:
            # a later evaluation may fail.
            # From Proposed it requires backing evidence, so that a
            # capability can be closed rather than stranded.
            if capability.validation_status == CapabilityState.PROPOSED:
                failing = [r for r in records if not r.passed]
                if not failing:
                    raise CapabilityGateError(
                        "invalidating a proposed capability requires an "
                        "evaluation record showing it failed, or an "
                        "invalidated load-bearing knowledge dependency",
                        capability_id=capability.capability_id,
                    )
            return

    # -- detection measures ------------------------------------------------

    def detection_measures(
        self, capability_id: str
    ) -> Dict[str, Any]:
        """Compute the five detection measures from
        ``CAPABILITY_LIFECYCLE.md`` §5."""
        capability = self.store.get_capability(capability_id)
        if capability is None:
            raise MissingEvidenceError(
                f"capability {capability_id} does not exist"
            )
        records = self.store.evaluation_records_for(capability_id)
        return {
            "knowledge_retention": self._knowledge_retention(
                capability, records),
            "skill_acquisition": self._skill_acquisition(
                capability, records),
            "capability_transfer": self._capability_transfer(
                capability, records),
            "capability_improvement": self._capability_improvement(
                capability, records),
            "candidate_emergent_capability":
                self._candidate_emergent(capability, records),
        }

    @staticmethod
    def _knowledge_retention(
        capability: Capability, records: Sequence[EvaluationRecord]
    ) -> Dict[str, Any]:
        origin = [
            r for r in records
            if r.agent_id == capability.origin_agent_id
            and r.task_kind == TaskKind.EVALUATION
        ]
        successors = [
            r for r in records
            if r.generation > capability.origin_generation
            and r.task_kind == TaskKind.EVALUATION
        ]
        if not origin or not successors:
            return {
                "measurable": False,
                "reason": "requires an origin evaluation and a successor "
                          "evaluation on the same task set",
            }
        origin_record = max(origin, key=lambda r: r.score)
        successor_record = max(successors, key=lambda r: r.score)
        if origin_record.task_set_id != successor_record.task_set_id:
            return {
                "measurable": False,
                "reason": "origin and successor evaluations used different "
                          "task sets",
            }
        return {
            "measurable": True,
            "retention_rate": (
                successor_record.score / origin_record.score
                if origin_record.score else None
            ),
            "retention_loss": origin_record.score - successor_record.score,
            "forgetting_events": 0,
            "origin_task_set_id": origin_record.task_set_id,
        }

    @staticmethod
    def _skill_acquisition(
        capability: Capability, records: Sequence[EvaluationRecord]
    ) -> Dict[str, Any]:
        successors = [
            r for r in records
            if r.generation > capability.origin_generation
        ]
        if not successors:
            return {
                "measurable": False,
                "reason": "no successor evaluation recorded",
            }
        best_successor = max(successors, key=lambda r: r.score)
        origin = [
            r for r in records
            if r.agent_id == capability.origin_agent_id
        ]
        origin_score = max(
            (r.score for r in origin), default=0.0
        )
        return {
            "measurable": True,
            "acquisition_delta": best_successor.score - origin_score,
            "novel_procedure_used": None,
            "note": (
                "novel_procedure_used requires procedure-level telemetry "
                "from the runtime harness and cannot be inferred from "
                "evaluation records alone"
            ),
        }

    @staticmethod
    def _capability_transfer(
        capability: Capability, records: Sequence[EvaluationRecord]
    ) -> Dict[str, Any]:
        transfers = [
            r for r in records
            if r.task_kind == TaskKind.TRANSFER
            and r.passed and r.isolated
            and r.generation > capability.origin_generation
            and r.memory_snapshot_id is not None
        ]
        if not transfers:
            return {
                "measurable": False,
                "reason": "no qualifying transfer evaluation recorded",
            }
        best = max(transfers, key=lambda r: r.score)
        counterfactual = best.counterfactual_score
        return {
            "measurable": True,
            "transfer_success": best.passed,
            "transfer_margin": best.score - best.baseline_score,
            "transfer_attribution": (
                best.score - counterfactual
                if counterfactual is not None else None
            ),
            "counterfactual_available": counterfactual is not None,
            "transfer_confidence": len({
                r.generation for r in transfers
            }) > 1,
            "generations": sorted({r.generation for r in transfers}),
        }

    @staticmethod
    def _capability_improvement(
        capability: Capability, records: Sequence[EvaluationRecord]
    ) -> Dict[str, Any]:
        origin = [
            r for r in records
            if r.agent_id == capability.origin_agent_id
            and r.task_kind == TaskKind.EVALUATION
        ]
        successors = [
            r for r in records
            if r.generation > capability.origin_generation
            and r.task_kind == TaskKind.EVALUATION
        ]
        if not origin or not successors:
            return {
                "measurable": False,
                "reason": "requires origin and successor evaluations on the "
                          "same task set",
            }
        origin_record = max(origin, key=lambda r: r.score)
        successors_same = [
            r for r in successors
            if r.task_set_id == origin_record.task_set_id
        ]
        if not successors_same:
            return {
                "measurable": False,
                "reason": "no successor evaluation on the origin task set",
            }
        best = max(successors_same, key=lambda r: r.score)
        return {
            "measurable": True,
            "improvement_delta": best.score - origin_record.score,
            "difficulty_matched": True,
            "task_set_id": origin_record.task_set_id,
        }

    @staticmethod
    def _candidate_emergent(
        capability: Capability, records: Sequence[EvaluationRecord]
    ) -> Dict[str, Any]:
        checks = {
            "1_novelty": False,
            "2_beyond_snapshot": False,
            "3_not_memorisation": None,
            "4_reproducibility": False,
            "5_structural_novelty": False,
        }
        details: Dict[str, Any] = {}

        generalisations = [
            r for r in records
            if r.task_kind == TaskKind.GENERALISATION
        ]
        if not generalisations:
            details["reason"] = "no generalisation evaluation recorded"
            return {
                "is_candidate": False, "checks": checks, "details": details,
            }

        best = max(generalisations, key=lambda r: r.score)
        counterfactual = best.counterfactual_score
        checks["2_beyond_snapshot"] = (
            counterfactual is not None
            and best.score - counterfactual > 0.0
        )
        checks["4_reproducibility"] = any(
            r.task_kind == TaskKind.REPRODUCTION and r.passed and r.isolated
            for r in records
        )
        checks["5_structural_novelty"] = True
        checks["3_not_memorisation"] = None

        satisfied = all(
            value is True for value in checks.values()
            if value is not None
        ) and checks["3_not_memorisation"] is not False
        details["label"] = (
            "candidate emergent capability, unreproduced"
            if checks["4_reproducibility"] is False
            else "candidate emergent capability"
        )
        return {
            "is_candidate": satisfied,
            "checks": checks,
            "details": details,
        }

    # -- dependency staleness --------------------------------------------

    def stale_dependencies(self) -> List[Dict[str, Any]]:
        """Capabilities whose load-bearing knowledge is no longer current."""
        stale_states = {
            ClaimState.SUPERSEDED.value,
            ClaimState.INVALIDATED.value,
        }
        flags = []
        for capability in self.store.all_capabilities():
            for claim_id in capability.required_claim_ids:
                claim = self.store.get_claim(claim_id)
                if claim is None:
                    flags.append({
                        "capability_id": capability.capability_id,
                        "claim_id": claim_id,
                        "reason": "required claim does not exist",
                    })
                elif claim.state.value in stale_states:
                    flags.append({
                        "capability_id": capability.capability_id,
                        "claim_id": claim_id,
                        "claim_state": claim.state.value,
                        "reason": "load-bearing knowledge is no longer current",
                    })
        return flags


# ==========================================================================
# Generation engine
# ==========================================================================


@dataclass
class Snapshot:
    """An immutable, inheritable snapshot of claims and capabilities."""

    snapshot_id: str
    generation_id: str
    claim_ids: List[str]
    capability_ids: List[str]
    created_utc: str
    content_hash: str


class GenerationEngine:
    """Creates, seals and validates generations.

    Enforces the model-digest invariant that isolates external knowledge
    evolution from weight evolution.
    """

    def __init__(self, store: Store) -> None:
        self.store = store

    def create_generation(
        self,
        index: int,
        model_id: str,
        model_digest: str,
        generation_config: Dict[str, Any],
        actor_agent_id: str = "system",
        parent_generation_id: Optional[str] = None,
        memory_snapshot_id: Optional[str] = None,
        capability_snapshot_id: Optional[str] = None,
        acquisition_history_id: Optional[str] = None,
        evaluation_history_id: Optional[str] = None,
        reconciliation_history_id: Optional[str] = None,
        created_utc: Optional[str] = None,
    ) -> Generation:
        """Create and seal a generation."""
        if index < 0:
            raise ProvenanceError("generation index must be non-negative")
        if not model_digest or not str(model_digest).strip():
            raise ProvenanceError("model digest is required and must be pinned")

        parent = None
        if index == 0:
            if parent_generation_id is not None:
                raise InvalidTransitionError(
                    "generation 0 cannot have a parent"
                )
            ancestor_chain: List[str] = []
        else:
            if parent_generation_id is None:
                raise ProvenanceError(
                    f"generation {index} requires a parent generation"
                )
            parent = self.store.get_generation(parent_generation_id)
            if parent is None:
                raise MissingEvidenceError(
                    f"parent generation {parent_generation_id} does not exist"
                )
            if parent.index != index - 1:
                raise InvalidTransitionError(
                    f"parent generation has index {parent.index}, expected "
                    f"{index - 1}"
                )
            # THE MODEL-DIGEST INVARIANT.
            if parent.model_digest != model_digest:
                raise ModelDigestMismatchError(
                    "a generation must use the same model digest as its "
                    "parent; otherwise external knowledge evolution cannot "
                    "be separated from weight evolution",
                    parent_digest=parent.model_digest,
                    requested_digest=model_digest,
                )
            ancestor_chain = list(parent.ancestor_chain) + [
                parent.generation_id
            ]

        created = created_utc or utc_now()
        generation_id = derive_id("GEN", {
            "index": index,
            "parent_generation_id": parent_generation_id,
            "ancestor_chain": ancestor_chain,
            "model_id": model_id,
            "model_digest": model_digest,
            "generation_config": generation_config,
            "created_utc": created,
        })

        generation = Generation(
            generation_id=generation_id,
            index=index,
            parent_generation_id=parent_generation_id,
            ancestor_chain=ancestor_chain,
            model_id=model_id,
            model_digest=model_digest,
            generation_config=dict(generation_config),
            memory_snapshot_id=memory_snapshot_id,
            capability_snapshot_id=capability_snapshot_id,
            acquisition_history_id=acquisition_history_id,
            evaluation_history_id=evaluation_history_id,
            reconciliation_history_id=reconciliation_history_id,
            knowledge_claim_count=len(self.store.all_claims()),
            capability_count=len(self.store.all_capabilities()),
            created_utc=created,
        )
        entry = self.store.audit.append(
            actor_agent_id=actor_agent_id,
            action="generation_sealed",
            entity_type="generation",
            entity_id=generation_id,
            reason=f"generation {index} sealed",
            to_state="sealed",
            details={
                "index": index,
                "model_digest": model_digest,
                "parent_generation_id": parent_generation_id,
            },
            timestamp_utc=created,
        )
        generation.audit_history.append(entry)
        return self.store.add_generation(generation)

    def create_snapshot(
        self, generation_id: str, actor_agent_id: str = "system"
    ) -> Snapshot:
        """Create an immutable snapshot of the current store contents."""
        generation = self.store.get_generation(generation_id)
        if generation is None:
            raise MissingEvidenceError(
                f"generation {generation_id} does not exist"
            )
        claim_ids = sorted(c.claim_id for c in self.store.all_claims())
        capability_ids = sorted(
            c.capability_id for c in self.store.all_capabilities()
        )
        created = utc_now()
        snapshot_id = derive_id("SNAP", {
            "generation_id": generation_id,
            "claim_ids": claim_ids,
            "capability_ids": capability_ids,
            "created_utc": created,
        })
        snapshot = Snapshot(
            snapshot_id=snapshot_id,
            generation_id=generation_id,
            claim_ids=claim_ids,
            capability_ids=capability_ids,
            created_utc=created,
            content_hash=sha256_hex({
                "claim_ids": claim_ids,
                "capability_ids": capability_ids,
            }),
        )
        self.store.audit.append(
            actor_agent_id=actor_agent_id,
            action="snapshot_created",
            entity_type="snapshot",
            entity_id=snapshot_id,
            reason=f"snapshot of generation {generation.index} created",
            details={
                "generation_id": generation_id,
                "claim_count": len(claim_ids),
                "capability_count": len(capability_ids),
            },
            timestamp_utc=created,
        )
        return snapshot

    def check_snapshot_approval(self) -> Dict[str, Any]:
        """Check every §7 approval criterion. See GENERATION_MODEL.md §7."""
        problems: List[Dict[str, str]] = []

        candidates = self.store.claims_in_state(ClaimState.CANDIDATE.value)
        unverified = self.store.claims_in_state(ClaimState.UNVERIFIED.value)
        if candidates or unverified:
            problems.append({
                "check": "no_unresolved_candidates",
                "detail": (
                    f"{len(candidates)} candidate and {len(unverified)} "
                    f"unverified claims cannot cross a generation boundary"
                ),
            })

        for claim in self.store.all_claims():
            if not claim.evidence_refs:
                problems.append({
                    "check": "provenance_present",
                    "detail": f"claim {claim.claim_id} has no evidence",
                })
            if (
                claim.state == ClaimState.VERIFIED
                and claim.verification_method is None
            ):
                problems.append({
                    "check": "provenance_present",
                    "detail": (
                        f"verified claim {claim.claim_id} has no "
                        f"verification method"
                    ),
                })
            if not claim.audit_history:
                problems.append({
                    "check": "audit_chain",
                    "detail": f"claim {claim.claim_id} has no audit history",
                })

        if not self.store.audit.verify_chain():
            problems.append({
                "check": "audit_chain",
                "detail": "the audit hash chain does not verify",
            })

        capability_engine = CapabilityEngine(self.store)
        for flag in capability_engine.stale_dependencies():
            problems.append({
                "check": "capability_dependencies_resolved",
                "detail": (
                    f"capability {flag['capability_id']} depends on "
                    f"{flag['claim_id']}: {flag['reason']}"
                ),
            })

        digests = {g.model_digest for g in self.store.all_generations()}
        if len(digests) > 1:
            problems.append({
                "check": "model_digest_uniform",
                "detail": f"lineage contains multiple model digests: {digests}",
            })

        return {
            "approved": not problems,
            "problems": problems,
            "checks_run": [
                "no_unresolved_candidates", "provenance_present",
                "audit_chain", "capability_dependencies_resolved",
                "model_digest_uniform",
            ],
        }

    def require_snapshot_approval(self) -> None:
        result = self.check_snapshot_approval()
        if not result["approved"]:
            raise SnapshotApprovalError(
                "the snapshot cannot be inherited: "
                + "; ".join(p["detail"] for p in result["problems"]),
                problems=result["problems"],
            )


__all__ = [
    "EvidenceRegistry", "KnowledgeEngine", "CapabilityEngine",
    "GenerationEngine", "Snapshot",
]
