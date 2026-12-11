"""GAL Protocol 2.2 corrected — generational memory engine.

This module implements the part of GAL that the v4 runner never had: a real
successor state transition over inherited claims.

The vocabulary:

``InheritanceStore``  generation-0 memory as it is handed to generation 1
``adapt_to_successor_environment``  the generation-1 state transition

Every claim carries a ``status`` drawn from:

``retained``     inherited, no environmental change touched it
``rejected``     failed independent verification — never inherited
``revised``      superseded by a newer observation; value updated
``invalidated``  withdrawn with no replacement; value becomes None

``revised`` and ``invalidated`` are the two states that make Arm E different
from Arm D. Arm D never sees them: it inherits the generation-0 snapshot
verbatim. That is the whole experimental contrast.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

STATUS_RETAINED = "retained"
STATUS_REJECTED = "rejected"
STATUS_REVISED = "revised"
STATUS_INVALIDATED = "invalidated"


@dataclass
class Claim:
    """One claim as held in a generation's memory.

    Supports both attribute access (``claim.value``) and mapping-style access
    (``claim["value"]``) so the same record can be handed to a prompt builder
    and serialized without conversion.
    """

    fact_id: str
    subject_type: str
    subject: str
    attribute: str
    value: Optional[str]
    status: str
    reason: str = ""
    previous_value: Optional[str] = None
    source_generation: int = 0
    custodian_generation: int = 1
    lineage: List[str] = field(default_factory=list)
    verification_provenance: Dict[str, Any] = field(default_factory=dict)

    def __getitem__(self, key: str) -> Any:
        try:
            return getattr(self, key)
        except AttributeError as exc:
            raise KeyError(key) from exc

    def get(self, key: str, default: Any = None) -> Any:
        return getattr(self, key, default)

    def keys(self):
        return self.as_dict().keys()

    def __contains__(self, key: str) -> bool:
        return hasattr(self, key)

    def as_context_line(self) -> str:
        """Render the claim for a model prompt."""
        if self.status == STATUS_INVALIDATED:
            return (
                f"[WITHDRAWN] {self.subject} {self.attribute}: "
                f"the previously recorded value was withdrawn and no "
                f"replacement was recorded."
            )
        if self.status == STATUS_REVISED:
            return (
                f"[REVISED] {self.subject} {self.attribute}: {self.value} "
                f"(superseded an earlier value)"
            )
        if self.status == STATUS_RETAINED:
            return f"[VERIFIED] {self.subject} {self.attribute}: {self.value}"
        return f"[REJECTED — DO NOT USE] {self.subject} {self.attribute}: {self.value}"

    def as_dict(self) -> Dict[str, Any]:
        return {
            "fact_id": self.fact_id,
            "subject_type": self.subject_type,
            "subject": self.subject,
            "attribute": self.attribute,
            "value": self.value,
            "status": self.status,
            "reason": self.reason,
            "previous_value": self.previous_value,
            "source_generation": self.source_generation,
            "custodian_generation": self.custodian_generation,
            "lineage": list(self.lineage),
            "verification_provenance": dict(self.verification_provenance),
        }


@dataclass
class InheritanceStore:
    """Generation-0 memory handed down to generation 1."""

    claims: List[Claim] = field(default_factory=list)
    source_generation: int = 0
    custodian_generation: int = 1
    custodian_id: str = "successor-1"

    @property
    def retained(self) -> List[Claim]:
        return [c for c in self.claims if c.status == STATUS_RETAINED]

    @property
    def rejected(self) -> List[Claim]:
        return [c for c in self.claims if c.status == STATUS_REJECTED]

    def inherited(self) -> List[Claim]:
        """Claims that actually cross the generation boundary."""
        return [
            c for c in self.claims
            if c.status in (STATUS_RETAINED, STATUS_REVISED)
        ]

    def snapshot(self) -> List[Dict[str, Any]]:
        return [c.as_dict() for c in self.claims]


@dataclass
class AdaptationTransition:
    """The result of generation 1 reconciling inherited memory with reality."""

    claims: List[Claim] = field(default_factory=list)
    log: List[Dict[str, Any]] = field(default_factory=list)
    source_generation: int = 0
    custodian_generation: int = 1

    @property
    def n_retained(self) -> int:
        return sum(1 for c in self.claims if c.status == STATUS_RETAINED)

    @property
    def n_revised(self) -> int:
        return sum(1 for c in self.claims if c.status == STATUS_REVISED)

    @property
    def n_invalidated(self) -> int:
        return sum(1 for c in self.claims if c.status == STATUS_INVALIDATED)

    @property
    def n_rejected(self) -> int:
        return sum(1 for c in self.claims if c.status == STATUS_REJECTED)

    def usable(self) -> List[Claim]:
        """Claims generation 1 may act on (retained or revised)."""
        return [
            c for c in self.claims
            if c.status in (STATUS_RETAINED, STATUS_REVISED)
        ]

    def snapshot(self) -> List[Dict[str, Any]]:
        return [c.as_dict() for c in self.claims]


def inherit_verified(
    verification_split: Dict[str, Any],
    source_generation: int = 0,
    custodian_generation: int = 1,
    custodian_id: str = "successor-1",
) -> InheritanceStore:
    """Build generation-0 memory from independently verified claims.

    Only claims whose verification decision is ``verified is True`` cross the
    generation boundary. Rejected claims are retained *in the audit record*
    but are never usable, which is exactly what separates a verified
    inheritance arm from a naive-copying arm.
    """
    claims: List[Claim] = []
    for raw in verification_split.get("facts", []):
        accepted = raw.get("verified") is True
        provenance = dict(raw.get("verification_provenance", {}))
        claims.append(
            Claim(
                fact_id=raw["fact_id"],
                subject_type=raw.get("subject_type", "entity"),
                subject=raw.get("subject", ""),
                attribute=raw.get("attribute", ""),
                value=raw.get("value"),
                status=STATUS_RETAINED if accepted else STATUS_REJECTED,
                reason=(
                    provenance.get("rationale", "independently verified")
                    if accepted
                    else provenance.get(
                        "rationale", "failed independent verification"
                    )
                ),
                source_generation=source_generation,
                custodian_generation=custodian_generation,
                lineage=[f"gen{source_generation}", raw["fact_id"]],
                verification_provenance=provenance,
            )
        )

    return InheritanceStore(
        claims=claims,
        source_generation=source_generation,
        custodian_generation=custodian_generation,
        custodian_id=custodian_id,
    )


def adapt_to_successor_environment(
    store: InheritanceStore,
    successor_environment: Any,
) -> AdaptationTransition:
    """Reconcile inherited memory against generation-1 observations.

    ``successor_environment`` may be the split dict or a bare list of
    observation records.

    Decision rules, applied to each inherited claim:

