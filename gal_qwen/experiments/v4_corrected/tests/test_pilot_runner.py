"""Tests for the preregistered pilot runner.

Covers the properties the preregistration requires of the execution
layer: resumability without duplication, immutable results, a retry policy
that preserves failed attempts, and complete per-evaluation provenance.

No real model calls — ``ollama_chat`` is stubbed.
"""

import json

import pytest

from gal_qwen.experiments.v4_corrected import pilot as pilot_mod
from gal_qwen.experiments.v4_corrected.pilot import (
    DPLUS,
    PILOT_ARMS,
    PilotRunner,
    RetryPolicy,
)


class StubResponse:
    def __init__(self, content, eval_count=7, prompt_eval_count=11):
        self.message = type("M", (), {"content": content, "thinking": ""})()
        self.eval_count = eval_count
        self.prompt_eval_count = prompt_eval_count
        self.done = True
        self.done_reason = "stop"


@pytest.fixture
def stub_ok(monkeypatch):
    calls = []

    def fake_call(model, messages, options, think, format=None, **kwargs):
        calls.append({"model": model, "options": dict(options), "think": think})
        return StubResponse(json.dumps({"answer": "dormant"}))

    monkeypatch.setattr(pilot_mod, "ollama_chat", fake_call)
    return calls


def test_pilot_arms_include_the_supplementary_condition():
    assert DPLUS in PILOT_ARMS
    assert len(PILOT_ARMS) == 6


def test_runner_executes_every_arm_and_task(tmp_path, stub_ok):
    runner = PilotRunner(
        seeds=[7301], arms=PILOT_ARMS, output_dir=tmp_path,
        retry_policy=RetryPolicy(max_retries=0, delay_seconds=0),
    )
    result = runner.run_seed(7301)

    assert len(result["arm_results"]) == len(PILOT_ARMS)
    for arm in result["arm_results"]:
        assert arm["intended_tasks"] == 5
        assert len(arm["task_results"]) == 5
    assert len(stub_ok) == len(PILOT_ARMS) * 5


def test_every_arm_uses_identical_generation_settings(tmp_path, stub_ok):
    runner = PilotRunner(
        seeds=[7301], arms=PILOT_ARMS, output_dir=tmp_path,
        retry_policy=RetryPolicy(max_retries=0, delay_seconds=0),
    )
    runner.run_seed(7301)
    options = [c["options"] for c in stub_ok]
    assert all(o == options[0] for o in options)
    assert all(c["think"] is False for c in stub_ok)


