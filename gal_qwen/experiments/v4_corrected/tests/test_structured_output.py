"""Stage 6b — structured-output handling and per-task-type reporting.

Two things the smoke test exposed and that must be pinned by tests:

1. The model must be constrained to a JSON schema so its answer is
   machine-readable rather than a truncated paragraph.
2. A per-task-type breakdown is mandatory. Arm A has no memory, so it
   abstains on the unanswerable task — which scores as correct. Without a
   per-type breakdown an arm's aggregate accuracy can be inflated by the
   abstention task, hiding a failure on the tasks that matter.
"""

import json

import pytest

from gal_qwen.experiments.v4_corrected import runner as runner_module
from gal_qwen.experiments.v4_corrected.metrics import (
    STATUS_EMPTY,
    STATUS_INFRASTRUCTURE,
    STATUS_SCORED,
    STATUS_UNPARSEABLE,
    compute_arm_metrics,
    compute_task_type_breakdown,
)
from gal_qwen.experiments.v4_corrected.runner import (
    ANSWER_SCHEMA,
    InferenceConfig,
    run_five_arm_experiment,
)


class StubResponse:
    def __init__(self, content, eval_count=7, prompt_eval_count=11):
        self.message = type("M", (), {"content": content, "thinking": ""})()
        self.eval_count = eval_count
        self.prompt_eval_count = prompt_eval_count
        self.done = True
        self.done_reason = "stop"


def test_answer_schema_is_valid_json_schema():
    assert ANSWER_SCHEMA["type"] == "object"
    assert ANSWER_SCHEMA["properties"]["answer"]["type"] == "string"
    assert ANSWER_SCHEMA["required"] == ["answer"]
    assert ANSWER_SCHEMA["additionalProperties"] is False


def test_runner_passes_the_json_schema_to_the_model(monkeypatch):
    captured = {}

    def fake_call(model, messages, options, think, format=None, **kwargs):
        captured["format"] = format
        return StubResponse(json.dumps({"answer": "dormant"}))

    monkeypatch.setattr(runner_module, "ollama_chat", fake_call)
    run_five_arm_experiment(7300, model_name="stub-model", persist=False)

    assert captured["format"] == ANSWER_SCHEMA


def test_valid_json_is_parsed_into_the_answer(monkeypatch):
    def fake_call(model, messages, options, think, format=None, **kwargs):
        return StubResponse(json.dumps({"answer": "dormant"}))

    monkeypatch.setattr(runner_module, "ollama_chat", fake_call)
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)

    for arm in result["arm_results"]:
        for task in arm["task_results"]:
            assert task["response"] == "dormant"


def test_unparseable_output_is_its_own_status_not_an_empty_response(monkeypatch):
    """A non-empty but unreadable response must not be mislabelled as empty."""

    def fake_call(model, messages, options, think, format=None, **kwargs):
        return StubResponse("I think the answer is probably dormant")

    monkeypatch.setattr(runner_module, "ollama_chat", fake_call)
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)

    for arm in result["arm_results"]:
        assert arm["unparseable_responses"] > 0
        assert arm["empty_responses"] == 0
        assert arm["valid_responses"] == 0
        assert arm["exact_match_accuracy"] == 0.0


def test_task_accounting_includes_the_unparseable_bucket():
    results = [
        {"task_id": "T1", "result_status": STATUS_SCORED, "correct": True, "tokens_used": 1},
        {"task_id": "T2", "result_status": STATUS_UNPARSEABLE, "correct": False, "tokens_used": 1},
        {"task_id": "T3", "result_status": STATUS_EMPTY, "correct": False, "tokens_used": 1},
        {"task_id": "T4", "result_status": STATUS_INFRASTRUCTURE, "correct": False, "tokens_used": 1},
    ]
    m = compute_arm_metrics(results, intended_tasks=4)
    assert (
        m["valid_responses"]
        + m["unparseable_responses"]
        + m["empty_responses"]
        + m["infrastructure_failures"]
        == m["intended_tasks"]
    )


def test_per_task_type_breakdown_is_present_for_every_arm(monkeypatch):
    def fake_call(model, messages, options, think, format=None, **kwargs):
        return StubResponse(json.dumps({"answer": "dormant"}))

    monkeypatch.setattr(runner_module, "ollama_chat", fake_call)
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)

    for arm in result["arm_results"]:
        breakdown = arm["by_task_type"]
        assert breakdown, "every arm must report a per-task-type breakdown"
        for task_type, stats in breakdown.items():
            assert stats["n_tasks"] > 0
            assert "exact_match_accuracy" in stats
            assert "response_completion_rate" in stats


def test_abstention_task_does_not_hide_a_failure_on_other_tasks(monkeypatch):
    """Arm A abstains on the unanswerable task. That must not inflate the
    aggregate score on the tasks where a memory actually helps."""
    answers = {
        "T001": "UNKNOWN",
        "T002": "UNKNOWN",
        "T003": "UNKNOWN",
        "T004": "UNKNOWN",
        "T005": "UNKNOWN",
    }

    def fake_call(model, messages, options, think, format=None, **kwargs):
        content = messages[0]["content"]
        for task_id, answer in answers.items():
            if task_id in content:
                return StubResponse(json.dumps({"answer": answer}))
        return StubResponse(json.dumps({"answer": "UNKNOWN"}))

    monkeypatch.setattr(runner_module, "ollama_chat", fake_call)
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)

    arm_a = next(a for a in result["arm_results"] if a["arm"].startswith("A_"))
    unanswerable = arm_a["by_task_type"]["unanswerable"]
    direct = arm_a["by_task_type"]["direct_recall"]

    assert unanswerable["exact_match_accuracy"] == 1.0
    assert direct["exact_match_accuracy"] == 0.0
    # The aggregate must reflect that the arm only got the abstention task.
    assert arm_a["exact_match_accuracy"] < 1.0


def test_inference_config_records_the_schema_flag(monkeypatch):
    monkeypatch.setattr(
        runner_module, "ollama_chat",
        lambda **kw: StubResponse(json.dumps({"answer": "x"})),
    )
    result = run_five_arm_experiment(7300, model_name="stub-model", persist=False)
    assert result["inference_config"]["think"] is False
    assert result["inference_config"]["structured_output"] is True
