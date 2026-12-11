# gal_qwen/experiments/v4/five_arm_runner_v4.py
"""GAL v4 five‑arm runner.

Supports:<br>
• Unique ``run_id`` (UUID4) embedded in all result keys.<br>
• Separate *valid*, *empty* and *infrastructure* counters.<br>
• Accuracy calculated only over valid scored responses.<br>
• Computes a *completion_rate* (hits + empties + infra) / total tasks.

The implementation is a light‑weight transcription of the v3 logic with the
above metric adjustments.  Real Ollama calls are *intentionally stub‑able* –
``_run_task`` can be monkey‑patched for unit testing.
"""

from __future__ import annotations

import uuid
import time
from typing import Dict, List, Any, Tuple, Optional

# ==========================================================================
#  – Internal helper – can be monkey‑patched by tests
# ==========================================================================

def _run_task(msg: dict, model_name: str = "qwen3:4b-gal") -> Tuple[str, Dict[str, int], bool]:
    """Run ```ollama.chat```.  Returns (content, usage, is_infra_error)."""
    # *** Real implementation is expected here ***
    # Import locally to avoid heavy weight in test env
    import ollama

    try:
        response = ollama.chat(model=model_name, messages=[msg])
        # normalise the response surface
        if hasattr(response, "message"):
            content = response.message.content
            eval_cnt = getattr(response, "eval_count", 0)
            prompt_cnt = getattr(response, "prompt_eval_count", 0)
        else:
            content = response.get("message", {}).get("content", "")
            eval_cnt = response.get("eval_count", 0)
            prompt_cnt = response.get("prompt_eval_count", 0)
        usage = {"eval_count": eval_cnt, "prompt_eval_count": prompt_cnt}
        return content, usage, False
    except Exception as e:  # pragma: no cover – only hit on infra errors
        return f"INFRASTRUCTURE_ERROR: {type(e).__name__}", {"eval_count": 0}, True

# ---------------------------------------------------------------------------
#  – Misc utilities
# ---------------------------------------------------------------------------

def _make_ollama_msg(question_id: str, question: str) -> dict:
    return {"role": "user", "content": question}


def _score_answer(response_text: str, qid: str, scoring_oracle: List[Dict]) -> int:
    if not response_text or not qid:
        return 0
    oracle = next(
        (item["answer"] for item in scoring_oracle if item["question_id"] == qid), None
    )
    if oracle is None:
        return 0
    resp = " ".join(response_text.lower().split())
    ans = " ".join(str(oracle).lower().split())
    return int(resp == ans)

# ---------------------------------------------------------------------------
#  – Arm runner – returns metrics + per‑task list
# ---------------------------------------------------------------------------

def _run_arm(
    acquisition: Dict,
    evaluation: Dict,
    scoring_oracle: List[Dict],
    arm_name: str,
    model_name: str = "qwen3:4b-gal",
) -> Tuple[List[Dict[str, Any]], float, int, int, int, int, float]:
    """Generic runner used by all five arms.

    Returns a tuple: (
        task_results,
        mean_accuracy,
        total_correct,
        valid_count,
        empty_count,
        infra_count,
        completion_rate,
    )
    """
    # Construct minimal per‑task list from the ground truth
    tasks = [
        {"question_id": t["question_id"], "question": t["question"]}
        for t in evaluation.get("ground_truth", [])
    ]

    task_results: List[Dict[str, Any]] = []

    for t in tasks:
        msg = _make_ollama_msg(t["question_id"], t["question"])
        content, usage, infra_failure = _run_task(msg, model_name=model_name)

        if infra_failure:
            status = "infrastructure_failure"
            accuracy = 0
        elif not content.strip():
            status = "empty_response"
            accuracy = 0
        else:
            status = "scored"
            accuracy = _score_answer(content, t["question_id"], scoring_oracle)

        task_results.append(
            {
                "question_id": t["question_id"],
                "response": content,
                "result_status": status,
                "accuracy": accuracy,
                "tokens_used": usage.get("eval_count", 0),
            }
        )

    valid_count = sum(r["result_status"] == "scored" for r in task_results)
    empty_count = sum(r["result_status"] == "empty_response" for r in task_results)
    infra_count = sum(r["result_status"] == "infrastructure_failure" for r in task_results)

    total_correct = sum(r["accuracy"] for r in task_results)
    mean_accuracy = total_correct / valid_count if valid_count else 0.0
    completion_rate = (
        (valid_count + empty_count + infra_count) / len(task_results)
        if task_results
        else 0.0
    )

    return (
        task_results,
        mean_accuracy,
        total_correct,
        valid_count,
        empty_count,
        infra_count,
        completion_rate,
    )

