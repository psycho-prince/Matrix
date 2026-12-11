"""Typed schemas and error taxonomy for the AEI foundation.

Everything that enters the store is validated against an explicit schema
before it is written. The schemas are plain dataclasses with typed
fields; serialisation is explicit and canonical so that content hashes
are stable.

Error taxonomy
--------------

All engine failures raise a subclass of :class:`AEIError`. Each carries
a stable ``code`` so failures can be asserted in tests without matching
on message text.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, FrozenSet, List, Optional, Sequence, Tuple

# --------------------------------------------------------------------------
# Errors
# --------------------------------------------------------------------------


class AEIError(Exception):
    """Base class for every foundation error."""

    code = "aei_error"

    def __init__(self, message: str, **context: Any) -> None:
        super().__init__(message)
        self.message = message
        self.context = context


class ValidationError(AEIError):
    """A record failed schema validation."""

    code = "validation_error"


class ImmutableFieldError(AEIError):
    """An attempt was made to modify an immutable field."""

    code = "immutable_field"


class InvalidTransitionError(AEIError):
    """A state transition is not permitted."""

    code = "invalid_transition"


class SelfVerificationError(AEIError):
    """An agent attempted to verify its own claim."""

    code = "self_verification"


class DuplicateEvidenceError(AEIError):
    """Evidence items are copies of a single source, not independent."""

    code = "duplicate_evidence"


class MissingEvidenceError(AEIError):
    """A transition requires evidence that was not supplied."""

    code = "missing_evidence"


class ProvenanceError(AEIError):
    """A required provenance field was absent or invalid."""

    code = "provenance_error"


class DuplicateRecordError(AEIError):
    """A record with the same identity already exists."""

    code = "duplicate_record"


class IntegrityError(AEIError):
    """A hash chain or content hash did not verify."""

    code = "integrity_error"


class SnapshotApprovalError(AEIError):
    """A snapshot failed an approval check and cannot be inherited."""

    code = "snapshot_approval_failed"


class ModelDigestMismatchError(AEIError):
    """A generation's model digest differs from its lineage's."""

    code = "model_digest_mismatch"


class CapabilityGateError(AEIError):
    """A capability transition was attempted without the required
    evidence."""

    code = "capability_gate"


# --------------------------------------------------------------------------
# Canonical serialisation and hashing
# --------------------------------------------------------------------------


def canonical_json(payload: Any) -> str:
    """Canonical JSON: sorted keys, no insignificant whitespace, UTF-8.

    This is the single serialisation used for every content hash, so that
    two logically identical records always hash identically.
    """
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=_json_default,
    )


def _json_default(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (set, frozenset)):
        return sorted(value)
    if isinstance(value, tuple):
        return list(value)
    raise TypeError(f"not JSON serialisable: {type(value).__name__}")


def sha256_hex(payload: Any) -> str:
    """SHA-256 over the canonical JSON of ``payload``."""
    return hashlib.sha256(
        canonical_json(payload).encode("utf-8")
    ).hexdigest()


def short_hash(payload: Any, length: int = 16) -> str:
    return sha256_hex(payload)[:length]


# --------------------------------------------------------------------------
# Identifier validation
# --------------------------------------------------------------------------

# Identifiers must be OPAQUE. They may not contain content words. The
# pattern below permits only a short prefix plus a hex digest, which
# makes an answer-bearing identifier structurally impossible.
OPAQUE_ID_PATTERN = re.compile(r"^[A-Z]{1,4}-[0-9a-f]{8,64}$")

# Words that must never appear in an identifier. This is a defensive
# second line of defence; the pattern above already excludes them.
# GAL 2.2's v3 generator used identifiers like ``acq_Zorvium_dense_2``,
# which embedded answer words and leaked answers through the identifier.
FORBIDDEN_ID_TOKENS = frozenset({
    "answer", "correct", "value", "property", "dense", "molten", "dormant",
    "luminous", "resonant", "transparent", "weightless", "durable",
    "unknown", "true", "false",
})


def validate_opaque_id(identifier: str, kind: str = "id") -> str:
    """Validate that an identifier is opaque and well-formed.

    Raises :class:`ValidationError` if the identifier embeds content or
    is malformed.
    """
    if not isinstance(identifier, str) or not identifier:
        raise ValidationError(f"{kind} must be a non-empty string")
    if not OPAQUE_ID_PATTERN.match(identifier):
        raise ValidationError(
            f"{kind} {identifier!r} is not opaque; expected "
            f"{{PREFIX}}-{{hex digest}}",
            kind=kind,
        )
    lowered = identifier.lower()
    for token in FORBIDDEN_ID_TOKENS:
        if token in lowered:
            raise ValidationError(
                f"{kind} {identifier!r} embeds the forbidden token "
                f"{token!r}; identifiers must not carry content",
                kind=kind,
                token=token,
            )
    return identifier


def derive_id(prefix: str, payload: Any, length: int = 16) -> str:
    """Derive a deterministic opaque identifier from a payload."""
    prefix = prefix.upper()
    if not re.match(r"^[A-Z]{1,4}$", prefix):
        raise ValidationError(f"invalid id prefix {prefix!r}")
    digest = short_hash(payload, length)
    identifier = f"{prefix}-{digest}"
    validate_opaque_id(identifier, kind=f"{prefix} id")
    return identifier


# --------------------------------------------------------------------------
# Enums
# --------------------------------------------------------------------------


class ClaimState(str, Enum):
    CANDIDATE = "candidate"
    UNVERIFIED = "unverified"
    VERIFIED = "verified"
    DISPUTED = "disputed"
    SUPERSEDED = "superseded"
    INVALIDATED = "invalidated"
    REJECTED = "rejected"
    ARCHIVED = "archived"


class ClaimType(str, Enum):
    FACTUAL = "factual"
    RELATIONAL = "relational"
    PROCEDURAL = "procedural"
    NEGATIVE = "negative"


class Validity(str, Enum):
    CURRENT = "current"
    STALE = "stale"
    WITHDRAWN = "withdrawn"
    NEVER_VALID = "never_valid"


class VerificationMethod(str, Enum):
    INDEPENDENT_SOURCE = "independent_source"
    ADVERSARIAL_REVIEW = "adversarial_review"
    CROSS_GENERATION_CHECK = "cross_generation_check"
    REPLICATION = "replication"
    NONE = "none"


class EvidenceKind(str, Enum):
    OBSERVATION = "observation"
    SOURCE_CITATION = "source_citation"
    REFUTATION_ATTEMPT = "refutation_attempt"
    WITHDRAWAL = "withdrawal"
    DERIVATION = "derivation"


class CapabilityState(str, Enum):
    PROPOSED = "proposed"
    DEMONSTRATED = "demonstrated"
    REPRODUCED = "reproduced"
    TRANSFERRED = "transferred"
    GENERALIZED = "generalized"
    INVALIDATED = "invalidated"


class TaskKind(str, Enum):
    EVALUATION = "evaluation"
    TRANSFER = "transfer"
    GENERALISATION = "generalisation"
    REPRODUCTION = "reproduction"


# --------------------------------------------------------------------------
# Transition tables
# --------------------------------------------------------------------------

#: Valid knowledge-claim transitions. See KNOWLEDGE_LIFECYCLE.md §3.1.
CLAIM_TRANSITIONS: Dict[ClaimState, FrozenSet[ClaimState]] = {
    ClaimState.CANDIDATE: frozenset({
        ClaimState.UNVERIFIED, ClaimState.REJECTED, ClaimState.INVALIDATED,
    }),
    ClaimState.UNVERIFIED: frozenset({
        ClaimState.VERIFIED, ClaimState.REJECTED, ClaimState.ARCHIVED,
        ClaimState.INVALIDATED,
    }),
    ClaimState.VERIFIED: frozenset({
        ClaimState.DISPUTED, ClaimState.SUPERSEDED,
        ClaimState.INVALIDATED, ClaimState.ARCHIVED,
    }),
    ClaimState.DISPUTED: frozenset({
        ClaimState.VERIFIED, ClaimState.REJECTED, ClaimState.SUPERSEDED,
        ClaimState.INVALIDATED, ClaimState.ARCHIVED,
    }),
    ClaimState.SUPERSEDED: frozenset({ClaimState.ARCHIVED}),
    ClaimState.INVALIDATED: frozenset({ClaimState.ARCHIVED}),
    ClaimState.REJECTED: frozenset({ClaimState.ARCHIVED}),
    ClaimState.ARCHIVED: frozenset(),
}

#: States from which a claim can never return to VERIFIED.
ABSORBING_CLAIM_STATES = frozenset({
    ClaimState.SUPERSEDED, ClaimState.INVALIDATED,
    ClaimState.REJECTED, ClaimState.ARCHIVED,
})

#: Valid capability transitions. See CAPABILITY_LIFECYCLE.md §3.1.
CAPABILITY_TRANSITIONS: Dict[CapabilityState, FrozenSet[CapabilityState]] = {
    CapabilityState.PROPOSED: frozenset({
        CapabilityState.DEMONSTRATED, CapabilityState.INVALIDATED,
    }),
    CapabilityState.DEMONSTRATED: frozenset({
        CapabilityState.REPRODUCED, CapabilityState.TRANSFERRED,
        CapabilityState.INVALIDATED,
    }),
    CapabilityState.REPRODUCED: frozenset({
        CapabilityState.TRANSFERRED, CapabilityState.GENERALIZED,
        CapabilityState.INVALIDATED,
    }),
    CapabilityState.TRANSFERRED: frozenset({
        CapabilityState.GENERALIZED, CapabilityState.INVALIDATED,
    }),
    CapabilityState.GENERALIZED: frozenset({
        CapabilityState.INVALIDATED,
    }),
    CapabilityState.INVALIDATED: frozenset(),
}


def is_valid_claim_transition(
    source: ClaimState, target: ClaimState
) -> bool:
    return target in CLAIM_TRANSITIONS.get(source, frozenset())


def is_valid_capability_transition(
    source: CapabilityState, target: CapabilityState
) -> bool:
    return target in CAPABILITY_TRANSITIONS.get(source, frozenset())


# --------------------------------------------------------------------------
# Records
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class EvidenceItem:
    """A single piece of evidence in the provenance registry.

    ``origin_artifact`` is the field the independence rule reads. Two
    evidence items sharing an ``origin_artifact`` are copies of one
    source and cannot jointly verify a claim.
    """

    evidence_id: str
    kind: EvidenceKind
    origin_artifact: str
    origin_agent_id: str
    origin_generation: int
    content: str
    created_utc: str

    @staticmethod
    def create(
        kind: EvidenceKind,
        origin_artifact: str,
        origin_agent_id: str,
        origin_generation: int,
        content: str,
        created_utc: str,
        evidence_id: Optional[str] = None,
    ) -> "EvidenceItem":
        payload = {
            "kind": kind.value,
            "origin_artifact": origin_artifact,
            "origin_agent_id": origin_agent_id,
            "origin_generation": origin_generation,
            "content": content,
        }
        eid = evidence_id or derive_id("EV", payload)
        validate_opaque_id(eid, kind="evidence id")
        return EvidenceItem(
            evidence_id=eid,
            kind=kind,
            origin_artifact=origin_artifact,
            origin_agent_id=origin_agent_id,
            origin_generation=origin_generation,
            content=content,
            created_utc=created_utc,
        )

    def to_row(self) -> Dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "kind": self.kind.value,
            "origin_artifact": self.origin_artifact,
            "origin_agent_id": self.origin_agent_id,
            "origin_generation": self.origin_generation,
            "content": self.content,
            "created_utc": self.created_utc,
            "content_hash": sha256_hex(self.to_hash_payload()),
        }

    def to_hash_payload(self) -> Dict[str, Any]:
        return {
            "kind": self.kind.value,
            "origin_artifact": self.origin_artifact,
            "origin_agent_id": self.origin_agent_id,
            "origin_generation": self.origin_generation,
            "content": self.content,
        }

    @property
    def content_hash(self) -> str:
        return sha256_hex(self.to_hash_payload())


@dataclass
class Claim:
    """A knowledge claim and its lifecycle state."""

    claim_id: str
    content: str
    subject: str
    attribute: str
    value: str
    claim_type: ClaimType
    origin_generation: int
    origin_agent_id: str
    created_utc: str
    evidence_refs: List[str] = field(default_factory=list)
    verification_method: Optional[VerificationMethod] = None
    confidence: Optional[float] = None
    validity: Validity = Validity.CURRENT
    version: int = 1
    parent_claim_ids: List[str] = field(default_factory=list)
    superseded_by: Optional[str] = None
    supersedes: List[str] = field(default_factory=list)
    contradiction_refs: List[str] = field(default_factory=list)
    state: ClaimState = ClaimState.CANDIDATE
    audit_history: List[Dict[str, Any]] = field(default_factory=list)

    # -- immutability -----------------------------------------------------

    IMMUTABLE_FIELDS = frozenset({
        "claim_id", "content", "subject", "attribute", "value",
        "claim_type", "origin_generation", "origin_agent_id",
        "created_utc", "version",
    })

    def hash_payload(self) -> Dict[str, Any]:
        """The fields covered by the content hash.

        Lifecycle fields are excluded so that the hash is stable across
        state transitions. That includes ``version``: the version is
        bumped by semantic transitions, so including it would make the
        hash change on exactly the transitions the hash is meant to
        survive.

        Evidence refs ARE included: attaching evidence changes what the
        claim is supported by.
        """
        return {
            "claim_type": self.claim_type.value,
            "subject": self.subject,
            "attribute": self.attribute,
            "value": self.value,
            "origin_generation": self.origin_generation,
            "origin_agent_id": self.origin_agent_id,
            "evidence_refs": sorted(self.evidence_refs),
        }

    @property
    def content_hash(self) -> str:
        return sha256_hex(self.hash_payload())

    def to_row(self) -> Dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "content": self.content,
            "subject": self.subject,
            "attribute": self.attribute,
            "value": self.value,
            "claim_type": self.claim_type.value,
            "origin_generation": self.origin_generation,
            "origin_agent_id": self.origin_agent_id,
            "created_utc": self.created_utc,
            "evidence_refs": list(self.evidence_refs),
            "verification_method": (
                self.verification_method.value
                if self.verification_method else None
            ),
            "confidence": self.confidence,
            "validity": self.validity.value,
            "version": self.version,
            "parent_claim_ids": list(self.parent_claim_ids),
            "superseded_by": self.superseded_by,
            "supersedes": list(self.supersedes),
            "contradiction_refs": list(self.contradiction_refs),
            "state": self.state.value,
            "audit_history": list(self.audit_history),
            "content_hash": self.content_hash,
        }

    @staticmethod
    def from_row(row: Dict[str, Any]) -> "Claim":
        # The list-valued columns are stored as canonical JSON strings.
        return Claim(
            claim_id=row["claim_id"],
            content=row["content"],
            subject=row["subject"],
            attribute=row["attribute"],
            value=row["value"],
            claim_type=ClaimType(row["claim_type"]),
            origin_generation=row["origin_generation"],
            origin_agent_id=row["origin_agent_id"],
            created_utc=row["created_utc"],
            evidence_refs=json.loads(row["evidence_refs"]),
            verification_method=(
                VerificationMethod(row["verification_method"])
                if row["verification_method"] else None
            ),
            confidence=row["confidence"],
            validity=Validity(row["validity"]),
            version=row["version"],
            parent_claim_ids=json.loads(row["parent_claim_ids"]),
            superseded_by=row["superseded_by"],
            supersedes=json.loads(row["supersedes"]),
            contradiction_refs=json.loads(row["contradiction_refs"]),
            state=ClaimState(row["state"]),
            audit_history=json.loads(row["audit_history"]),
        )


@dataclass
class EvaluationRecord:
    """Evidence that a capability was performed."""

    record_id: str
    capability_id: str
    agent_id: str
    generation: int
    task_set_id: str
    task_ids: List[str]
    task_kind: TaskKind
    passed: bool
    score: float
    baseline_score: float
    memory_snapshot_id: Optional[str]
    isolated: bool
    counterfactual_score: Optional[float]
    timestamp_utc: str
    provenance: Dict[str, Any] = field(default_factory=dict)

    @staticmethod
    def create(
        capability_id: str,
        agent_id: str,
        generation: int,
        task_set_id: str,
        task_ids: Sequence[str],
        task_kind: TaskKind,
        passed: bool,
        score: float,
        baseline_score: float,
        memory_snapshot_id: Optional[str],
        isolated: bool,
        timestamp_utc: str,
        counterfactual_score: Optional[float] = None,
        provenance: Optional[Dict[str, Any]] = None,
        record_id: Optional[str] = None,
    ) -> "EvaluationRecord":
        payload = {
            "capability_id": capability_id,
            "agent_id": agent_id,
            "generation": generation,
            "task_set_id": task_set_id,
            "task_kind": task_kind.value,
            "score": score,
            "baseline_score": baseline_score,
        }
        rid = record_id or derive_id("ER", payload)
        validate_opaque_id(rid, kind="evaluation record id")
        return EvaluationRecord(
            record_id=rid,
            capability_id=capability_id,
            agent_id=agent_id,
            generation=generation,
            task_set_id=task_set_id,
            task_ids=list(task_ids),
            task_kind=task_kind,
            passed=passed,
            score=score,
            baseline_score=baseline_score,
            memory_snapshot_id=memory_snapshot_id,
            isolated=isolated,
            counterfactual_score=counterfactual_score,
            timestamp_utc=timestamp_utc,
            provenance=dict(provenance or {}),
        )

    @property
    def exceeds_baseline(self) -> bool:
        return self.score > self.baseline_score

    def to_row(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id,
            "capability_id": self.capability_id,
            "agent_id": self.agent_id,
            "generation": self.generation,
            "task_set_id": self.task_set_id,
            "task_ids": list(self.task_ids),
            "task_kind": self.task_kind.value,
            "passed": self.passed,
            "score": self.score,
            "baseline_score": self.baseline_score,
            "memory_snapshot_id": self.memory_snapshot_id,
            "isolated": self.isolated,
            "counterfactual_score": self.counterfactual_score,
            "timestamp_utc": self.timestamp_utc,
            "provenance": dict(self.provenance),
            "content_hash": sha256_hex(self.to_hash_payload()),
        }

    def to_hash_payload(self) -> Dict[str, Any]:
        return {
            "capability_id": self.capability_id,
            "agent_id": self.agent_id,
            "generation": self.generation,
            "task_set_id": self.task_set_id,
            "task_kind": self.task_kind.value,
            "score": self.score,
            "baseline_score": self.baseline_score,
            "isolated": self.isolated,
        }


@dataclass
class Capability:
    """A demonstrable agent capability."""

    capability_id: str
    description: str
    procedure_ids: List[str]
    required_claim_ids: List[str]
    required_claim_roles: Dict[str, str]
    origin_agent_id: str
    origin_generation: int
    created_utc: str
    demonstration_records: List[str]
    evaluation_task_ids: List[str]
    baseline_performance: float
    successor_performance: Dict[str, float]
    transfer_evidence: Dict[str, Any]
    reproducibility_evidence: Dict[str, Any]
    validation_status: CapabilityState
    version: int = 1
    audit_history: List[Dict[str, Any]] = field(default_factory=list)

    IMMUTABLE_FIELDS = frozenset({
        "capability_id", "description", "origin_agent_id",
        "origin_generation", "created_utc", "version",
    })

    def hash_payload(self) -> Dict[str, Any]:
        # ``version`` is excluded: it is a lifecycle field, and the hash
        # must survive state transitions.
        return {
            "description": self.description,
            "procedure_ids": sorted(self.procedure_ids),
            "required_claim_roles": dict(sorted(
                self.required_claim_roles.items())),
            "origin_agent_id": self.origin_agent_id,
            "origin_generation": self.origin_generation,
        }

    @property
    def content_hash(self) -> str:
        return sha256_hex(self.hash_payload())

    def to_row(self) -> Dict[str, Any]:
        return {
            "capability_id": self.capability_id,
            "description": self.description,
            "procedure_ids": list(self.procedure_ids),
            "required_claim_ids": list(self.required_claim_ids),
            "required_claim_roles": dict(self.required_claim_roles),
            "origin_agent_id": self.origin_agent_id,
            "origin_generation": self.origin_generation,
            "created_utc": self.created_utc,
            "demonstration_records": list(self.demonstration_records),
            "evaluation_task_ids": list(self.evaluation_task_ids),
            "baseline_performance": self.baseline_performance,
            "successor_performance": dict(self.successor_performance),
            "transfer_evidence": dict(self.transfer_evidence),
            "reproducibility_evidence": dict(
                self.reproducibility_evidence),
            "validation_status": self.validation_status.value,
            "version": self.version,
            "audit_history": list(self.audit_history),
            "content_hash": self.content_hash,
        }

    @staticmethod
    def from_row(row: Dict[str, Any]) -> "Capability":
        return Capability(
            capability_id=row["capability_id"],
            description=row["description"],
            procedure_ids=json.loads(row["procedure_ids"]),
            required_claim_ids=json.loads(row["required_claim_ids"]),
            required_claim_roles=json.loads(row["required_claim_roles"]),
            origin_agent_id=row["origin_agent_id"],
            origin_generation=row["origin_generation"],
            created_utc=row["created_utc"],
            demonstration_records=json.loads(row["demonstration_records"]),
            evaluation_task_ids=json.loads(row["evaluation_task_ids"]),
            baseline_performance=row["baseline_performance"],
            successor_performance=json.loads(row["successor_performance"]),
            transfer_evidence=json.loads(row["transfer_evidence"]),
            reproducibility_evidence=json.loads(
                row["reproducibility_evidence"]),
            validation_status=CapabilityState(row["validation_status"]),
            version=row["version"],
            audit_history=json.loads(row["audit_history"]),
        )


@dataclass
class Generation:
    """An immutable generation record."""

    generation_id: str
    index: int
    parent_generation_id: Optional[str]
    ancestor_chain: List[str]
    model_id: str
    model_digest: str
    generation_config: Dict[str, Any]
    memory_snapshot_id: Optional[str]
    capability_snapshot_id: Optional[str]
    acquisition_history_id: Optional[str]
    evaluation_history_id: Optional[str]
    reconciliation_history_id: Optional[str]
    knowledge_claim_count: int
    capability_count: int
    created_utc: str
    version: int = 1
    audit_history: List[Dict[str, Any]] = field(default_factory=list)

    IMMUTABLE_FIELDS = frozenset({
        "generation_id", "index", "parent_generation_id",
        "ancestor_chain", "model_id", "model_digest",
        "generation_config", "created_utc", "version",
    })

    def hash_payload(self) -> Dict[str, Any]:
        # ``version`` is excluded: it is a lifecycle field.
        return {
            "index": self.index,
            "parent_generation_id": self.parent_generation_id,
            "ancestor_chain": list(self.ancestor_chain),
            "model_id": self.model_id,
            "model_digest": self.model_digest,
            "generation_config": dict(self.generation_config),
        }

    @property
    def content_hash(self) -> str:
        return sha256_hex(self.hash_payload())

    def to_row(self) -> Dict[str, Any]:
        return {
            "generation_id": self.generation_id,
            "index": self.index,
            "parent_generation_id": self.parent_generation_id,
            "ancestor_chain": list(self.ancestor_chain),
            "model_id": self.model_id,
            "model_digest": self.model_digest,
            "generation_config": dict(self.generation_config),
            "memory_snapshot_id": self.memory_snapshot_id,
            "capability_snapshot_id": self.capability_snapshot_id,
            "acquisition_history_id": self.acquisition_history_id,
            "evaluation_history_id": self.evaluation_history_id,
            "reconciliation_history_id": self.reconciliation_history_id,
            "knowledge_claim_count": self.knowledge_claim_count,
            "capability_count": self.capability_count,
            "created_utc": self.created_utc,
            "version": self.version,
            "audit_history": list(self.audit_history),
            "content_hash": self.content_hash,
        }

    @staticmethod
    def from_row(row: Dict[str, Any]) -> "Generation":
        return Generation(
            generation_id=row["generation_id"],
            index=row["generation_index"],
            parent_generation_id=row["parent_generation_id"],
            ancestor_chain=json.loads(row["ancestor_chain"]),
            model_id=row["model_id"],
            model_digest=row["model_digest"],
            generation_config=json.loads(row["generation_config"]),
            memory_snapshot_id=row["memory_snapshot_id"],
            capability_snapshot_id=row["capability_snapshot_id"],
            acquisition_history_id=row["acquisition_history_id"],
            evaluation_history_id=row["evaluation_history_id"],
            reconciliation_history_id=row["reconciliation_history_id"],
            knowledge_claim_count=row["knowledge_claim_count"],
            capability_count=row["capability_count"],
            created_utc=row["created_utc"],
            version=row["version"],
            audit_history=json.loads(row["audit_history"]),
        )


__all__ = [
    "AEIError", "ValidationError", "ImmutableFieldError",
    "InvalidTransitionError", "SelfVerificationError",
    "DuplicateEvidenceError", "MissingEvidenceError", "ProvenanceError",
    "DuplicateRecordError", "IntegrityError", "SnapshotApprovalError",
    "ModelDigestMismatchError", "CapabilityGateError",
    "canonical_json", "sha256_hex", "short_hash", "derive_id",
    "validate_opaque_id", "OPAQUE_ID_PATTERN", "FORBIDDEN_ID_TOKENS",
    "ClaimState", "ClaimType", "Validity", "VerificationMethod",
    "EvidenceKind", "CapabilityState", "TaskKind",
    "CLAIM_TRANSITIONS", "CAPABILITY_TRANSITIONS",
    "ABSORBING_CLAIM_STATES",
    "is_valid_claim_transition", "is_valid_capability_transition",
    "EvidenceItem", "Claim", "EvaluationRecord", "Capability", "Generation",
]
