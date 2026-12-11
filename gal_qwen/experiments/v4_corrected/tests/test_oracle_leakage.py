"""Stage 3b — oracle leakage tests.

Oracle isolation is architectural: the answer key must not be reachable from
anything the model sees. These tests inspect the actual prompts that would be
sent, not just the data structures.
"""

import pytest

from gal_qwen.experiments.v4_corrected.arms import (
    ARM_NAMES,
    build_arm_context,
    build_prompt,
)
from gal_qwen.experiments.v4_corrected.dataset import generate_dataset
from gal_qwen.experiments.v4_corrected.leakage import audit_leakage
from gal_qwen.experiments.v4_corrected.memory import (
    adapt_to_successor_environment,
    inherit_verified,
)


@pytest.fixture(scope="module")
def dataset():
    return generate_dataset(7300)


@pytest.fixture(scope="module")
def store(dataset):
    return inherit_verified(dataset["verification"])


@pytest.fixture(scope="module")
def transition(store, dataset):
    return adapt_to_successor_environment(store, dataset["successor_environment"])


def test_no_actual_leakage(dataset, store, transition):
    findings = audit_leakage(dataset, store, transition)
    actual = [f for f in findings if f["leakage_type"] == "actual"]
    assert actual == [], f"actual answer leakage detected: {actual}"


def test_audit_reports_an_acceptance_criterion(dataset, store, transition):
    findings = audit_leakage(dataset, store, transition)
    assert any(f["leakage_type"] == "acceptance_met" for f in findings)


def test_prompts_never_contain_oracle_metadata(dataset, store, transition):
    for task in dataset["tasks"]:
        for arm in ARM_NAMES:
            ctx = build_arm_context(arm, dataset, store, transition)
            prompt = build_prompt(arm, task, ctx)
            lowered = prompt.lower()
            for forbidden in ("scoring_oracle", "answer_set", "oracle", "expects_abstention"):
                assert forbidden not in lowered, (
                    f"arm {arm} prompt for {task['task_id']} leaks {forbidden!r}"
                )


def test_audit_detects_an_injected_leak():
    """The auditor must actually catch leakage, not just pass vacuously."""
    broken = generate_dataset(7300)
    broken["tasks"][0]["answer"] = "radiant"
    findings = audit_leakage(broken)
    actual = [f for f in findings if f["leakage_type"] == "actual"]
    assert actual, "auditor failed to detect an answer field injected into a task"


def test_audit_detects_an_injected_context_leak():
    broken = generate_dataset(7300)
    real_answer = broken["scoring_oracle"][0]["answer"]
    broken["acquisition"]["facts"][0]["fact_id"] = f"acq_Zorvium_{real_answer}_0"
    findings = audit_leakage(broken)
    actual = [f for f in findings if f["leakage_type"] == "actual"]
    assert actual, "auditor failed to detect an answer-bearing fact_id"


def test_structural_overlap_is_reported_but_not_counted_as_actual(
    dataset, store, transition
):
    findings = audit_leakage(dataset, store, transition)
    for finding in findings:
        if finding["leakage_type"] == "structural":
            assert finding.get("severity") == "low"