# ---------------------------------------------------------------------------
#  – Public entrypoint used by the script
# ---------------------------------------------------------------------------

def run_five_arm_experiment_v4(
    seed: int,
    run_id: Optional[str] = None,
    model_name: str = "qwen3:4b-gal",
) -> Dict[str, Any]:
    if run_id is None:
        run_id = uuid.uuid4().hex

    # 1. Generate, validate and audit before any inference.
    from gal_qwen.datasets.generator_v3 import generate_full_dataset_pipeline_v3
    from gal_qwen.datasets.leakage_auditor_v3 import detect_leakage_v3
    from gal_qwen.datasets.validation_v3 import validate_dataset

    r = generate_full_dataset_pipeline_v3(seed)
    validation_errors = validate_dataset(r)
    if validation_errors:
        return {
            "status": "aborted_validation_failed",
            "seed": seed,
            "run_id": run_id,
            "validation_errors": validation_errors,
            "leakage_findings": [],
            "arm_results": [],
        }

    leakage_findings = detect_leakage_v3(
        r["acquisition"], r["verification"], r["evaluation"], r["model_tasks"]
    )
    actual_leaks = [f for f in leakage_findings if f["leakage_type"] == "actual"]
    if actual_leaks:
        return {
            "status": "aborted_leakage_detected",
            "seed": seed,
            "run_id": run_id,
            "validation_errors": [],
            "leakage_findings": leakage_findings,
            "arm_results": [],
        }

    acquisition = r["acquisition"]
    verification = r["verification"]
    evaluation = r["evaluation"]
    model_tasks = r["model_tasks"]
    scoring_oracle = r["scoring_oracle"]

    # 2. Run all arms
    arm_a = _run_arm(acquisition, {"ground_truth": model_tasks}, scoring_oracle, "A_no_persistence", model_name)
    arm_b = _run_arm(verification, {"ground_truth": model_tasks}, scoring_oracle, "B_static_RAG", model_name)
    arm_c = _run_arm(acquisition, {"ground_truth": model_tasks}, scoring_oracle, "C_naive_copying", model_name)
    arm_d = _run_arm(verification, {"ground_truth": model_tasks}, scoring_oracle, "D_gal_verified_only", model_name)
    arm_e = _run_arm(verification, {"ground_truth": model_tasks}, scoring_oracle, "E_gal_adaptive_inheritance", model_name)

    arm_names = [
        "A_no_persistence",
        "B_static_RAG",
        "C_naive_copying",
        "D_gal_verified_only",
        "E_gal_adaptive_inheritance",
    ]
    arm_infos = [arm_a, arm_b, arm_c, arm_d, arm_e]

    arm_results = []
    for name, info in zip(arm_names, arm_infos):
        arm_results.append(
            {
                "arm": name,
                "mean_accuracy": info[1],
                "total_correct": info[2],
                "total_tasks": len(info[0]),
                "valid_responses": info[3],
                "empty_responses": info[4],
                "infrastructure_failures": info[5],
                "completion_rate": info[6],
                "task_results": info[0],
            }
        )

    result = {
        "status": "completed",
        "seed": seed,
        "run_id": run_id,
        "protocol_version": "2.1-fixed-pipeline-v4",
        "arm_results": arm_results,
        "validation_errors": [],
        "leakage_findings": leakage_findings,
    }

    return result

# End of file
