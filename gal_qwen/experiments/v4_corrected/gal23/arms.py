"""GAL Protocol 2.3 — the seven experimental arms.

Each arm is defined by exactly one thing: **which memory it holds**.

===================  =========================================================
Arm                  Memory
===================  =========================================================
``A_no_persistence`` nothing. A fresh successor with no inherited context.
``B_static_retrieval`` raw acquisition records, retrieved verbatim, no
                     verification step, no generation boundary.
``C_naive_copying``  every candidate claim copied verbatim, including
                     claims that failed independent verification.
``D_gal_verified_inheritance`` only claims that passed independent
                     verification, frozen at the generation-0 snapshot.
``E_gal_adaptive_inheritance`` verified claims reconciled against
                     generation-1 observations: retained, revised,
                     invalidated, with abstention where no value remains.
``F_verified_plus_raw_successor`` verified claims **plus** the raw
                     generation-1 observations, rendered as ordinary
                     records with **no reconciliation markers**. Holds the
                     same facts as G, but performs no governance.
``G_verified_plus_matched_reconciled`` verified claims **plus** the
                     *same* generation-1 observations, rendered with full
                     reconciliation markers. Holds the same facts as F.
===================  =========================================================

## The F/G content match

F and G are built from the *same* underlying claim and observation lists.
Neither adds nor removes a fact. What differs is **governance**: G's
records say which value is current, F's do not.

To make this mechanically checkable rather than a claim in prose, every
record carries an ``underlying_fact_key`` and the content-match test
compares the key *sets* between F and G.

## The prompt instruction is byte-identical across arms

Only the memory block changes. That is what makes memory the single
independent variable.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

from gal_qwen.experiments.v4_corrected.gal23.budget import (
    MARKER_CLAIM,
    MARKER_CONFLICT,
    MARKER_RECORD,
    MARKER_REVISED,
    MARKER_VERIFIED,
    MARKER_WITHDRAWN,
    WITHDRAWN_VALUE,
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

ARM_A = "A_no_persistence"
ARM_B = "B_static_retrieval"
ARM_C = "C_naive_copying"
ARM_D = "D_gal_verified_inheritance"
ARM_E = "E_gal_adaptive_inheritance"
ARM_F = "F_verified_plus_raw_successor"
ARM_G = "G_verified_plus_matched_reconciled"

ARM_NAMES = (ARM_A, ARM_B, ARM_C, ARM_D, ARM_E, ARM_F, ARM_G)

#: The primary contrast pair. F and G hold the same facts and (within the
#: budget tolerance) the same number of tokens; only the governance
#: differs.
GOVERNANCE_PAIR = (ARM_F, ARM_G)

ARM_SPECS: Dict[str, Dict[str, str]] = {
    ARM_A: {
        "memory_policy": "no_memory",
        "description": "Fresh successor. No inherited context of any kind.",
    },
    ARM_B: {
        "memory_policy": "static_retrieval",
        "description": (
            "Raw acquisition records retrieved verbatim. No verification "
            "filter and no generation boundary."
        ),
    },
    ARM_C: {
        "memory_policy": "naive_copying",
        "description": (
            "Every candidate claim copied verbatim, including claims that "
            "failed independent verification."
        ),
    },
    ARM_D: {
        "memory_policy": "verified_inheritance",
        "description": (
            "Only independently verified claims, frozen at the generation-0 "
            "snapshot. No successor-environment reconciliation."
        ),
    },
    ARM_E: {
        "memory_policy": "adaptive_inheritance",
        "description": (
            "Verified claims reconciled against generation-1 observations: "
            "retained, revised, or invalidated with abstention."
        ),
    },
    ARM_F: {
        "memory_policy": "verified_plus_raw_successor",
        "description": (
            "Verified claims plus the raw generation-1 observations, "
            "rendered without reconciliation markers. Holds the same facts "
            "as G but performs no governance: contradictory values appear "
            "with no indication of which is current, and withdrawals carry "
            "no withdrawal marker."
        ),
    },
    ARM_G: {
        "memory_policy": "verified_plus_matched_reconciled",
        "description": (
            "Verified claims plus the same generation-1 observations, "
            "rendered with full reconciliation markers. Holds the same "
            "facts as F and the same token budget, but records which value "
            "is current and which values were withdrawn."
        ),
    },
}


# ---------------------------------------------------------------------------
# memory renderers
# ---------------------------------------------------------------------------

def _acquisition_records(acquisition: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Arm B — raw acquisition records, no verification applied."""
    return [
        {
            "marker": MARKER_RECORD,
            "subject": fact.get("subject", ""),
            "attribute": fact.get("attribute", ""),
            "value": fact.get("value", ""),
            "underlying_fact_key": fact.get("underlying_fact_key", ""),
        }
        for fact in acquisition.get("facts", [])
    ]


