"""GAL Protocol 2.2 corrected — the five experimental arms.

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
===================  =========================================================

The prompt *instruction* is byte-identical across arms. Only the memory
block changes. That is what makes memory the single independent variable.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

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

ARM_NAMES = (ARM_A, ARM_B, ARM_C, ARM_D, ARM_E)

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
}


# ---------------------------------------------------------------------------
# memory renderers
# ---------------------------------------------------------------------------

def _render_acquisition(acquisition: Dict[str, Any]) -> List[str]:
    lines = []
    for fact in acquisition.get("facts", []):
        lines.append(
            f"{fact.get('subject', '')} {fact.get('attribute', '')}: "
            f"{fact.get('value', '')}"
        )
    return lines


def _render_candidate_claims(verification: Dict[str, Any]) -> List[str]:
    """Every claim, regardless of verification outcome — used by Arm C."""
    lines = []
    for claim in verification.get("facts", []):
        lines.append(
            f"{claim.get('subject', '')} {claim.get('attribute', '')}: "
            f"{claim.get('value', '')}"
        )
    return lines


def _render_store(store: InheritanceStore) -> List[str]:
    """Verified claims only — used by Arm D."""
    return [
        claim.as_context_line()
        for claim in store.claims
        if claim.status == STATUS_RETAINED
    ]


def _render_transition(transition: AdaptationTransition) -> List[str]:
    """Reconciled memory — used by Arm E.

    Invalidated claims are rendered as explicit withdrawals so the model can
    abstain rather than fall back on a stale value.
    """
    return [
        claim.as_context_line()
        for claim in transition.claims
        if claim.status in (STATUS_RETAINED, STATUS_REVISED, STATUS_INVALIDATED)
    ]


# ---------------------------------------------------------------------------
# public API
# ---------------------------------------------------------------------------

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

    acquisition = dataset.get("acquisition", {})
    verification = dataset.get("verification", {})

    if arm == ARM_A:
        lines: List[str] = []
        policy = ARM_SPECS[arm]["memory_policy"]
    elif arm == ARM_B:
        lines = _render_acquisition(acquisition)
        policy = ARM_SPECS[arm]["memory_policy"]
    elif arm == ARM_C:
        lines = _render_candidate_claims(verification)
        policy = ARM_SPECS[arm]["memory_policy"]
    elif arm == ARM_D:
        lines = _render_store(store)
        policy = ARM_SPECS[arm]["memory_policy"]
    else:  # ARM_E
        lines = _render_transition(transition)
        policy = ARM_SPECS[arm]["memory_policy"]

    if arm == ARM_A:
        header = "No inherited memory is available for this task."
    else:
        header = "Inherited memory:"

    context = "\n".join([header] + [f"- {line}" for line in lines]) if lines else header

    if not as_record:
        return context

    fact_ids: List[str] = []
    if arm == ARM_B:
        fact_ids = [f["fact_id"] for f in acquisition.get("facts", [])]
    elif arm == ARM_C:
        fact_ids = [f["fact_id"] for f in verification.get("facts", [])]
    elif arm == ARM_D:
        fact_ids = [c.fact_id for c in store.claims if c.status == STATUS_RETAINED]
    elif arm == ARM_E:
        fact_ids = [
            c.fact_id for c in transition.claims
            if c.status in (STATUS_RETAINED, STATUS_REVISED, STATUS_INVALIDATED)
        ]

    return {
        "arm": arm,
        "memory_policy": policy,
        "description": ARM_SPECS[arm]["description"],
        "context": context,
        "fact_ids": fact_ids,
        "n_memory_items": len(lines),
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