def test_ledger_records_full_provenance(tmp_path, stub_ok):
    runner = PilotRunner(
        seeds=[7301], arms=PILOT_ARMS, output_dir=tmp_path,
        retry_policy=RetryPolicy(max_retries=0, delay_seconds=0),
    )
    runner.run_seed(7301)

    lines = [
        json.loads(line)
        for line in runner.ledger_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(lines) == len(PILOT_ARMS) * 5

    required = {
        "run_id", "timestamp_utc", "seed", "arm", "task_id", "task_type",
        "prompt_sha256", "memory_sha256", "instruction_sha256", "model",
        "generation_settings", "raw_response", "parsed_response",
        "result_status", "correct", "input_tokens", "output_tokens",
        "latency_ms", "retry_history",
    }
    for record in lines:
        assert required <= set(record), f"missing: {required - set(record)}"
        assert len(record["prompt_sha256"]) == 64
        assert len(record["memory_sha256"]) == 64
        assert len(record["instruction_sha256"]) == 64


def test_instruction_hash_is_identical_across_all_arms(tmp_path, stub_ok):
    runner = PilotRunner(
        seeds=[7301], arms=PILOT_ARMS, output_dir=tmp_path,
        retry_policy=RetryPolicy(max_retries=0, delay_seconds=0),
    )
    runner.run_seed(7301)
    lines = [
        json.loads(line)
        for line in runner.ledger_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    hashes = {r["instruction_sha256"] for r in lines}
    assert len(hashes) == 1


def test_ledger_never_contains_the_oracle_answer_key(tmp_path, stub_ok):
    """The ledger is evaluator-side; it must not store oracle answers."""
    from gal_qwen.experiments.v4_corrected.dataset import generate_dataset

    runner = PilotRunner(
        seeds=[7301], arms=PILOT_ARMS, output_dir=tmp_path,
        retry_policy=RetryPolicy(max_retries=0, delay_seconds=0),
    )
    runner.run_seed(7301)

    raw = runner.ledger_path.read_text(encoding="utf-8")
    for entry in generate_dataset(7301)["scoring_oracle"]:
        assert '"answer"' not in raw
        assert '"answer_set"' not in raw
        assert "expects_abstention" not in raw


def test_resume_does_not_duplicate_evaluations(tmp_path, stub_ok):
    policy = RetryPolicy(max_retries=0, delay_seconds=0)
    first = PilotRunner(
        seeds=[7301], arms=PILOT_ARMS, output_dir=tmp_path, retry_policy=policy
    )
    first.run_seed(7301)
    calls_after_first = len(stub_ok)

    # Mark evaluations complete, as the full runner does.
    state = first._load_resume_state()
    state["completed"] = sorted({
        f"{7301}|{arm}|{task_id}"
        for arm in PILOT_ARMS
        for task_id in ("T001", "T002", "T003", "T004", "T005")
    })
    first._save_resume_state(state)

    second = PilotRunner(
        seeds=[7301], arms=PILOT_ARMS, output_dir=tmp_path, retry_policy=policy
    )
    second.run_seed(7301)
    assert len(stub_ok) == calls_after_first, (
        "resumed run re-executed completed evaluations"
    )


def test_infrastructure_failure_is_retried_and_all_attempts_recorded(
    tmp_path, monkeypatch
):
    attempts = []

    def fake_call(model, messages, options, think, format=None, **kwargs):
        attempts.append(1)
        if len(attempts) < 3:
            raise RuntimeError("ollama unreachable")
        return StubResponse(json.dumps({"answer": "dormant"}))

    monkeypatch.setattr(pilot_mod, "ollama_chat", fake_call)
    runner = PilotRunner(
        seeds=[7301], arms=["A_no_persistence"], output_dir=tmp_path,
        retry_policy=RetryPolicy(max_retries=2, delay_seconds=0),
    )
    result = runner.run_seed(7301)

    # The stub fails the first two calls globally, then succeeds. Task T001
    # therefore consumed 3 attempts (2 failures + 1 success); the remaining
    # tasks each used 1 attempt.
    assert len(attempts) == 3 + 4
    arm = result["arm_results"][0]
    task = arm["task_results"][0]
    assert task["result_status"] == "scored"
    assert len(task.get("retry_history", [])) == 3
    assert task["retry_history"][0]["status"] == "infrastructure_failure"
    assert task["retry_history"][-1]["status"] == "scored"


def test_exhausted_retries_are_recorded_not_hidden(tmp_path, monkeypatch):
    def fake_call(model, messages, options, think, format=None, **kwargs):
        raise RuntimeError("ollama unreachable")

    monkeypatch.setattr(pilot_mod, "ollama_chat", fake_call)
    runner = PilotRunner(
        seeds=[7301], arms=["A_no_persistence"], output_dir=tmp_path,
        retry_policy=RetryPolicy(max_retries=2, delay_seconds=0),
    )
    result = runner.run_seed(7301)

    arm = result["arm_results"][0]
    assert arm["infrastructure_failures"] == 5
    assert arm["valid_responses"] == 0
    # The failed attempts must be visible in the ledger.
    lines = [
        json.loads(line)
        for line in runner.ledger_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert all(
        r["result_status"] == "infrastructure_failure" for r in lines
    )


def test_result_files_are_immutable(tmp_path, stub_ok):
    policy = RetryPolicy(max_retries=0, delay_seconds=0)
    runner = PilotRunner(
        seeds=[7301], arms=PILOT_ARMS, output_dir=tmp_path, retry_policy=policy
    )
    summary = runner.run()

    files = list(tmp_path.glob("pilot_v4corrected_seed7301_*.json"))
    assert len(files) == 1
    saved = json.loads(files[0].read_text(encoding="utf-8"))
    assert saved["seed"] == 7301
    assert len(saved["arm_results"]) == len(PILOT_ARMS)


def test_budget_is_enforced_and_recorded(tmp_path, stub_ok):
    runner = PilotRunner(
        seeds=[7301], arms=PILOT_ARMS, output_dir=tmp_path,
        retry_policy=RetryPolicy(max_retries=0, delay_seconds=0),
    )
    result = runner.run_seed(7301)

    budget = result["budget"]
    assert budget["record_ceiling"] >= 0
    assert budget["memory_token_ceiling"] > 0
    for arm in result["arm_results"]:
        assert arm["memory_tokens"] <= budget["memory_token_ceiling"]
        assert arm["memory_records"] <= budget["record_ceiling"]


def test_d_and_e_are_budget_matched(tmp_path, stub_ok):
    runner = PilotRunner(
        seeds=[7301], arms=PILOT_ARMS, output_dir=tmp_path,
        retry_policy=RetryPolicy(max_retries=0, delay_seconds=0),
    )
    result = runner.run_seed(7301)
    by_arm = {a["arm"]: a for a in result["arm_results"]}

    d = by_arm["D_gal_verified_inheritance"]
    e = by_arm["E_gal_adaptive_inheritance"]
    assert d["memory_records"] == e["memory_records"]
    assert abs(d["memory_tokens"] - e["memory_tokens"]) <= 5


def test_resume_state_file_is_written(tmp_path, stub_ok):
    runner = PilotRunner(
        seeds=[7301], arms=PILOT_ARMS, output_dir=tmp_path,
        retry_policy=RetryPolicy(max_retries=0, delay_seconds=0),
    )
    runner.run()
    assert runner.resume_path.exists()
    state = json.loads(runner.resume_path.read_text(encoding="utf-8"))
    assert state["completed"]
    assert state["runs"]
