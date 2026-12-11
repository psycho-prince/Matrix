"""GAL Protocol 2.3 — seven-arm experiment runner.

Responsibilities:

1. Build the dataset and hard-gate on contract validation.
2. Derive generation-0 memory and the generation-1 adaptation transition.
3. Run all seven arms with **identical** inference parameters and the
   **identical** task list — memory is the only independent variable.
4. Enforce the F/G content match and the F/G budget tolerance.
5. Score with the private oracle, joined by ``task_id`` after inference.
6. Report model performance separately from system reliability.
7. Persist an immutable, uniquely named result record and an append-only
   ledger.

## Failure handling

Four categories, never conflated:

``scored``                 a valid, parseable response
``empty_response``         the model returned nothing
``unparseable_response``   the model returned something unparseable
``infrastructure_failure`` the call itself failed

The accounting identity is::

    scored + empty + unparseable + infrastructure == intended

Retries are attempted for empty, unparseable and infrastructure outcomes,
up to :data:`MAX_RETRIES`, with a fixed delay. Every attempt is recorded
in ``retry_history``; a retry never erases the failed attempt.

Qwen3 is a *thinking* model: without ``think=False`` every generated token
goes to ``message.thinking`` and ``message.content`` stays empty, which
produces a run of 100% empty responses. This runner sets ``think=False``
explicitly.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from gal_qwen.experiments.v4_corrected.gal23.arms import (
    ARM_NAMES,
    ARM_SPECS,
    build_arm_context,
    build_arm_records,
    build_prompt,
    render_records,
)
from gal_qwen.experiments.v4_corrected.gal23.budget import (
    BUDGET_POLICY_AMENDMENT,
    BUDGET_POLICY_VERSION,
    FG_GAP_TOLERANCE,
    FG_PAIR,
    MemoryBudget,
    budget_fingerprint,
    check_ceiling,
    check_fg_budget_match,
    check_fg_content_match,
    measure_records,
)
from gal_qwen.experiments.v4_corrected.gal23.dataset import (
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
    score_exact_match,
    score_semantic_containment,
)

DEFAULT_MODEL = "qwen3:4b-gal"
# GAL 2.3 results live in their own directory, separate from GAL 2.2's
# two result directories, because the protocols differ.
DEFAULT_RESULTS_DIR = Path(__file__).resolve().parents[1] / "gal23_results"

#: Maximum retry attempts per evaluation, after the initial attempt.
MAX_RETRIES = 2
#: Delay between attempts, in seconds.
RETRY_DELAY_SECONDS = 5.0
#: Statuses that are eligible for a retry.
RETRYABLE_STATUSES = (
    STATUS_INFRASTRUCTURE, STATUS_EMPTY, STATUS_UNPARSEABLE,
)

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
        content = (
            message.get("content", "") if isinstance(message, dict) else ""
        )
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

def _run_task_once(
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
            "raw_response": "",
            "result_status": STATUS_INFRASTRUCTURE,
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
                "tokens_used": eval_count,
                "prompt_tokens_used": prompt_eval_count,
                "latency_ms": latency,
                "error": (
                    "response was not a JSON object with an 'answer' field"
                ),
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


def _run_task(
    prompt: str,
    config: InferenceConfig,
    max_retries: int = MAX_RETRIES,
    retry_delay: float = RETRY_DELAY_SECONDS,
    sleep=time.sleep,
) -> Dict[str, Any]:
    """Execute one prompt, retrying eligible failures.

    Every attempt is recorded in ``retry_history``. A retry never erases
    the failed attempt: the history holds the full record of what
    happened.
    """
    history: List[Dict[str, Any]] = []
    outcome = _run_task_once(prompt, config)
    history.append({
        "attempt": 0,
        "result_status": outcome["result_status"],
        "error": outcome.get("error"),
        "latency_ms": outcome.get("latency_ms", 0),
    })

    attempt = 0
    while (
        outcome["result_status"] in RETRYABLE_STATUSES
        and attempt < max_retries
    ):
        attempt += 1
        sleep(retry_delay)
        outcome = _run_task_once(prompt, config)
        history.append({
            "attempt": attempt,
            "result_status": outcome["result_status"],
            "error": outcome.get("error"),
            "latency_ms": outcome.get("latency_ms", 0),
        })

    outcome["retry_history"] = history
    outcome["n_attempts"] = len(history)
    return outcome


# ---------------------------------------------------------------------------
# arm execution
# ---------------------------------------------------------------------------

def _run_arm(
    arm: str,
    tasks: List[Dict[str, Any]],
    context: str,
    config: InferenceConfig,
    max_retries: int = MAX_RETRIES,
    retry_delay: float = RETRY_DELAY_SECONDS,
    sleep=time.sleep,
) -> List[Dict[str, Any]]:
    """Run every task under one arm and score against the joined oracle."""
    task_results: List[Dict[str, Any]] = []

    for task in tasks:
        prompt = build_prompt(arm, task, context)
        outcome = _run_task(prompt, config, max_retries, retry_delay, sleep)

        if outcome["result_status"] == STATUS_SCORED:
            answer_set = task.get("answer_set", [])
            outcome["correct"] = score_exact_match(
                outcome["response"], answer_set
            )
            outcome["semantic_correct"] = score_semantic_containment(
                outcome["response"], answer_set
            )
        else:
            outcome["correct"] = False
            outcome["semantic_correct"] = False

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
            "retry_history": outcome.get("retry_history", []),
            "n_attempts": outcome.get("n_attempts", 1),
        })

    return task_results


# ---------------------------------------------------------------------------
# persistence
# ---------------------------------------------------------------------------

def write_result_immutable(
    directory: Path, prefix: str, result: Dict[str, Any]
) -> Path:
    """Write a result file, refusing to overwrite an existing one.

    The file is created with exclusive-create semantics (``x``), so a
    collision is a hard error rather than a silent overwrite.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    seed = result.get("seed")
    run_id = result.get("run_id", "unknown")
    path = directory / f"{prefix}_seed{seed}_{run_id}.json"
    payload = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False)
    with open(path, "x", encoding="utf-8") as handle:
        handle.write(payload)
        handle.write("\n")
    return path


