"""GAL Protocol 2.2 corrected — five-arm experiment runner.

Responsibilities:

1. Build the dataset and hard-gate on contract validation.
2. Derive generation-0 memory and the generation-1 adaptation transition.
3. Run all five arms with **identical** inference parameters and the
   **identical** task list — memory is the only independent variable.
4. Score with the private oracle, joined by ``task_id`` after inference.
5. Report model performance separately from system reliability.
6. Persist an immutable, uniquely named result record.

Qwen3 is a *thinking* model: without ``think=False`` every generated token
goes to ``message.thinking`` and ``message.content`` stays empty, which
produces a run of 100% empty responses. This runner sets ``think=False``
explicitly.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from gal_qwen.experiments.v4_corrected.arms import (
    ARM_NAMES,
    ARM_SPECS,
    build_arm_context,
    build_prompt,
)
from gal_qwen.experiments.v4_corrected.dataset import (
    PROTOCOL_VERSION,
    generate_dataset,
    join_oracle,
    validate_dataset,
)
from gal_qwen.experiments.v4_corrected.leakage import audit_leakage
from gal_qwen.experiments.v4_corrected.memory import (
    adapt_to_successor_environment,
    inherit_verified,
)
from gal_qwen.experiments.v4_corrected.metrics import (
    STATUS_EMPTY,
    STATUS_INFRASTRUCTURE,
    STATUS_SCORED,
    STATUS_UNPARSEABLE,
    compute_arm_metrics,
    compute_task_type_breakdown,
    compare_arms,
    score_exact_match,
    score_semantic_containment,
)
from gal_qwen.experiments.v4_corrected.persistence import (
    allocate_run_id,
    write_result,
)

DEFAULT_MODEL = "qwen3:4b-gal"
DEFAULT_RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"

# The model must return a machine-readable answer. Without a schema it
# produces prose that gets truncated at the token limit and cannot be scored.
ANSWER_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {"answer": {"type": "string"}},
    "required": ["answer"],
    "additionalProperties": False,
}


# ---------------------------------------------------------------------------
# inference
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class InferenceConfig:
    """Pre-registered inference parameters.

    Every arm receives exactly this configuration. The values are frozen
    here so that a change to one arm's settings is impossible.
    """

    model: str = DEFAULT_MODEL
    temperature: float = 0.0
    repeat_penalty: float = 1.0
    num_predict: int = 128
    top_p: float = 1.0
    seed: int = 42
    think: bool = False
    structured_output: bool = True

    def ollama_options(self) -> Dict[str, Any]:
        return {
            "temperature": self.temperature,
            "repeat_penalty": self.repeat_penalty,
            "num_predict": self.num_predict,
            "top_p": self.top_p,
            "seed": self.seed,
        }

    def as_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["think"] = self.think
        return data


def ollama_chat(model, messages, options, think, format=None, **kwargs):
    """Thin wrapper over ``ollama.chat`` — monkey-patched in tests."""
    import ollama

    return ollama.chat(
        model=model,
        messages=messages,
        options=options,
        think=think,
        format=format,
        **kwargs,
    )


def _parse_structured_answer(content: str) -> Optional[str]:
    """Extract the ``answer`` field from a JSON response.

    Returns ``None`` when the payload is not a usable JSON object with an
    ``answer`` string. The raw text is kept by the caller so that a
    non-empty but unparseable response is reported as *unparseable* rather
    than silently becoming an empty response.
    """
    import json

    text = (content or "").strip()
    if not text:
        return None

    try:
        parsed = json.loads(text)
    except (ValueError, TypeError):
        return None

    if not isinstance(parsed, dict):
        return None

    answer = parsed.get("answer")
    if not isinstance(answer, str):
        return None

    return answer.strip()


def _extract_content(response: Any) -> str:
    """Extract the final answer, excluding any thinking text."""
    if isinstance(response, str):
        content = response
    elif isinstance(response, dict):
        message = response.get("message", {}) or {}
        content = message.get("content", "") if isinstance(message, dict) else ""
    elif hasattr(response, "message") and response.message is not None:
        content = getattr(response.message, "content", "")
    else:
        content = getattr(response, "content", "")

    if not isinstance(content, str):
        return ""
    if "</think>" in content:
        content = content.rsplit("</think>", 1)[-1]
    return content.strip()


def _extract_counts(response: Any) -> Tuple[int, int]:
    eval_count = 0
    prompt_eval_count = 0
    if isinstance(response, dict):
        eval_count = response.get("eval_count") or 0
        prompt_eval_count = response.get("prompt_eval_count") or 0
    else:
        eval_count = getattr(response, "eval_count", 0) or 0
        prompt_eval_count = getattr(response, "prompt_eval_count", 0) or 0
    try:
        return int(eval_count), int(prompt_eval_count)
    except (TypeError, ValueError):
        return 0, 0


# ---------------------------------------------------------------------------
# single-task execution
# ---------------------------------------------------------------------------

def _run_task(
    prompt: str,
    config: InferenceConfig,
) -> Dict[str, Any]:
    """Execute one prompt and return a status-tagged result record."""
    message = {"role": "user", "content": prompt}
    started = time.time()

    call_kwargs = {
        "model": config.model,
        "messages": [message],
        "options": config.ollama_options(),
        "think": config.think,
    }
    if config.structured_output:
        call_kwargs["format"] = ANSWER_SCHEMA

    try:
        response = ollama_chat(**call_kwargs)
    except Exception as exc:
        return {
            "response": "",
            "result_status": STATUS_INFRASTRUCTURE,
            "correct": False,
            "semantic_correct": False,
            "tokens_used": 0,
            "prompt_tokens_used": 0,
            "latency_ms": int((time.time() - started) * 1000),
            "error": f"{type(exc).__name__}: {str(exc)[:200]}",
        }

    raw = _extract_content(response)
    eval_count, prompt_eval_count = _extract_counts(response)
    latency = int((time.time() - started) * 1000)

    if not raw.strip():
        return {
            "response": "",
            "raw_response": "",
            "result_status": STATUS_EMPTY,
            "correct": False,
            "semantic_correct": False,
            "tokens_used": eval_count,
            "prompt_tokens_used": prompt_eval_count,
            "latency_ms": latency,
            "error": None,
        }

    if config.structured_output:
        answer = _parse_structured_answer(raw)
        if answer is None:
            return {
                "response": "",
                "raw_response": raw,
                "result_status": STATUS_UNPARSEABLE,
                "correct": False,
                "semantic_correct": False,
                "tokens_used": eval_count,
                "prompt_tokens_used": prompt_eval_count,
                "latency_ms": latency,
                "error": "response was not a JSON object with an 'answer' field",
            }
        content = answer
    else:
        content = raw

    return {
        "response": content,
        "raw_response": raw,
        "result_status": STATUS_SCORED,
        "tokens_used": eval_count,
        "prompt_tokens_used": prompt_eval_count,
        "latency_ms": latency,
        "error": None,
    }


# ---------------------------------------------------------------------------
# arm execution
# ---------------------------------------------------------------------------

def _run_arm(
    arm: str,
    tasks: List[Dict[str, Any]],
    context: str,
    config: InferenceConfig,
) -> List[Dict[str, Any]]:
    """Run every task under one arm and score against the joined oracle."""
    task_results: List[Dict[str, Any]] = []

    for task in tasks:
        prompt = build_prompt(arm, task, context)
        outcome = _run_task(prompt, config)

        if outcome["result_status"] == STATUS_SCORED:
            answer_set = task.get("answer_set", [])
            outcome["correct"] = score_exact_match(outcome["response"], answer_set)
            outcome["semantic_correct"] = score_semantic_containment(
                outcome["response"], answer_set
            )

        task_results.append({
            "task_id": task["task_id"],
            "task_type": task["task_type"],
            "question": task["question"],
            "response": outcome["response"],
            "raw_response": outcome.get("raw_response", outcome["response"]),
            "result_status": outcome["result_status"],
            "correct": bool(outcome.get("correct", False)),
            "semantic_correct": bool(outcome.get("semantic_correct", False)),
            "tokens_used": outcome.get("tokens_used", 0),
            "prompt_tokens_used": outcome.get("prompt_tokens_used", 0),
            "latency_ms": outcome.get("latency_ms", 0),
            "error": outcome.get("error"),
        })

    return task_results


# ---------------------------------------------------------------------------
# public entry point
# ---------------------------------------------------------------------------

def run_five_arm_experiment(
    seed: int = 7300,
    run_id: Optional[str] = None,
    model_name: str = DEFAULT_MODEL,
    output_dir: Optional[Path] = None,
    persist: bool = True,
    config: Optional[InferenceConfig] = None,
    dataset: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Run the five-arm GAL experiment for one seed."""
    run_id = run_id or allocate_run_id()
    config = config or InferenceConfig(model=model_name)

    data = dataset if dataset is not None else generate_dataset(seed)

    # --- hard gate ------------------------------------------------------
    validation_errors = validate_dataset(data)
    if validation_errors:
        return {
            "status": "aborted_validation_failed",
            "run_id": run_id,
            "seed": seed,
            "protocol_version": PROTOCOL_VERSION,
            "validation_errors": validation_errors,
            "arm_results": [],
            "leakage_findings": [],
        }

    # --- leakage audit --------------------------------------------------
    findings = audit_leakage(data)
    actual_leaks = [f for f in findings if f["leakage_type"] == "actual"]
    if actual_leaks:
        return {
            "status": "aborted_leakage_detected",
            "run_id": run_id,
            "seed": seed,
            "protocol_version": PROTOCOL_VERSION,
            "validation_errors": [],
            "leakage_findings": findings,
            "arm_results": [],
        }

    # --- memory ----------------------------------------------------------
    store = inherit_verified(data["verification"])
    transition = adapt_to_successor_environment(store, data["successor_environment"])

    # --- oracle join (happens only now, after the model-facing data is fixed)
    tasks = join_oracle(data["tasks"], data["scoring_oracle"])
    intended_tasks = len(tasks)

    # --- run the arms ----------------------------------------------------
    arm_results: List[Dict[str, Any]] = []

    for arm in ARM_NAMES:
        context_record = build_arm_context(
            arm, data, store, transition, as_record=True
        )
        context = context_record["context"]

        task_results = _run_arm(arm, tasks, context, config)
        metrics = compute_arm_metrics(task_results, intended_tasks=intended_tasks)

        arm_result = {
            "arm": arm,
            "description": ARM_SPECS[arm]["description"],
            "memory": context_record,
            **metrics,
            "by_task_type": compute_task_type_breakdown(task_results),
            "task_results": task_results,
        }

        if arm.startswith("E_"):
            arm_result["adaptation_transition"] = {
                "n_retained": transition.n_retained,
                "n_revised": transition.n_revised,
                "n_invalidated": transition.n_invalidated,
                "n_rejected": transition.n_rejected,
                "log": transition.log,
            }
        else:
            arm_result["adaptation_transition"] = None

        arm_results.append(arm_result)

    result = {
        "status": "completed",
        "run_id": run_id,
        "seed": seed,
        "world_id": data.get("world_id"),
        "protocol_version": PROTOCOL_VERSION,
        "inference_config": config.as_dict(),
        "dataset_manifest": data.get("manifest", {}),
        "validation_errors": [],
        "leakage_findings": findings,
        "arm_results": arm_results,
        "comparison": compare_arms(arm_results),
        "total_intended_evaluations": intended_tasks * len(ARM_NAMES),
        "notes": (
            "Single-seed run. This is an engineering record, not a statistical "
            "conclusion. A superiority claim requires the paired-seed pilot."
        ),
    }

    if persist:
        directory = Path(output_dir) if output_dir else DEFAULT_RESULTS_DIR
        path = write_result(directory, "v4corrected", result)
        result["result_path"] = str(path)

    return result


if __name__ == "__main__":
    import json
    import sys

    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 7300
    outcome = run_five_arm_experiment(seed)
    print(json.dumps({
        "status": outcome["status"],
        "run_id": outcome["run_id"],
        "seed": outcome["seed"],
        "arms": [
            {
                "arm": a["arm"],
                "exact_match_accuracy": a["exact_match_accuracy"],
                "semantic_containment_accuracy": a["semantic_containment_accuracy"],
                "response_completion_rate": a["response_completion_rate"],
                "empty_response_rate": a["empty_response_rate"],
                "infrastructure_failure_rate": a["infrastructure_failure_rate"],
            }
            for a in outcome["arm_results"]
        ],
    }, indent=2))
