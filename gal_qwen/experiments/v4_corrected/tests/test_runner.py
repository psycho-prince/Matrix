"""Stage 6a — runner behaviour tests with a stubbed model.

No real inference happens here. These tests pin the parts of the runner that
matter scientifically: identical inference parameters across arms, identical
task lists, correct status accounting, and result persistence.
"""

import json

import pytest

from gal_qwen.experiments.v4_corrected import runner as runner_module
from gal_qwen.experiments.v4_corrected.runner import (
    InferenceConfig,
    run_five_arm_experiment,
)


class StubResponse:
    """Minimal stand-in for an ollama chat response."""

    def __init__(self, content, eval_count=7, prompt_eval_count=11):
        self.message = type("M", (), {"content": content, "thinking": ""})()
        self.eval_count = eval_count
        self.prompt_eval_count = prompt_eval_count
        self.done = True
        self.done_reason = "stop"


@pytest.fixture
def captured_calls(monkeypatch):
    calls = []

    def fake_call(model, messages, options, think, format=None, **kwargs):
        calls.append({
            "model": model,
            "messages": messages,
            "options": dict(options),
            "think": think,
            "format": format,
        })
        return StubResponse("radiant")

    monkeypatch.setattr(runner_module, "ollama_chat", fake_call)
    return calls


def test_every_arm_uses_identical_inference_parameters(captured_calls):
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)

    assert len(result["arm_results"]) == 5
    assert captured_calls, "no inference calls were made"

    options = [c["options"] for c in captured_calls]
    assert all(o == options[0] for o in options), (
        "arms used different inference options — the comparison is invalid"
    )
    assert all(c["model"] == "stub-model" for c in captured_calls)
    assert all(c["think"] is False for c in captured_calls), (
        "Qwen3 is a thinking model; think=False is required for non-empty content"
    )


def test_every_arm_receives_the_same_task_list(captured_calls):
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)

    per_arm = {}
    for arm in result["arm_results"]:
        per_arm[arm["arm"]] = [t["task_id"] for t in arm["task_results"]]

    task_lists = list(per_arm.values())
    assert all(t == task_lists[0] for t in task_lists), (
        "arms received different task lists"
    )


def test_all_arms_make_the_same_number_of_calls(captured_calls):
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)
    expected = 5 * len(result["arm_results"][0]["task_results"])
    assert len(captured_calls) == expected


def test_inference_config_is_recorded_in_the_result(captured_calls):
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)
    config = result["inference_config"]
    assert config["model"] == "stub-model"
    assert config["temperature"] == 0.0
    assert config["num_predict"] > 0
    assert config["think"] is False


def test_empty_response_is_not_scored_as_incorrect(monkeypatch):
    def fake_call(model, messages, options, think, format=None, **kwargs):
        return StubResponse("   ")

    monkeypatch.setattr(runner_module, "ollama_chat", fake_call)
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)

    for arm in result["arm_results"]:
        assert arm["empty_responses"] > 0
        assert arm["exact_match_accuracy"] == 0.0
        assert arm["accuracy_denominator"] == 0


def test_infrastructure_failure_is_recorded_separately(monkeypatch):
    def fake_call(model, messages, options, think, format=None, **kwargs):
        raise RuntimeError("ollama unreachable")

    monkeypatch.setattr(runner_module, "ollama_chat", fake_call)
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)

    for arm in result["arm_results"]:
        assert arm["infrastructure_failures"] == arm["intended_tasks"]
        assert arm["valid_responses"] == 0
        assert arm["exact_match_accuracy"] == 0.0
        assert arm["infrastructure_failure_rate"] == 1.0


def test_result_is_written_to_a_unique_file(tmp_path):
    result = run_five_arm_experiment(
        7300, model_name="stub-model", output_dir=tmp_path, persist=True
    )
    files = list(tmp_path.glob("*.json"))
    assert len(files) == 1
    saved = json.loads(files[0].read_text(encoding="utf-8"))
    assert saved["run_id"] == result["run_id"]
    assert len(saved["arm_results"]) == 5


def test_two_runs_produce_two_files(tmp_path):
    run_five_arm_experiment(7300, model_name="stub-model", output_dir=tmp_path, persist=True)
    run_five_arm_experiment(7300, model_name="stub-model", output_dir=tmp_path, persist=True)
    assert len(list(tmp_path.glob("*.json"))) == 2


def test_run_id_is_unique_across_runs():
    a = run_five_arm_experiment(7300, model_name="stub-model", persist=False)
    b = run_five_arm_experiment(7300, model_name="stub-model", persist=False)
    assert a["run_id"] != b["run_id"]


def test_leakage_audit_is_recorded(captured_calls):
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)
    findings = result["leakage_findings"]
    assert any(f["leakage_type"] == "acceptance_met" for f in findings)


def test_dataset_validation_failure_aborts_before_inference(monkeypatch):
    """A contract violation must stop the run before any model call."""
    called = {"count": 0}

    def fake_call(model, messages, options, think, format=None, **kwargs):
        called["count"] += 1
        return StubResponse("radiant")

    monkeypatch.setattr(runner_module, "ollama_chat", fake_call)
    monkeypatch.setattr(
        runner_module,
        "validate_dataset",
        lambda dataset: [{"boom": "injected contract violation"}],
    )

    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)
    assert result["status"] == "aborted_validation_failed"
    assert result["validation_errors"]
    assert called["count"] == 0


def test_memory_provenance_is_recorded_per_arm(captured_calls):
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)
    for arm in result["arm_results"]:
        assert arm["memory"]["arm"] == arm["arm"]
        assert arm["memory"]["memory_policy"]
        assert "n_memory_items" in arm["memory"]


def test_arm_e_records_the_adaptation_transition(captured_calls):
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)
    arm_e = next(a for a in result["arm_results"] if a["arm"].startswith("E_"))
    transition = arm_e["adaptation_transition"]
    assert transition["n_revised"] >= 1
    assert transition["n_invalidated"] >= 1
    assert transition["log"]


def test_arm_d_has_no_adaptation_transition(captured_calls):
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)
    arm_d = next(a for a in result["arm_results"] if a["arm"].startswith("D_"))
    assert arm_d.get("adaptation_transition") is None
