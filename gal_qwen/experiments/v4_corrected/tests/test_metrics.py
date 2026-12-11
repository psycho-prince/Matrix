"""Stage 4 — metric arithmetic tests with controlled outcomes.

The old v4 runner computed ``completion_rate = (valid + empty + infra) /
total``, which is 1.0 by construction. These tests pin the correct
definitions and the task-accounting identity.
"""

import pytest

from gal_qwen.experiments.v4_corrected.metrics import (
    STATUS_EMPTY,
    STATUS_INFRASTRUCTURE,
    STATUS_SCORED,
    compute_arm_metrics,
    score_exact_match,
    score_semantic_containment,
)


def _task_result(status, correct=False, answer=""):
    return {
        "task_id": "T001",
        "response": answer,
        "result_status": status,
        "correct": correct,
        "tokens_used": 10,
    }


def test_all_correct_gives_accuracy_one():
    results = [_task_result(STATUS_SCORED, True) for _ in range(5)]
    m = compute_arm_metrics(results, intended_tasks=5)
    assert m["exact_match_accuracy"] == 1.0
    assert m["total_correct"] == 5
    assert m["valid_responses"] == 5
    assert m["response_completion_rate"] == 1.0
    assert m["empty_response_rate"] == 0.0
    assert m["infrastructure_failure_rate"] == 0.0


def test_all_incorrect_gives_accuracy_zero():
    results = [_task_result(STATUS_SCORED, False) for _ in range(5)]
    m = compute_arm_metrics(results, intended_tasks=5)
    assert m["exact_match_accuracy"] == 0.0
    assert m["valid_responses"] == 5
    assert m["response_completion_rate"] == 1.0


def test_empty_responses_are_excluded_from_accuracy_denominator():
    results = [
        _task_result(STATUS_SCORED, True),
        _task_result(STATUS_SCORED, True),
        _task_result(STATUS_EMPTY),
        _task_result(STATUS_EMPTY),
    ]
    m = compute_arm_metrics(results, intended_tasks=4)
    assert m["exact_match_accuracy"] == 1.0
    assert m["valid_responses"] == 2
    assert m["empty_responses"] == 2
    assert m["response_completion_rate"] == 0.5
    assert m["empty_response_rate"] == 0.5


def test_infrastructure_failures_are_excluded_from_accuracy_denominator():
    results = [
        _task_result(STATUS_SCORED, True),
        _task_result(STATUS_INFRASTRUCTURE),
        _task_result(STATUS_INFRASTRUCTURE),
        _task_result(STATUS_INFRASTRUCTURE),
    ]
    m = compute_arm_metrics(results, intended_tasks=4)
    assert m["exact_match_accuracy"] == 1.0
    assert m["valid_responses"] == 1
    assert m["infrastructure_failures"] == 3
    assert m["infrastructure_failure_rate"] == 0.75
    assert m["response_completion_rate"] == 0.25


def test_zero_valid_responses_gives_zero_accuracy_not_a_crash():
    results = [
        _task_result(STATUS_EMPTY),
        _task_result(STATUS_INFRASTRUCTURE),
    ]
    m = compute_arm_metrics(results, intended_tasks=2)
    assert m["exact_match_accuracy"] == 0.0
    assert m["valid_responses"] == 0
    assert m["accuracy_denominator"] == 0


def test_mixed_outcomes_produce_correct_rates():
    results = [
        _task_result(STATUS_SCORED, True),
        _task_result(STATUS_SCORED, False),
        _task_result(STATUS_EMPTY),
        _task_result(STATUS_INFRASTRUCTURE),
        _task_result(STATUS_SCORED, True),
    ]
    m = compute_arm_metrics(results, intended_tasks=5)
    assert m["total_correct"] == 2
    assert m["valid_responses"] == 3
    assert m["accuracy_denominator"] == 3
    assert m["exact_match_accuracy"] == pytest.approx(2 / 3)
    assert m["response_completion_rate"] == pytest.approx(3 / 5)
    assert m["empty_response_rate"] == pytest.approx(1 / 5)
    assert m["infrastructure_failure_rate"] == pytest.approx(1 / 5)


def test_task_accounting_identity_holds():
    results = [
        _task_result(STATUS_SCORED, True),
        _task_result(STATUS_EMPTY),
        _task_result(STATUS_INFRASTRUCTURE),
    ]
    m = compute_arm_metrics(results, intended_tasks=3)
    assert (
        m["valid_responses"]
        + m["empty_responses"]
        + m["infrastructure_failures"]
        == m["intended_tasks"]
    )


def test_intended_tasks_may_exceed_attempted_tasks():
    """A task that was never attempted still counts against the denominator."""
    results = [_task_result(STATUS_SCORED, True)]
    m = compute_arm_metrics(results, intended_tasks=5)
    assert m["intended_tasks"] == 5
    assert m["attempted_tasks"] == 1
    assert m["response_completion_rate"] == pytest.approx(0.2)
    assert (
        m["valid_responses"]
        + m["empty_responses"]
        + m["infrastructure_failures"]
        + m["unattempted_tasks"]
        == m["intended_tasks"]
    )


def test_no_tasks_gives_zeroed_metrics():
    m = compute_arm_metrics([], intended_tasks=0)
    assert m["exact_match_accuracy"] == 0.0
    assert m["response_completion_rate"] == 0.0
    assert m["intended_tasks"] == 0


def test_exact_match_is_conservative():
    assert score_exact_match("radiant", {"radiant"}) is True
    assert score_exact_match("Radiant", {"radiant"}) is True
    assert score_exact_match("  radiant  ", {"radiant"}) is True
    assert score_exact_match("radiant.", {"radiant"}) is True
    assert score_exact_match("the property is radiant", {"radiant"}) is False
    assert score_exact_match("radiant material", {"radiant"}) is False
    assert score_exact_match("", {"radiant"}) is False


def test_exact_match_handles_abstention_sets():
    # Exact match is strict: only a listed canonical token scores.
    assert score_exact_match("UNKNOWN", {"unknown", "insufficient information"}) is True
    assert score_exact_match("insufficient information", {"unknown"}) is False
    assert score_exact_match("radiant", {"unknown"}) is False
    # The full abstention set (as used by the dataset) accepts any listed token.
    full = {"unknown", "unanswerable", "insufficient information"}
    assert score_exact_match("insufficient information", full) is True
    assert score_exact_match("unanswerable", full) is True


def test_semantic_containment_is_reported_separately():
    assert score_semantic_containment("the property is radiant", {"radiant"}) is True
    assert score_semantic_containment("radiant", {"radiant"}) is True
    assert score_semantic_containment("luminous", {"radiant"}) is False
    assert score_semantic_containment("", {"radiant"}) is False
