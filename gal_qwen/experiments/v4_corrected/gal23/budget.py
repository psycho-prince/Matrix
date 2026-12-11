"""GAL Protocol 2.3 — information-budget policy.

Version: ``2.3-governance-matched-v1``

Extends GAL 2.2's ``2.2-equal-ceiling-v1`` with the F/G governance match.

## GAL 2.2's policy, inherited unchanged

* **P1 — Uniform record format.** Every record renders as
  ``<MARKER> <subject> <attribute>: <value>``.
* **P2/P3 — One record ceiling and one memory-token ceiling** for all
  arms. Ceilings are **abort guards**, never truncation targets.
* **P4 — No truncation occurs.** An arm holds its entire candidate set.
  A binding ceiling aborts the run.
* **P5 — Task-relevant records are never dropped.**
* **P6 — Unused budget stays empty.** No padding, no filler.
* **P7 — Measure, do not estimate.** Token counts come from the real
  Qwen3 tokenizer, never a character count.

## What GAL 2.3 adds

**P8 — Content-matched fact sets for F and G.** F and G are built from
the *same* underlying claim and observation lists. Neither adds nor
removes a fact. Enforced by a test that compares the
``underlying_fact_key`` sets.

**P9 — Equal-ceiling for F and G.** Both arms are subject to the same
memory-token ceiling, which is an abort guard.

**P10 — The F/G gap tolerance.** The realised memory-token gap between
F and G must be at most :data:`FG_GAP_TOLERANCE` tokens per seed. The
realised gap is recorded per seed and reported in full.

**P11 — Uniform marker widths.** Every governance marker costs the same
number of tokens under the Qwen3 tokenizer, so a record's cost depends
only on its content. The test suite asserts this.

**P12 — Equal tokens do not mean equal information.** The budget
policy removes the competing explanation "G saw more tokens". It does
**not** make the two arms equivalent: G's records are more informative
*about which value is current*. That difference is the treatment and is
stated explicitly wherever the budget is reported.

## Why GAL 2.2's files are not modified

GAL 2.2's ``budget.py`` is pinned by its own lock. Changing it would
make GAL 2.2 unreproducible from that lock — the exact defect the
independent audit found. GAL 2.3 therefore owns its own budget module
and imports only read-only helpers from GAL 2.2.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

BUDGET_POLICY_VERSION = "2.3-governance-matched-v1"

# ---------------------------------------------------------------------------
# markers
# ---------------------------------------------------------------------------
#
# GAL 2.2 established that the PARENTHESISED family is uniform under the
# Qwen3 tokenizer: (REC) (CLM) (VER) (REV) (WDR) are all 3 tokens, while
# the bracket family is not ([CLM] costs 4, [REC] costs 3). GAL 2.3 adds
# one marker, (CNF), and the test suite asserts it matches the family.
MARKER_RECORD = "(REC)"
MARKER_CLAIM = "(CLM)"
MARKER_VERIFIED = "(VER)"
MARKER_REVISED = "(REV)"
MARKER_WITHDRAWN = "(WDR)"
MARKER_CONFLICT = "(CNF)"

ALL_MARKERS = (
    MARKER_RECORD,
    MARKER_CLAIM,
    MARKER_VERIFIED,
    MARKER_REVISED,
    MARKER_WITHDRAWN,
    MARKER_CONFLICT,
)

# The value shown for a withdrawn claim. It states the absence of a value
# without inventing one, and specifies the response protocol (the
# GAL 2.2 Amendment A1 wording, carried forward unchanged).
WITHDRAWN_VALUE = "UNKNOWN (withdrawn)"

BUDGET_POLICY_AMENDMENT = "A1-wdr-abstention-protocol-v1"

#: The maximum permitted realised memory-token gap between arms F and G.
FG_GAP_TOLERANCE = 5

#: The arm pair whose gap is governed by :data:`FG_GAP_TOLERANCE`.
FG_PAIR = ("F_verified_plus_raw_successor", "G_verified_plus_matched_reconciled")


class BudgetViolation(RuntimeError):
    """Raised when a budget ceiling would require dropping a record.

    The run must abort rather than truncate, because truncation selects
    the outcome it is meant to measure.
    """


class BudgetMismatch(RuntimeError):
    """Raised when the F/G content or budget match fails."""


@dataclass
class MemoryBudget:
    """The budget frame for one dataset."""

    record_ceiling: int
    memory_token_ceiling: int
    policy_version: str = BUDGET_POLICY_VERSION
    per_arm: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    def as_dict(self) -> Dict[str, Any]:
        return {
            "policy_version": self.policy_version,
            "record_ceiling": self.record_ceiling,
            "memory_token_ceiling": self.memory_token_ceiling,
            "per_arm": self.per_arm,
        }

    def fingerprint(self) -> str:
        payload = json.dumps(self.as_dict(), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def render_record(marker: str, subject: str, attribute: str, value: Any) -> str:
    """Render one memory record in the uniform format (P1)."""
    return f"{marker} {subject} {attribute}: {value}"


def check_ceiling(
    records: Sequence[str],
    arm: str,
    budget: MemoryBudget,
    token_count: int,
    protected_indices: Optional[Sequence[int]] = None,
) -> None:
    """Abort if the ceiling would force a record to be dropped (P4/P5)."""
    if len(records) > budget.record_ceiling:
        raise BudgetViolation(
            f"arm {arm} holds {len(records)} records, exceeding the record "
            f"ceiling {budget.record_ceiling}; truncation is not permitted"
        )
    if token_count > budget.memory_token_ceiling:
        raise BudgetViolation(
            f"arm {arm} memory block is {token_count} tokens, exceeding the "
            f"token ceiling {budget.memory_token_ceiling}; truncation is "
            f"not permitted"
        )
    if protected_indices:
        missing = [i for i in protected_indices if i >= len(records)]
        if missing:
            raise BudgetViolation(
                f"arm {arm} dropped protected record(s) {missing}"
            )


def relevant_indices(records: Sequence[str], task_subject: str) -> List[int]:
    """Indices of records whose subject matches the task's subject.

    The subject is taken from the *task*, never from the oracle answer.
    """
    hits = []
    needle = task_subject.strip()
    if not needle:
        return hits
    for index, record in enumerate(records):
        if needle in record:
            hits.append(index)
    return hits


def measure_records(records: Sequence[str]) -> Dict[str, Any]:
    """Token accounting for one arm's memory block."""
    from gal_qwen.experiments.v4_corrected.tokenization import count_tokens

    header = "Inherited memory:"
    body_tokens = sum(count_tokens(record) for record in records)
    return {
        "n_records": len(records),
        "body_tokens": body_tokens,
        "header_tokens": count_tokens(header),
        "memory_tokens": count_tokens(header) + body_tokens,
        "per_record_tokens": [count_tokens(r) for r in records],
    }