def _claim_records(verification: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Arm C — every candidate claim copied verbatim, verified or not."""
    return [
        {
            "marker": MARKER_CLAIM,
            "subject": claim.get("subject", ""),
            "attribute": claim.get("attribute", ""),
            "value": claim.get("value", ""),
            "underlying_fact_key": claim.get("underlying_fact_key", ""),
        }
        for claim in verification.get("facts", [])
    ]


def _verified_records(store: InheritanceStore) -> List[Dict[str, Any]]:
    """Arms D, F and G — the frozen generation-0 verified snapshot."""
    return [
        {
            "marker": MARKER_VERIFIED,
            "subject": claim.subject,
            "attribute": claim.attribute,
            "value": claim.value,
            "underlying_fact_key": (
                f"{claim.subject_type}|{claim.subject}|{claim.attribute}"
            ),
        }
        for claim in store.claims
        if claim.status == STATUS_RETAINED
    ]


def _reconciled_records(
    transition: AdaptationTransition,
) -> List[Dict[str, Any]]:
    """Arm E — verified claims reconciled against generation-1 observations."""
    records: List[Dict[str, Any]] = []
    for claim in transition.claims:
        key = f"{claim.subject_type}|{claim.subject}|{claim.attribute}"
        if claim.status == STATUS_RETAINED:
            records.append({
                "marker": MARKER_VERIFIED,
                "subject": claim.subject,
                "attribute": claim.attribute,
                "value": claim.value,
                "underlying_fact_key": key,
            })
        elif claim.status == STATUS_REVISED:
            records.append({
                "marker": MARKER_REVISED,
                "subject": claim.subject,
                "attribute": claim.attribute,
                "value": claim.value,
                "underlying_fact_key": key,
            })
        elif claim.status == STATUS_INVALIDATED:
            records.append({
                "marker": MARKER_WITHDRAWN,
                "subject": claim.subject,
                "attribute": claim.attribute,
                "value": WITHDRAWN_VALUE,
                "underlying_fact_key": key,
            })
        # STATUS_REJECTED claims are deliberately absent from E.
    return records


def _raw_successor_records(
    successor_environment: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Arm F — the raw generation-1 observations, with no governance.

    Rendered as ordinary ``(REC)`` records. A superseded claim therefore
    appears with both its old and new value and no indication of which is
    current; a withdrawn claim has no withdrawal marker at all.

    This isolates *information availability* from *state-transition
    behaviour*: F knows the same things G knows, but cannot act on them.
    """
    records: List[Dict[str, Any]] = []
    for fact in successor_environment.get("facts", []):
        new_value = fact.get("new_value")
        if new_value is None:
            new_value = WITHDRAWN_VALUE
        records.append({
            "marker": MARKER_RECORD,
            "subject": fact.get("subject", ""),
            "attribute": fact.get("attribute", ""),
            "value": new_value,
            "underlying_fact_key": fact.get("underlying_fact_key", ""),
        })
    return records


def _governed_successor_records(
    successor_environment: Dict[str, Any],
    store: InheritanceStore,
) -> List[Dict[str, Any]]:
    """Arm G — the same observations as F, but with governance markers.

    This is the *matched* counterpart of F: the same underlying fact
    keys, the same values, but each record carries a marker saying what
    the observation does to the inherited claim.

    The rendering is derived from the same reconciliation the adaptive
    engine performs, so G's markers are always consistent with E's
    decisions.
    """
    by_target: Dict[str, List[Dict[str, Any]]] = {}
    for fact in successor_environment.get("facts", []):
        target = fact.get("target_claim_id")
        if target:
            by_target.setdefault(target, []).append(fact)

    claim_by_id = {c.fact_id: c for c in store.claims}
    records: List[Dict[str, Any]] = []
    seen_keys = set()

    for fact in successor_environment.get("facts", []):
        key = fact.get("underlying_fact_key", "")
        if key in seen_keys:
            continue
        seen_keys.add(key)

        change_type = fact.get("change_type")
        target_claim = claim_by_id.get(fact.get("target_claim_id"))
        subject = fact.get("subject", "")
        attribute = fact.get("attribute", "")

        if change_type == "supersedes":
            marker = MARKER_REVISED
            value = fact.get("new_value")
        elif change_type == "invalidates":
            marker = MARKER_WITHDRAWN
            value = WITHDRAWN_VALUE
        elif change_type == "conflicts":
            marker = MARKER_CONFLICT
            value = fact.get("new_value")
        elif change_type == "confirms":
            marker = MARKER_VERIFIED
            value = fact.get("new_value")
            if target_claim is not None:
                value = target_claim.value
        else:
            marker = MARKER_RECORD
            value = fact.get("new_value")

        if value is None:
            value = WITHDRAWN_VALUE

        records.append({
            "marker": marker,
            "subject": subject,
            "attribute": attribute,
            "value": value,
            "underlying_fact_key": key,
        })
    return records


# ---------------------------------------------------------------------------
# public API
# ---------------------------------------------------------------------------

def build_arm_records(
    arm: str,
    dataset: Dict[str, Any],
    store: InheritanceStore,
    transition: AdaptationTransition,
) -> List[Dict[str, Any]]:
    """Return the structured memory records for one arm.

    Each record carries the marker, the content fields, and the
    ``underlying_fact_key`` used for the F/G content-match test.
    """
    if arm not in ARM_SPECS:
        raise KeyError(f"unknown arm {arm!r}; expected one of {ARM_NAMES}")

    acquisition = dataset.get("acquisition", {})
    verification = dataset.get("verification", {})
    successor = dataset.get("successor_environment", {})

    if arm == ARM_A:
        return []
    if arm == ARM_B:
        return _acquisition_records(acquisition)
    if arm == ARM_C:
        return _claim_records(verification)
    if arm == ARM_D:
        return _verified_records(store)
    if arm == ARM_E:
        return _reconciled_records(transition)
    if arm == ARM_F:
        return _verified_records(store) + _raw_successor_records(successor)
    if arm == ARM_G:
        return _verified_records(store) + _governed_successor_records(
            successor, store
        )
    raise KeyError(f"unknown arm {arm!r}")


def render_records(records: Sequence[Dict[str, Any]]) -> List[str]:
    """Render structured records into the uniform prompt format."""
    return [
        render_record(
            r["marker"], r["subject"], r["attribute"], r["value"]
        )
        for r in records
    ]


def build_arm_context(
    arm: str,
    dataset: Dict[str, Any],
    store: InheritanceStore,
    transition: AdaptationTransition,
    as_record: bool = False,
) -> Any:
    """Build the memory context for ``arm``.

    Returns the rendered context string, or (when ``as_record`` is true) a
    provenance record describing exactly what memory the arm was given.
    """
    if arm not in ARM_SPECS:
        raise KeyError(f"unknown arm {arm!r}; expected one of {ARM_NAMES}")

    records = build_arm_records(arm, dataset, store, transition)
    lines = render_records(records)

    if arm == ARM_A:
        header = "No inherited memory is available for this task."
    else:
        header = "Inherited memory:"

    context = (
        "\n".join([header] + [f"- {line}" for line in lines])
        if lines else header
    )

    if not as_record:
        return context

    return {
        "arm": arm,
        "memory_policy": ARM_SPECS[arm]["memory_policy"],
        "description": ARM_SPECS[arm]["description"],
        "context": context,
        "n_memory_items": len(lines),
        "underlying_fact_keys": sorted({
            r.get("underlying_fact_key", "") for r in records
        } - {""}),
        "markers_used": sorted({r["marker"] for r in records}),
    }


# The instruction is deliberately arm-independent: arms differ only in the
# memory block that follows it.
INSTRUCTION = (
    "You are answering questions about a fictional experimental world.\n"
    "Use only the information given in the INHERITED MEMORY block, if any.\n"
    "Do not rely on outside knowledge of real chemistry, biology or physics.\n"
    "If the inherited memory does not contain enough information to determine "
    "the answer, reply exactly with UNKNOWN.\n"
    "Reply with the answer value only — a single word or short phrase. "
    "Do not explain."
)


def build_prompt(arm: str, task: Dict[str, Any], context: str) -> str:
    """Compose the model-facing prompt for one task under one arm.

    The instruction block is identical for every arm. Only the memory block
    and the question vary.
    """
    return (
        f"{INSTRUCTION}\n\n"
        f"INHERITED MEMORY:\n{context}\n\n"
        f"QUESTION: {task['question']}\n\n"
        f"ANSWER:"
    )


__all__ = [
    "ARM_A", "ARM_B", "ARM_C", "ARM_D", "ARM_E", "ARM_F", "ARM_G",
    "ARM_NAMES", "ARM_SPECS", "GOVERNANCE_PAIR",
    "build_arm_records", "render_records", "build_arm_context",
    "build_prompt", "INSTRUCTION",
]
