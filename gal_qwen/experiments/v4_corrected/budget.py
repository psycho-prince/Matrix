"""GAL Protocol 2.2 corrected — fair information-budget policy.

Version: ``2.2-equal-ceiling-v1``

## The confound this policy removes

The first smoke test produced these memory-block token counts:

======  ==================================  =======
Arm     Memory                              Tokens
======  ==================================  =======
A       no memory                             9
B       raw acquisition records             133
C       all candidate claims                133
D       verified snapshot                   164
E       reconciled snapshot                 180
======  ==================================  =======

Arm E therefore reached the model with **more tokens and more facts** than
Arm D. An E > D result could not be attributed to *adaptation* rather than
to *more input*. That confound must be removed before the pilot.

## Why truncation is the wrong fix

The obvious fix — truncate every arm to a common token count — is
scientifically harmful. Truncation would silently drop whichever claims
happen to sort last, which for Arm C means dropping poisoned claims (making
C look artificially safe) and for Arms D/E means dropping verified claims
(making them look artificially weak). A budget enforced by truncation
selects the outcome it is supposed to measure.

## The policy

Seven rules, all deterministic:

**P1 — Uniform record format.** Every memory record in every arm renders as::

    <MARKER> <subject> <attribute>: <value>

Markers are single-token-width so that the *cost* of a record depends only
on its content, never on which arm produced it.

======  ==========  ==================================================
Arm     Marker      Meaning
======  ==========  ==================================================
B       ``(REC)``   retrieved raw record — no verification applied
C       ``(CLM)``   copied candidate claim — verification not applied
D       ``(VER)``   independently verified claim
E       ``(VER)``   retained after reconciliation
E       ``(REV)``   value revised by a successor observation
E       ``(WDR)``   value withdrawn, no replacement recorded
======  ==========  ==================================================

Arm A has no records.

**P2 — One record ceiling for all arms.** ``record_ceiling`` is the largest
record count any arm can hold. It is a ceiling, never a truncation target.

**P3 — One memory-token ceiling for all arms.** ``memory_token_ceiling`` is
the largest memory-block token count any arm can produce. It is a ceiling,
never a truncation target.

**P4 — No truncation occurs.** By construction each arm holds the *entire*
candidate set for its policy, so the ceilings are never binding and no
record is ever dropped. A test asserts this for every seed. If a future
change made a ceiling binding, the run must **abort** rather than truncate.

**P5 — Task-relevant records are never dropped.** Guaranteed by P4 and
asserted independently.

**P6 — Unused budget stays empty.** No padding, no filler, no neutral text.
An arm that legitimately holds less information gets a shorter memory block.
That difference is real and is reported, not hidden.

**P7 — A supplementary condition isolates information from governance.**
Because truncation cannot equalise information honestly, the D-vs-E
comparison is instead resolved *by design* with a sixth condition:

    D+  ``Dplus_raw_successor_observations``

D+ is Arm D's frozen verified snapshot **plus** the raw generation-1
observations, rendered as ordinary ``[REC]`` records with no reconciliation
status. D+ therefore holds the same generation-1 information as Arm E but
performs no governance: it shows contradictory values for a revised claim
and gives the model no marker for a withdrawal.

This yields four separable contrasts:

===========================  ==========================================
Contrast                     Isolates
===========================  ==========================================
D+ vs D                      information **availability** alone
D vs C                       information **quality** (rejection)
D vs B                       information **quality** (verification)
E vs D+                      **state-transition behaviour** alone
===========================  ==========================================

The primary five-arm definitions are unchanged. D+ is a supplementary
condition and is reported separately.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

BUDGET_POLICY_VERSION = "2.2-equal-ceiling-v1"

# Uniform markers — see P1.
# Marker widths are NOT uniform across every bracket style under the Qwen3
# tokenizer: "[CLM]" costs 4 tokens while "[REC]" costs 3. The parenthesised
# family was chosen because all five markers cost exactly 3 tokens, so a
# record's token cost depends only on its content, never on which arm
# produced it. The test suite asserts this equality.
MARKER_RECORD = "(REC)"
MARKER_CLAIM = "(CLM)"
MARKER_VERIFIED = "(VER)"
MARKER_REVISED = "(REV)"
MARKER_WITHDRAWN = "(WDR)"

# The value shown for a withdrawn claim. It states the absence of a value
# without inventing one.
#
# AMENDMENT A1 (2026-11-19): the original phrasing "no value recorded" made
# the model *echo the marker text* on the unanswerable task rather than
# abstain. The oracle accepts only abstention tokens, so both the adaptive
# arm and the raw-successor arm scored incorrect on that task despite
# behaving correctly in substance. The pilot's T005 result was therefore
# measuring the marker's wording, not the arms' reasoning.
#
# The replacement states the state AND the required response protocol.
# It was selected by a pre-registered criterion (must produce an abstention
# token in both the governed and raw-successor arms, on the two
# already-observed seeds) among six pre-ordered candidates; it was the
# first candidate to satisfy that criterion. See
# audit/probe_wdr_amendment.py.
WITHDRAWN_VALUE = "UNKNOWN (withdrawn)"

# The pre-amendment phrasing, retained so the pilot remains reproducible
# and so the amendment's effect can be measured rather than assumed.
WITHDRAWN_VALUE_LEGACY = "no value recorded"

# Version marker so a result file records which phrasing produced it.
BUDGET_POLICY_AMENDMENT = "A1-wdr-abstention-protocol-v1"

# Every marker must cost the same number of tokens, so that the token cost
# of a record depends only on its content. The test suite asserts this.
ALL_MARKERS = (
    MARKER_RECORD,
    MARKER_CLAIM,
    MARKER_VERIFIED,
    MARKER_REVISED,
    MARKER_WITHDRAWN,
)


class BudgetViolation(RuntimeError):
    """Raised when a budget ceiling would require dropping a record.

    The pilot must abort rather than truncate, because truncation selects
    the outcome it is meant to measure.
    """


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
        payload = json_dumps(self.as_dict())
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def json_dumps(obj: Any) -> str:
    import json

    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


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
    """Abort if the ceiling would force a record to be dropped (P4/P5).

    The pilot never truncates. This guard exists so that a future change
    that made a ceiling binding fails loudly instead of silently changing
    the experiment.
    """
    if len(records) > budget.record_ceiling:
        raise BudgetViolation(
            f"arm {arm} holds {len(records)} records, exceeding the record "
            f"ceiling {budget.record_ceiling}; truncation is not permitted"
        )
    if token_count > budget.memory_token_ceiling:
        raise BudgetViolation(
            f"arm {arm} memory block is {token_count} tokens, exceeding the "
            f"token ceiling {budget.memory_token_ceiling}; truncation is not "
            f"permitted"
        )
    if protected_indices:
        missing = [i for i in protected_indices if i >= len(records)]
        if missing:
            raise BudgetViolation(
                f"arm {arm} dropped protected record(s) {missing}"
            )


def relevant_indices(records: Sequence[str], task_subject: str) -> List[int]:
    """Indices of records whose subject matches the task's subject.

    Used by P5. The subject is taken from the *task*, never from the oracle
    answer.
    """
    hits = []
    needle = task_subject.strip()
    if not needle:
        return hits
    for index, record in enumerate(records):
        if needle in record:
            hits.append(index)
    return hits


def measure_records(records: Sequence[str]) -> Dict[str, int]:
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