def budget_fingerprint(per_arm: Dict[str, Dict[str, Any]]) -> str:
    """Stable fingerprint of the realised budget across arms."""
    digest = hashlib.sha256()
    for arm in sorted(per_arm):
        digest.update(arm.encode("utf-8"))
        digest.update(b"\x00")
        digest.update(
            str(per_arm[arm].get("memory_tokens", 0)).encode("utf-8")
        )
        digest.update(b"\x00")
        digest.update(
            str(per_arm[arm].get("n_records", 0)).encode("utf-8")
        )
        digest.update(b"\x00")
    return digest.hexdigest()


# ---------------------------------------------------------------------------
# the F/G match
# ---------------------------------------------------------------------------

def fact_key_set(records: Sequence[Dict[str, Any]]) -> set:
    """The set of underlying fact keys a record list asserts."""
    return {r.get("underlying_fact_key", "") for r in records} - {""}


def check_fg_content_match(
    f_records: Sequence[Dict[str, Any]],
    g_records: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """P8 — F and G must assert exactly the same underlying facts.

    Raises :class:`BudgetMismatch` when they do not.
    """
    f_keys = fact_key_set(f_records)
    g_keys = fact_key_set(g_records)

    missing_in_g = sorted(f_keys - g_keys)
    extra_in_g = sorted(g_keys - f_keys)
    if missing_in_g or extra_in_g:
        raise BudgetMismatch(
            "arms F and G do not hold the same underlying facts; "
            f"missing in G: {missing_in_g}; extra in G: {extra_in_g}"
        )

    return {
        "content_match": True,
        "n_underlying_facts": len(f_keys),
        "f_keys": sorted(f_keys),
        "g_keys": sorted(g_keys),
    }


def check_fg_budget_match(
    f_tokens: int,
    g_tokens: int,
    tolerance: int = FG_GAP_TOLERANCE,
) -> Dict[str, Any]:
    """P10 — the realised F/G memory-token gap must be within tolerance.

    Raises :class:`BudgetMismatch` when the gap is too large.
    """
    gap = abs(f_tokens - g_tokens)
    if gap > tolerance:
        raise BudgetMismatch(
            f"the realised F/G memory-token gap is {gap}, exceeding the "
            f"tolerance of {tolerance}; the arms are not budget-matched"
        )
    return {
        "budget_match": True,
        "f_memory_tokens": f_tokens,
        "g_memory_tokens": g_tokens,
        "gap": gap,
        "tolerance": tolerance,
    }


__all__ = [
    "BUDGET_POLICY_VERSION", "BUDGET_POLICY_AMENDMENT",
    "MARKER_RECORD", "MARKER_CLAIM", "MARKER_VERIFIED", "MARKER_REVISED",
    "MARKER_WITHDRAWN", "MARKER_CONFLICT", "ALL_MARKERS",
    "WITHDRAWN_VALUE", "FG_GAP_TOLERANCE", "FG_PAIR",
    "BudgetViolation", "BudgetMismatch", "MemoryBudget",
    "render_record", "check_ceiling", "relevant_indices",
    "measure_records", "budget_fingerprint",
    "fact_key_set", "check_fg_content_match", "check_fg_budget_match",
]
