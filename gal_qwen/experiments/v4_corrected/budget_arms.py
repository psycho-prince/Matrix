"""GAL Protocol 2.2 corrected — budget-aware memory renderers.

These renderers implement the equal-ceiling policy described in
``budget.py`` (policy version ``2.2-equal-ceiling-v1``). They replace the
naive renderers in ``arms.py`` for the pilot.

Key property: **no arm is ever truncated.** The ceilings are guards that
abort the run, not targets that clip the data. Each arm holds its entire
candidate set.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

from gal_qwen.experiments.v4_corrected.budget import (
    MARKER_CLAIM,
    MARKER_RECORD,
    MARKER_REVISED,
    MARKER_VERIFIED,
    MARKER_WITHDRAWN,
    WITHDRAWN_VALUE,
    MemoryBudget,
    check_ceiling,
    measure_records,
    render_record,
)
from gal_qwen.experiments.v4_corrected.memory import (
    STATUS_INVALIDATED,
    STATUS_REJECTED,
    STATUS_REVISED,
    STATUS_RETAINED,
    AdaptationTransition,
    InheritanceStore,
)

HEADER = "Inherited memory:"
NO_MEMORY_HEADER = "No inherited memory is available for this task."


def _acquisition_records(acquisition: Dict[str, Any]) -> List[str]:
    """Arm B — raw acquisition records, no verification applied."""
    return [
        render_record(
            MARKER_RECORD,
            fact.get("subject", ""),
            fact.get("attribute", ""),
            fact.get("value", ""),
        )
        for fact in acquisition.get("facts", [])
    ]


def _claim_records(verification: Dict[str, Any]) -> List[str]:
    """Arm C — every candidate claim copied verbatim, verified or not."""
    return [
        render_record(
            MARKER_CLAIM,
            claim.get("subject", ""),
            claim.get("attribute", ""),
            claim.get("value", ""),
        )
        for claim in verification.get("facts", [])
    ]


def _verified_records(store: InheritanceStore) -> List[str]:
    """Arm D — the frozen generation-0 verified snapshot."""
    return [
        render_record(
            MARKER_VERIFIED,
            claim.subject,
            claim.attribute,
            claim.value,
        )
        for claim in store.claims
        if claim.status == STATUS_RETAINED
    ]


def _reconciled_records(transition: AdaptationTransition) -> List[str]:
    """Arm E — verified claims reconciled against generation-1 observations."""
    records: List[str] = []
    for claim in transition.claims:
        if claim.status == STATUS_RETAINED:
            records.append(render_record(
                MARKER_VERIFIED, claim.subject, claim.attribute, claim.value
            ))
        elif claim.status == STATUS_REVISED:
            records.append(render_record(
                MARKER_REVISED, claim.subject, claim.attribute, claim.value
            ))
        elif claim.status == STATUS_INVALIDATED:
            records.append(render_record(
                MARKER_WITHDRAWN, claim.subject, claim.attribute, WITHDRAWN_VALUE
            ))
        # STATUS_REJECTED claims are deliberately absent from E.
    return records


def _raw_successor_records(
    successor_environment: Dict[str, Any],
    store: InheritanceStore,
) -> List[str]:
    """Arm D+ — the same generation-1 information as E, but without governance.

    Raw successor observations are rendered as ordinary records, with no
    reconciliation marker. A superseded claim therefore appears twice with
    two different values and no indication of which is current; a withdrawn
    claim has no withdrawal marker at all.

    This isolates *information availability* from *state-transition
    behaviour*: D+ knows the same things E knows, but cannot act on them.
    """
    records: List[str] = []
    for fact in successor_environment.get("facts", []):
        new_value = fact.get("new_value")
        if new_value is None:
            new_value = WITHDRAWN_VALUE
        records.append(render_record(
            MARKER_RECORD,
            fact.get("subject", ""),
            fact.get("attribute", ""),
            new_value,
        ))
    return records


def render_arm_records(
    arm: str,
    dataset: Dict[str, Any],
    store: InheritanceStore,
    transition: AdaptationTransition,
) -> List[str]:
    """Return the memory records for one arm under the budget policy."""
    acquisition = dataset.get("acquisition", {})
    verification = dataset.get("verification", {})
    successor = dataset.get("successor_environment", {})

    if arm == "A_no_persistence":
        return []
    if arm == "B_static_retrieval":
        return _acquisition_records(acquisition)
    if arm == "C_naive_copying":
        return _claim_records(verification)
    if arm == "D_gal_verified_inheritance":
        return _verified_records(store)
    if arm == "E_gal_adaptive_inheritance":
        return _reconciled_records(transition)
    if arm == "Dplus_raw_successor_observations":
        return _verified_records(store) + _raw_successor_records(successor, store)
    raise KeyError(f"unknown arm {arm!r}")


def render_context(arm: str, records: Sequence[str]) -> str:
    """Wrap records in the memory-block header."""
    if not records:
        return NO_MEMORY_HEADER
    return "\n".join([HEADER] + [f"- {record}" for record in records])


def enforce_budget(
    arm: str,
    records: Sequence[str],
    budget: MemoryBudget,
    protected_indices: Optional[Sequence[int]] = None,
) -> Dict[str, Any]:
    """Measure an arm's realised budget and enforce the ceilings (P4/P5)."""
    measurement = measure_records(records)
    check_ceiling(
        records,
        arm,
        budget,
        measurement["memory_tokens"],
        protected_indices=protected_indices,
    )
    return measurement