def append_ledger(path: Path, record: Dict[str, Any]) -> None:
    """Append one evaluation record to the append-only ledger."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, sort_keys=True, ensure_ascii=False)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(line + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def load_ledger(path: Path) -> List[Dict[str, Any]]:
    """Read the ledger, ignoring a trailing partial line."""
    path = Path(path)
    if not path.exists():
        return []
    records = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                # A partial final line from an interrupted write.
                continue
    return records


# ---------------------------------------------------------------------------
# public entry point
# ---------------------------------------------------------------------------

def run_seed(
    seed: int,
    run_id: Optional[str] = None,
    model_name: str = DEFAULT_MODEL,
    output_dir: Optional[Path] = None,
    persist: bool = True,
    config: Optional[InferenceConfig] = None,
    dataset: Optional[Dict[str, Any]] = None,
    ledger_path: Optional[Path] = None,
    max_retries: int = MAX_RETRIES,
    retry_delay: float = RETRY_DELAY_SECONDS,
    sleep=time.sleep,
) -> Dict[str, Any]:
    """Run the seven-arm GAL 2.3 experiment for one seed."""
    run_id = run_id or f"gal23-{seed}"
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
    transition = adapt_to_successor_environment(
        store, data["successor_environment"]
    )

    # --- build every arm's memory and measure the budget -----------------
    arm_records: Dict[str, List[Dict[str, Any]]] = {}
    arm_lines: Dict[str, List[str]] = {}
    per_arm_budget: Dict[str, Dict[str, Any]] = {}

    for arm in ARM_NAMES:
        context_record = build_arm_context(
            arm, data, store, transition, as_record=True
        )
        records = build_arm_records_for_budget(arm, data, store, transition)
        arm_records[arm] = records
        lines = render_records(records)
        arm_lines[arm] = lines
        measurement = measure_records(lines)
        per_arm_budget[arm] = measurement

    # --- the F/G content match (P8) --------------------------------------
    f_arm, g_arm = FG_PAIR
    content_match = check_fg_content_match(
        arm_records[f_arm], arm_records[g_arm]
    )

    # --- the F/G budget match (P10) --------------------------------------
    budget_match = check_fg_budget_match(
        per_arm_budget[f_arm]["memory_tokens"],
        per_arm_budget[g_arm]["memory_tokens"],
        tolerance=FG_GAP_TOLERANCE,
    )

    # --- ceilings (P2/P3/P4) --------------------------------------------
    record_ceiling = max(
        len(records) for records in arm_records.values()
    ) + 1
    token_ceiling = max(
        measurement["memory_tokens"]
        for measurement in per_arm_budget.values()
    ) + 1
    budget = MemoryBudget(
        record_ceiling=record_ceiling,
        memory_token_ceiling=token_ceiling,
        per_arm=per_arm_budget,
    )
    for arm in ARM_NAMES:
        check_ceiling(
            arm_lines[arm], arm, budget,
            per_arm_budget[arm]["memory_tokens"],
        )

    # --- oracle join (only now, after the model-facing data is fixed) ---
    tasks = join_oracle(data["tasks"], data["scoring_oracle"])
    intended_tasks = len(tasks)

    # --- run the arms ----------------------------------------------------
    arm_results: List[Dict[str, Any]] = []

    for arm in ARM_NAMES:
        context_record = build_arm_context(
            arm, data, store, transition, as_record=True
        )
        context = context_record["context"]

        task_results = _run_arm(
            arm, tasks, context, config, max_retries, retry_delay, sleep
        )
        metrics = compute_arm_metrics(
            task_results, intended_tasks=intended_tasks
        )

        arm_result = {
            "arm": arm,
            "description": ARM_SPECS[arm]["description"],
            "memory": context_record,
            "budget": per_arm_budget[arm],
            **metrics,
            "by_task_type": compute_task_type_breakdown(task_results),
            "task_results": task_results,
        }

        if arm in ("E_gal_adaptive_inheritance", "G_verified_plus_matched_reconciled"):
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
        "budget_policy_version": BUDGET_POLICY_VERSION,
        "budget_policy_amendment": BUDGET_POLICY_AMENDMENT,
        "inference_config": config.as_dict(),
        "dataset_manifest": data.get("manifest", {}),
        "validation_errors": [],
        "leakage_findings": findings,
        "budget": budget.as_dict(),
        "budget_fingerprint": budget_fingerprint(per_arm_budget),
        "fg_content_match": content_match,
        "fg_budget_match": budget_match,
        "arm_results": arm_results,
        "total_intended_evaluations": intended_tasks * len(ARM_NAMES),
        "retry_policy": {
            "max_retries": max_retries,
            "delay_seconds": retry_delay,
            "retryable_statuses": list(RETRYABLE_STATUSES),
        },
        "notes": (
            "Single-seed run. This is an engineering record, not a "
            "statistical conclusion. A superiority claim requires the "
            "paired-seed analysis over a pre-registered primary outcome."
        ),
    }

    if persist:
        directory = Path(output_dir) if output_dir else DEFAULT_RESULTS_DIR
        path = write_result_immutable(directory, "gal23", result)
        result["result_path"] = str(path)

    return result


def build_arm_records_for_budget(
    arm: str,
    dataset: Dict[str, Any],
    store: Any,
    transition: Any,
) -> List[Dict[str, Any]]:
    """Build an arm's structured records.

    A thin alias kept so the runner reads cleanly; the implementation
    lives in ``arms.py``.
    """
    return build_arm_records(arm, dataset, store, transition)


__all__ = [
    "InferenceConfig", "run_seed", "write_result_immutable",
    "append_ledger", "load_ledger", "MAX_RETRIES", "RETRY_DELAY_SECONDS",
    "DEFAULT_MODEL", "DEFAULT_RESULTS_DIR", "ANSWER_SCHEMA",
]