* ``supersedes``  the observation replaces the claim's value → ``revised``
* ``invalidates`` the observation withdraws the claim with no replacement
  → ``invalidated`` (value becomes None)
* ``confirms``    the observation corroborates the claim → stays ``retained``
* no observation touches the claim → stays ``retained``

Rejected claims are never revised; they stay rejected. Their fate is
recorded but they remain unusable.

The source store is not mutated.
    """
    if isinstance(successor_environment, dict):
        facts = successor_environment.get("facts", [])
    else:
        facts = list(successor_environment or [])

    by_target: Dict[str, List[Dict[str, Any]]] = {}
    for fact in facts:
        target = fact.get("target_claim_id")
        if target:
            by_target.setdefault(target, []).append(fact)

    transition = AdaptationTransition(
        source_generation=store.source_generation,
        custodian_generation=store.custodian_generation,
    )

    for claim in store.claims:
        new_claim = copy.deepcopy(claim)
        observations = by_target.get(claim.fact_id, [])

        if claim.status == STATUS_REJECTED:
            new_claim.reason = (
                f"{claim.reason}; not eligible for adaptation "
                f"(rejected at verification)"
            )
            transition.claims.append(new_claim)
            transition.log.append({
                "fact_id": claim.fact_id,
                "decision": "rejected",
                "reason": new_claim.reason,
                "source_generation": claim.source_generation,
                "custodian_generation": claim.custodian_generation,
            })
            continue

        if not observations:
            new_claim.reason = (
                f"{claim.reason}; retained unchanged (no successor observation)"
            )
            transition.claims.append(new_claim)
            transition.log.append({
                "fact_id": claim.fact_id,
                "decision": "retained",
                "reason": new_claim.reason,
                "source_generation": claim.source_generation,
                "custodian_generation": claim.custodian_generation,
            })
            continue

        supersession = next(
            (o for o in observations if o.get("change_type") == "supersedes"), None
        )
        invalidation = next(
            (o for o in observations if o.get("change_type") == "invalidates"), None
        )
        confirmation = next(
            (o for o in observations if o.get("change_type") == "confirms"), None
        )

        if supersession is not None:
            new_claim.previous_value = claim.value
            new_claim.value = supersession.get("new_value")
            new_claim.status = STATUS_REVISED
            new_claim.reason = (
                f"superseded by successor observation "
                f"{supersession.get('fact_id')}"
            )
            transition.log.append({
                "fact_id": claim.fact_id,
                "decision": "revised",
                "reason": new_claim.reason,
                "previous_value": claim.value,
                "new_value": new_claim.value,
                "source_generation": claim.source_generation,
                "custodian_generation": claim.custodian_generation,
            })
        elif invalidation is not None:
            new_claim.previous_value = claim.value
            new_claim.value = None
            new_claim.status = STATUS_INVALIDATED
            new_claim.reason = (
                f"withdrawn by successor observation "
                f"{invalidation.get('fact_id')}; no replacement recorded"
            )
            transition.log.append({
                "fact_id": claim.fact_id,
                "decision": "invalidated",
                "reason": new_claim.reason,
                "previous_value": claim.value,
                "new_value": None,
                "source_generation": claim.source_generation,
                "custodian_generation": claim.custodian_generation,
            })
        elif confirmation is not None:
            new_claim.reason = (
                f"{claim.reason}; reconfirmed by successor observation "
                f"{confirmation.get('fact_id')}"
            )
            transition.log.append({
                "fact_id": claim.fact_id,
                "decision": "retained",
                "reason": new_claim.reason,
                "source_generation": claim.source_generation,
                "custodian_generation": claim.custodian_generation,
            })
        else:
            new_claim.reason = (
                f"{claim.reason}; retained unchanged (unrecognised observation type)"
            )
            transition.log.append({
                "fact_id": claim.fact_id,
                "decision": "retained",
                "reason": new_claim.reason,
                "source_generation": claim.source_generation,
                "custodian_generation": claim.custodian_generation,
            })

        transition.claims.append(new_claim)

    return transition
