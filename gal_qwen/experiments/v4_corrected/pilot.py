"""GAL Protocol 2.2 corrected — preregistered pilot runner.

Executes the fixed seed list under the frozen implementation and writes:

* one **immutable** per-seed result file (never overwritten);
* one append-only **evaluation ledger** (``evaluations.jsonl``) carrying the
  full per-evaluation provenance required by the preregistration;
* a **resume state** file so an interrupted run continues without
  re-executing completed evaluations.

Every evaluation records: run ID, seed, arm, task ID, task type, prompt
hash, memory hash, instruction hash, model ID, generation settings, raw
response, parsed response, scoring result, response status, input tokens,
output tokens, latency, timestamp, and retry history.

The scoring oracle is **never** written to any model-facing artifact. The
ledger is an evaluator-side artifact and stores only the *scoring result*
(boolean), not the oracle answer.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from gal_qwen.experiments.v4_corrected import budget_arms
from gal_qwen.experiments.v4_corrected.arms import ARM_NAMES, build_prompt
from gal_qwen.experiments.v4_corrected.budget import (
    BUDGET_POLICY_AMENDMENT,
    BUDGET_POLICY_VERSION,
    MemoryBudget,
    budget_fingerprint,
    measure_records,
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
    score_exact_match,
    score_semantic_containment,
)
from gal_qwen.experiments.v4_corrected.persistence import (
    ResultWriteError,
    allocate_run_id,
    write_result,
)
from gal_qwen.experiments.v4_corrected.runner import (
    ANSWER_SCHEMA,
    DEFAULT_MODEL,
    InferenceConfig,
    _extract_content,
    _extract_counts,
    _parse_structured_answer,
)
from gal_qwen.experiments.v4_corrected.tokenization import count_tokens

DPLUS = "Dplus_raw_successor_observations"
PILOT_ARMS = ARM_NAMES + (DPLUS,)

# Preregistered retry policy.
MAX_RETRIES = 2
RETRY_DELAY_SECONDS = 5.0


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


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


@dataclass
class RetryPolicy:
    max_retries: int = MAX_RETRIES
    delay_seconds: float = RETRY_DELAY_SECONDS

    def as_dict(self) -> Dict[str, Any]:
        return asdict(self)


class PilotRunner:
    """Runs the preregistered pilot with resumability and full provenance."""

    def __init__(
        self,
        seeds: Sequence[int],
        arms: Sequence[str] = PILOT_ARMS,
        model_name: str = DEFAULT_MODEL,
        output_dir: Optional[Path] = None,
        config: Optional[InferenceConfig] = None,
        retry_policy: Optional[RetryPolicy] = None,
        persist: bool = True,
    ):
        self.seeds = list(seeds)
        self.arms = list(arms)
        self.config = config or InferenceConfig(model=model_name)
        self.retry_policy = retry_policy or RetryPolicy()
        self.output_dir = Path(
            output_dir
            or Path(__file__).resolve().parents[1] / "results"
        )
        self.persist = persist
        self.run_id = allocate_run_id()

        self.ledger_path = self.output_dir / "pilot_evaluations.jsonl"
        self.resume_path = self.output_dir / "pilot_resume_state.json"

    # ------------------------------------------------------------------
    # resume state
    # ------------------------------------------------------------------

    def _load_resume_state(self) -> Dict[str, Any]:
        if not self.resume_path.exists():
            return {"completed": [], "runs": []}
        try:
            with self.resume_path.open("r", encoding="utf-8") as handle:
                return json.load(handle)
        except (json.JSONDecodeError, OSError):
            return {"completed": [], "runs": []}

    def _save_resume_state(self, state: Dict[str, Any]) -> None:
        if not self.persist:
            return
        self.output_dir.mkdir(parents=True, exist_ok=True)
        tmp = self.resume_path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as handle:
            json.dump(state, handle, indent=2, sort_keys=True)
        tmp.replace(self.resume_path)

    @staticmethod
    def _evaluation_key(seed: int, arm: str, task_id: str) -> str:
        return f"{seed}|{arm}|{task_id}"

    def _completed_keys(self) -> set:
        state = self._load_resume_state()
        return set(state.get("completed", []))

    # ------------------------------------------------------------------
    # ledger
    # ------------------------------------------------------------------

    def _append_ledger(self, record: Dict[str, Any]) -> None:
        if not self.persist:
            return
        self.output_dir.mkdir(parents=True, exist_ok=True)
        with self.ledger_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True))
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())

    # ------------------------------------------------------------------
    # budget
    # ------------------------------------------------------------------

    def _build_budget(self, dataset) -> MemoryBudget:
        """Compute the ceilings from the realised maximum over all arms."""
        store = inherit_verified(dataset["verification"])
        transition = adapt_to_successor_environment(
            store, dataset["successor_environment"]
        )
        per_arm = {}
        max_records = 0
        max_tokens = 0
        for arm in self.arms:
            records = budget_arms.render_arm_records(
                arm, dataset, store, transition
            )
            measurement = measure_records(records)
            per_arm[arm] = {
                "n_records": measurement["n_records"],
                "memory_tokens": measurement["memory_tokens"],
            }
            max_records = max(max_records, measurement["n_records"])
            max_tokens = max(max_tokens, measurement["memory_tokens"])

        return MemoryBudget(
            record_ceiling=max_records,
            memory_token_ceiling=max_tokens,
            per_arm=per_arm,
        )

    # ------------------------------------------------------------------
    # evaluation
    # ------------------------------------------------------------------

    def _evaluate_task(
        self,
        prompt: str,
        context: str,
        task: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Run one task with the preregistered retry policy.

        Every attempt is recorded in ``retry_history``. A retry never
        erases the original failed attempt.
        """
        from gal_qwen.experiments.v4_corrected import arms as arms_mod

        message = {"role": "user", "content": prompt}
        retry_history: List[Dict[str, Any]] = []
        attempt = 0

        while True:
            attempt += 1
            started = time.time()
            try:
                response = ollama_chat(
                    model=self.config.model,
                    messages=[message],
                    options=self.config.ollama_options(),
                    think=self.config.think,
                    format=ANSWER_SCHEMA,
                )
                raw = _extract_content(response)
                eval_count, prompt_eval_count = _extract_counts(response)
                latency_ms = int((time.time() - started) * 1000)

                if not raw.strip():
                    outcome = {
                        "response": "",
                        "raw_response": "",
                        "result_status": STATUS_EMPTY,
                        "tokens_used": eval_count,
                        "prompt_tokens_used": prompt_eval_count,
                        "latency_ms": latency_ms,
                        "error": None,
                    }
                else:
                    answer = _parse_structured_answer(raw)
                    if answer is None:
                        outcome = {
                            "response": "",
                            "raw_response": raw,
                            "result_status": STATUS_UNPARSEABLE,
                            "tokens_used": eval_count,
                            "prompt_tokens_used": prompt_eval_count,
                            "latency_ms": latency_ms,
                            "error": (
                                "response was not a JSON object with an "
                                "'answer' field"
                            ),
                        }
                    else:
                        outcome = {
                            "response": answer,
                            "raw_response": raw,
                            "result_status": STATUS_SCORED,
                            "tokens_used": eval_count,
                            "prompt_tokens_used": prompt_eval_count,
                            "latency_ms": latency_ms,
                            "error": None,
                        }

                retry_history.append({
                    "attempt": attempt,
                    "timestamp_utc": _utc_now(),
                    "status": outcome["result_status"],
                    "error": outcome["error"],
                    "latency_ms": latency_ms,
                })

                if outcome["result_status"] == STATUS_SCORED:
                    outcome["retry_history"] = retry_history
                    return outcome

                # An empty or unparseable response may warrant a retry.
                if attempt <= self.retry_policy.max_retries:
                    time.sleep(self.retry_policy.delay_seconds)
                    continue

                outcome["retry_history"] = retry_history
                return outcome

            except Exception as exc:
                latency_ms = int((time.time() - started) * 1000)
                retry_history.append({
                    "attempt": attempt,
                    "timestamp_utc": _utc_now(),
                    "status": STATUS_INFRASTRUCTURE,
                    "error": f"{type(exc).__name__}: {str(exc)[:200]}",
                    "latency_ms": latency_ms,
                })

                if attempt <= self.retry_policy.max_retries:
                    time.sleep(self.retry_policy.delay_seconds)
                    continue

                return {
                    "response": "",
                    "raw_response": "",
                    "result_status": STATUS_INFRASTRUCTURE,
                    "tokens_used": 0,
                    "prompt_tokens_used": 0,
                    "latency_ms": latency_ms,
                    "error": retry_history[-1]["error"],
                    "retry_history": retry_history,
                }

    # ------------------------------------------------------------------
    # one seed
    # ------------------------------------------------------------------

    def run_seed(self, seed: int) -> Dict[str, Any]:
        """Run every arm and task for one seed."""
        dataset = generate_dataset(seed)

        validation_errors = validate_dataset(dataset)
        if validation_errors:
            raise RuntimeError(
                f"seed {seed} failed dataset validation: {validation_errors}"
            )

        findings = audit_leakage(dataset)
        actual = [f for f in findings if f["leakage_type"] == "actual"]
        if actual:
            raise RuntimeError(
                f"seed {seed} has actual answer leakage: {actual}"
            )

        store = inherit_verified(dataset["verification"])
        transition = adapt_to_successor_environment(
            store, dataset["successor_environment"]
        )
        tasks = join_oracle(dataset["tasks"], dataset["scoring_oracle"])
        budget = self._build_budget(dataset)

        completed = self._completed_keys()
        arm_results: List[Dict[str, Any]] = []
        evaluations: List[Dict[str, Any]] = []

        for arm in self.arms:
            records = budget_arms.render_arm_records(
                arm, dataset, store, transition
            )
            context = budget_arms.render_context(arm, records)
            measurement = budget_arms.enforce_budget(arm, records, budget)

            task_results: List[Dict[str, Any]] = []

            for task in tasks:
                key = self._evaluation_key(seed, arm, task["task_id"])
                prompt = build_prompt(arm, task, context)

                if key in completed:
                    task_results.append(
                        self._replayed_result(seed, arm, task, key)
                    )
                    continue

                outcome = self._evaluate_task(prompt, context, task)

                correct = False
                semantic_correct = False
                if outcome["result_status"] == STATUS_SCORED:
                    answer_set = task.get("answer_set", [])
                    correct = score_exact_match(outcome["response"], answer_set)
                    semantic_correct = score_semantic_containment(
                        outcome["response"], answer_set
                    )

                record = {
                    "run_id": self.run_id,
                    "timestamp_utc": _utc_now(),
                    "seed": seed,
                    "arm": arm,
                    "task_id": task["task_id"],
                    "task_type": task["task_type"],
                    "prompt_sha256": _sha(prompt),
                    "memory_sha256": _sha(context),
                    "instruction_sha256": _sha(
                        __import__(
                            "gal_qwen.experiments.v4_corrected.arms",
                            fromlist=["INSTRUCTION"],
                        ).INSTRUCTION
                    ),
                    "model": self.config.model,
                    "generation_settings": self.config.as_dict(),
                    "raw_response": outcome.get("raw_response", ""),
                    "parsed_response": outcome["response"],
                    "result_status": outcome["result_status"],
                    "correct": bool(correct),
                    "semantic_correct": bool(semantic_correct),
                    "input_tokens": outcome.get("prompt_tokens_used", 0),
                    "output_tokens": outcome.get("tokens_used", 0),
                    "prompt_tokens_measured": count_tokens(prompt),
                    "memory_tokens_measured": count_tokens(context),
                    "latency_ms": outcome.get("latency_ms", 0),
                    "error": outcome.get("error"),
                    "retry_history": outcome.get("retry_history", []),
                    "budget_policy_version": BUDGET_POLICY_VERSION,
                    "budget_policy_amendment": BUDGET_POLICY_AMENDMENT,
                }
                self._append_ledger(record)
                evaluations.append(record)

                task_results.append({
                    "task_id": task["task_id"],
                    "task_type": task["task_type"],
                    "question": task["question"],
                    "response": outcome["response"],
                    "raw_response": outcome.get("raw_response", ""),
                    "result_status": outcome["result_status"],
                    "correct": bool(correct),
                    "semantic_correct": bool(semantic_correct),
                    "tokens_used": outcome.get("tokens_used", 0),
                    "prompt_tokens_used": outcome.get("prompt_tokens_used", 0),
                    "prompt_tokens_measured": count_tokens(prompt),
                    "latency_ms": outcome.get("latency_ms", 0),
                    "error": outcome.get("error"),
                    "retry_history": outcome.get("retry_history", []),
                })

            metrics = compute_arm_metrics(
                task_results, intended_tasks=len(tasks)
            )
            arm_result = {
                "arm": arm,
                "memory_records": measurement["n_records"],
                "memory_tokens": measurement["memory_tokens"],
                "memory_sha256": _sha(context),
                **metrics,
                "by_task_type": compute_task_type_breakdown(task_results),
                "task_results": task_results,
            }
            if arm == "E_gal_adaptive_inheritance":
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
            "run_id": self.run_id,
            "seed": seed,
            "world_id": dataset.get("world_id"),
            "protocol_version": PROTOCOL_VERSION,
            "budget_policy_version": BUDGET_POLICY_VERSION,
            "budget_policy_amendment": BUDGET_POLICY_AMENDMENT,
            "inference_config": self.config.as_dict(),
            "retry_policy": self.retry_policy.as_dict(),
            "dataset_manifest": dataset.get("manifest", {}),
            "budget": budget.as_dict(),
            "budget_fingerprint": budget_fingerprint(budget.per_arm),
            "validation_errors": [],
            "leakage_findings": findings,
            "arm_results": arm_results,
            "total_intended_evaluations": len(tasks) * len(self.arms),
            "n_evaluations_executed_this_run": len(evaluations),
        }
        return result

    def _replayed_result(
        self,
        seed: int,
        arm: str,
        task: Dict[str, Any],
        key: str,
    ) -> Dict[str, Any]:
        """Reconstruct a completed evaluation from the ledger.

        Used when resuming so that a resumed run does not re-execute work
        and does not silently change the result.
        """
        if not self.ledger_path.exists():
            raise RuntimeError(
                f"cannot resume {key}: ledger {self.ledger_path} is missing"
            )
        with self.ledger_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                record = json.loads(line)
                if (
                    record.get("seed") == seed
                    and record.get("arm") == arm
                    and record.get("task_id") == task["task_id"]
                ):
                    return {
                        "task_id": record["task_id"],
                        "task_type": record["task_type"],
                        "question": task["question"],
                        "response": record["parsed_response"],
                        "raw_response": record["raw_response"],
                        "result_status": record["result_status"],
                        "correct": record["correct"],
                        "semantic_correct": record["semantic_correct"],
                        "tokens_used": record["output_tokens"],
                        "prompt_tokens_used": record["input_tokens"],
                        "prompt_tokens_measured": record.get(
                            "prompt_tokens_measured", 0
                        ),
                        "latency_ms": record.get("latency_ms", 0),
                        "error": record.get("error"),
                        "retry_history": record.get("retry_history", []),
                    }
        raise RuntimeError(f"cannot resume {key}: no ledger entry found")

    # ------------------------------------------------------------------
    # full pilot
    # ------------------------------------------------------------------

    def run(self) -> Dict[str, Any]:
        """Run every seed, persisting progress continuously."""
        if self.persist:
            self.output_dir.mkdir(parents=True, exist_ok=True)

        state = self._load_resume_state()
        state.setdefault("completed", [])
        state.setdefault("runs", [])

        summary = {
            "run_id": self.run_id,
            "seeds": self.seeds,
            "arms": self.arms,
            "results": [],
        }

        for seed in self.seeds:
            result = self.run_seed(seed)

            if self.persist:
                filename = (
                    f"pilot_v4corrected_seed{seed}_{self.run_id}.json"
                )
                try:
                    path = write_result(
                        self.output_dir, "pilot_v4corrected", result,
                        filename=filename,
                    )
                    result["result_path"] = str(path)
                except ResultWriteError:
                    # An identical file for this seed+run already exists.
                    result["result_path"] = str(
                        self.output_dir / filename
                    )

                state["completed"] = sorted(set(state["completed"]) | {
                    self._evaluation_key(seed, arm, t["task_id"])
                    for arm in self.arms
                    for t in next(
                        a for a in result["arm_results"] if a["arm"] == arm
                    )["task_results"]
                })
                state["runs"].append({
                    "seed": seed,
                    "run_id": self.run_id,
                    "result_path": result.get("result_path"),
                    "timestamp_utc": _utc_now(),
                })
                self._save_resume_state(state)

            summary["results"].append(result)

        return summary
