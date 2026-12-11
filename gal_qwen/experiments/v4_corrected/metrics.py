"""GAL Protocol 2.2 corrected — metrics.

Two scoring methods are computed and reported separately:

``exact_match``       the normalized response string equals a canonical oracle
                      answer. Conservative: no credit for a paraphrase.
``semantic_containment`` the normalized response contains an oracle answer as
                      a whole-word span. Reported separately, never merged
                      into the primary metric.

Model performance and system reliability are kept apart:

* ``exact_match_accuracy``  correct / valid non-empty responses
* ``response_completion_rate``  valid non-empty responses / intended tasks
* ``empty_response_rate``   empty responses / intended tasks
* ``infrastructure_failure_rate`` infrastructure failures / intended tasks

Task accounting identity::

    valid + empty + infrastructure + unattempted == intended
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Sequence

STATUS_SCORED = "scored"
STATUS_EMPTY = "empty_response"
STATUS_UNPARSEABLE = "unparseable_response"
STATUS_INFRASTRUCTURE = "infrastructure_failure"
STATUS_UNATTEMPTED = "unattempted"


# ---------------------------------------------------------------------------
# answer normalization
# ---------------------------------------------------------------------------

def canonical_answer(value: Any) -> str:
    """Lowercase, strip punctuation, collapse whitespace."""
    text = str(value or "").strip().lower()
    text = re.sub(r"[^a-z0-9\s\-]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _normalized_set(answers: Iterable[Any]) -> set:
    return {canonical_answer(a) for a in answers if canonical_answer(a)}


# ---------------------------------------------------------------------------
# scoring
# ---------------------------------------------------------------------------

def score_exact_match(response: Any, answer_set: Iterable[Any]) -> bool:
    """Conservative exact match. ``True`` only on a whole-string equality."""
    candidates = _normalized_set(answer_set)
    if not candidates:
        return False
    return canonical_answer(response) in candidates


def score_semantic_containment(response: Any, answer_set: Iterable[Any]) -> bool:
    """Whole-word containment. Reported separately from exact match."""
    candidates = _normalized_set(answer_set)
    if not candidates:
        return False
    haystack = f" {canonical_answer(response)} "
    for candidate in candidates:
        if f" {candidate} " in haystack:
            return True
    return False


# ---------------------------------------------------------------------------
# aggregate metrics
# ---------------------------------------------------------------------------

def compute_arm_metrics(
    task_results: Sequence[Dict[str, Any]],
    intended_tasks: int,
) -> Dict[str, Any]:
    """Aggregate per-task outcomes into the arm's metric block.

    ``intended_tasks`` is the number of tasks the protocol says should be
    attempted. It is normally equal to ``len(task_results)`` but is a
    separate parameter so that an interrupted run is not silently reported as
    complete.
    """
    results = list(task_results)

    valid = sum(1 for r in results if r.get("result_status") == STATUS_SCORED)
    empty = sum(1 for r in results if r.get("result_status") == STATUS_EMPTY)
    unparseable = sum(
        1 for r in results if r.get("result_status") == STATUS_UNPARSEABLE
    )
    infra = sum(1 for r in results if r.get("result_status") == STATUS_INFRASTRUCTURE)
    correct = sum(1 for r in results if r.get("result_status") == STATUS_SCORED and r.get("correct"))
    semantic_correct = sum(
        1 for r in results
        if r.get("result_status") == STATUS_SCORED and r.get("semantic_correct")
    )
    tokens = sum(int(r.get("tokens_used") or 0) for r in results)

    intended = int(intended_tasks)
    attempted = len(results)
    unattempted = max(0, intended - attempted)

    def _rate(numerator: int) -> float:
        return (numerator / intended) if intended else 0.0

    return {
        "intended_tasks": intended,
        "attempted_tasks": attempted,
        "unattempted_tasks": unattempted,
        "valid_responses": valid,
        "unparseable_responses": unparseable,
        "empty_responses": empty,
        "infrastructure_failures": infra,
        "total_correct": correct,
        "accuracy_denominator": valid,
        "exact_match_accuracy": (correct / valid) if valid else 0.0,
        "semantic_containment_correct": semantic_correct,
        "semantic_containment_accuracy": (semantic_correct / valid) if valid else 0.0,
        "response_completion_rate": _rate(valid),
        "unparseable_response_rate": _rate(unparseable),
        "empty_response_rate": _rate(empty),
        "infrastructure_failure_rate": _rate(infra),
        "tokens_total": tokens,
    }


def compare_arms(arm_results: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Summarize cross-arm differences.

    The comparison is descriptive only. No superiority claim is made here —
    that requires the paired-seed analysis over a pre-registered primary
    outcome.
    """
    by_arm = {a["arm"]: a for a in arm_results}
    accuracies = {name: a.get("exact_match_accuracy", 0.0) for name, a in by_arm.items()}

    best = max(accuracies, key=lambda k: accuracies[k]) if accuracies else None
    return {
        "exact_match_accuracy_by_arm": accuracies,
        "best_arm_by_exact_match": best,
        "note": (
            "Descriptive comparison only. A superiority claim requires "
            "paired-seed analysis against a pre-registered primary outcome."
        ),
    }


def compute_task_type_breakdown(
    task_results: Sequence[Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """Break an arm's results down by task type.

    Required because an arm with no memory abstains on the unanswerable task
    and scores that task as correct. The aggregate accuracy alone would
    therefore overstate such an arm. The breakdown keeps the informative
    failure visible.
    """
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for result in task_results:
        task_type = result.get("task_type") or "unknown"
        grouped.setdefault(task_type, []).append(result)

    breakdown: Dict[str, Dict[str, Any]] = {}
    for task_type, results in grouped.items():
        stats = compute_arm_metrics(results, intended_tasks=len(results))
        breakdown[task_type] = {
            "n_tasks": len(results),
            "total_correct": stats["total_correct"],
            "exact_match_accuracy": stats["exact_match_accuracy"],
            "semantic_containment_accuracy": stats["semantic_containment_accuracy"],
            "response_completion_rate": stats["response_completion_rate"],
            "empty_response_rate": stats["empty_response_rate"],
            "unparseable_response_rate": stats["unparseable_response_rate"],
            "infrastructure_failure_rate": stats["infrastructure_failure_rate"],
        }
    return breakdown
