import json
import pytest
from gal_qwen.experiments.v4.five_arm_runner_v4 import run_five_arm_experiment_v4

# Monkey‑patch the internal _run_task

def mock_run_task(msg, model_name="qwen3:4b-gal"):
    # deterministic: answer matches oracle 50% of time
    content = "The property is X"
    usage = {"eval_count": 11}
    infra = False
    return content, usage, infra


@pytest.fixture
def patched_run_task(monkeypatch):
    from gal_qwen.experiments.v4.five_arm_runner_v4 import _run_task
    monkeypatch.setattr("gal_qwen.experiments.v4.five_arm_runner_v4._run_task", mock_run_task)
    return


def test_metrics_structure_and_values(patched_run_task):
    result = run_five_arm_experiment_v4(7300)

    assert "run_id" in result
    assert len(result["arm_results"]) == 5

    for arm in result["arm_results"]:
        # all metrics are numeric
        assert isinstance(arm["mean_accuracy"], float)
        assert isinstance(arm["total_correct"], int)
        assert isinstance(arm["valid_responses"], int)
        assert isinstance(arm["empty_responses"], int)
        assert isinstance(arm["infrastructure_failures"], int)
        assert isinstance(arm["completion_rate"], float)
        # valid + empty + infra == total_tasks
        assert arm["valid_responses"] + arm["empty_responses"] + arm["infrastructure_failures"] == arm["total_tasks"]

    # run_id is a 32‑char hex string
    assert len(result["run_id"]) == 32
