"""GAL Protocol 2.3 — the confirmatory execution driver.

Runs the preregistered seed list, writes an append-only ledger, and
produces the machine-readable aggregate.

Responsibilities:

1. Build each seed's dataset and hard-gate on contract validation and
   leakage.
2. Enforce the F/G content match and the F/G budget tolerance.
3. Run all seven arms with identical inference parameters.
4. Write every evaluation to an append-only ledger, so an interrupted
   run resumes from the ledger rather than re-executing.
5. Produce the aggregate that the preregistered analysis consumes.

Run::

    .venv/bin/python -m gal_qwen.experiments.v4_corrected.gal23.analysis_runner
    .venv/bin/python -m gal_qwen.experiments.v4_corrected.gal23.analysis_runner --dry-run
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO = Path("/home/kali/Desktop/Matrix")
PACKAGE = REPO / "gal_qwen/experiments/v4_corrected"
GAL23 = PACKAGE / "gal23"

# GAL 2.3 results live in their own directory, separate from GAL 2.2's
# two result directories, because the protocols differ.
RESULTS_DIR = GAL23 / "results"
REPORTS_DIR = GAL23 / "reports"
LEDGER_PATH = RESULTS_DIR / "gal23_evaluations.jsonl"

#: The preregistered seeds.
GAL23_SEEDS = tuple(range(7341, 7401))

#: The seven arms, in preregistered order.
ARMS = (
    "A_no_persistence",
    "B_static_retrieval",
    "C_naive_copying",
    "D_gal_verified_inheritance",
    "E_gal_adaptive_inheritance",
    "F_verified_plus_raw_successor",
    "G_verified_plus_matched_reconciled",
)

#: Task types whose outcome contributes to the primary accuracy.
ANSWERABLE_TASK_TYPES = (
    "direct_recall",
    "group_inheritance",
    "transfer_generalization",
    "adaptation_probe",
    "conflict_resolution",
    "stale_assertion_probe",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(obj: Any) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def load_ledger(path: Path = LEDGER_PATH) -> List[Dict[str, Any]]:
    """Read the append-only ledger, ignoring a torn final line."""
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
                continue
    return records


def completed_keys(records: List[Dict[str, Any]]) -> set:
    """The (seed, arm, task_id) triples already in the ledger."""
    return {
        (r.get("seed"), r.get("arm"), r.get("task_id"))
        for r in records
    }


def append_ledger(path: Path, record: Dict[str, Any]) -> None:
    """Append one evaluation record and flush it to disk."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, sort_keys=True, ensure_ascii=False)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(line + "\n")
        handle.flush()
        import os
        os.fsync(handle.fileno())


def build_ledger_record(
    seed: int,
    arm: str,
    task_result: Dict[str, Any],
    context_record: Dict[str, Any],
    budget: Dict[str, Any],
    config: Dict[str, Any],
    model_digest: Optional[str],
) -> Dict[str, Any]:
    """Assemble the per-evaluation ledger record.

    The record carries full provenance but **no oracle material**: no
    answer, no answer_set, no scoring_oracle, no expects_abstention.
    """
    return {
        "seed": seed,
        "arm": arm,
        "task_id": task_result["task_id"],
        "task_type": task_result["task_type"],
        "question": task_result["question"],
        "response": task_result["response"],
        "raw_response": task_result.get("raw_response", ""),
        "result_status": task_result["result_status"],
        "correct": task_result["correct"],
        "semantic_correct": task_result["semantic_correct"],
        "tokens_used": task_result.get("tokens_used", 0),
        "prompt_tokens_used": task_result.get("prompt_tokens_used", 0),
        "latency_ms": task_result.get("latency_ms", 0),
        "error": task_result.get("error"),
        "retry_history": task_result.get("retry_history", []),
        "n_attempts": task_result.get("n_attempts", 1),
        "memory_sha256": hashlib.sha256(
            context_record["context"].encode("utf-8")
        ).hexdigest(),
        "memory_tokens": budget["memory_tokens"],
        "n_memory_items": budget["n_records"],
        "instruction_sha256": hashlib.sha256(
            __import__(
                "gal_qwen.experiments.v4_corrected.gal23.arms",
                fromlist=["INSTRUCTION"],
            ).INSTRUCTION.encode("utf-8")
        ).hexdigest(),
        "generation_settings": config,
        "model_id": config.get("model"),
        "model_digest": model_digest,
        "timestamp_utc": _now(),
        "budget_policy_version": "2.3-governance-matched-v1",
        "budget_policy_amendment": "A1-wdr-abstention-protocol-v1",
    }


def per_seed_outcomes(
    records: List[Dict[str, Any]],
) -> Dict[int, Dict[str, Dict[str, Any]]]:
    """Aggregate the ledger into the per-seed, per-arm outcome blocks.

    The primary outcome is exact-match accuracy over ANSWERABLE tasks,
    computed over responses with ``result_status == "scored"``. The
    abstention tasks are excluded from the primary outcome, exactly as
    the preregistration specifies.
    """
    from gal_qwen.experiments.v4_corrected.gal23.analysis import (
        HYPOTHESIS_SPECS,
    )

    # Buckets: (seed, arm, metric) -> list of booleans
    buckets: Dict[Any, List[bool]] = {}

    for record in records:
        seed = record.get("seed")
        arm = record.get("arm")
        task_type = record.get("task_type")
        scored = record.get("result_status") == "scored"
        correct = bool(record.get("correct"))

        # A task may contribute to MORE THAN ONE metric.
        #
        # ``transfer_generalization`` and ``stale_assertion_probe`` are
        # both answerable task types, so they must contribute to the
        # primary outcome (exact-match accuracy over the answerable
        # tasks) AND to their own specific metric.
        #
        # Routing with if/elif was wrong in both directions:
        #
        #   * specific-first (the A3 fix) made the two branches live but
        #     REMOVED those tasks from the primary outcome, so
        #     primary_accuracy was computed over 4 of the 6 answerable
        #     task types;
        #   * general-first (the original) left the two branches dead,
        #     so the transfer and stale-assertion metrics were never
        #     populated and H4/H5 silently reported "Not testable" at
        #     n=0.
        #
        # The correct behaviour is to append to every applicable bucket.
        if task_type not in ANSWERABLE_TASK_TYPES:
            continue

        # The primary outcome: exact-match accuracy over the answerable
        # task types.
        if scored:
            buckets.setdefault(
                (seed, arm, "primary_accuracy"), []
            ).append(1.0 if correct else 0.0)

        # The transfer-specific metric.
        if task_type == "transfer_generalization":
            if scored:
                buckets.setdefault(
                    (seed, arm, "transfer_accuracy"), []
                ).append(1.0 if correct else 0.0)

        # The stale-assertion rate: the proportion of responses that
        # assert a withdrawn value rather than abstaining.
        #
        # POLARITY: 1.0 means the arm ASSERTED a stale value, 0.0 means
        # it abstained. This matters because H4's alternative is
        # "G asserts withdrawn values LESS often" -- a direction -1
        # contrast. An inverted metric would silently reverse the
        # hypothesis's direction while still producing a plausible-
        # looking p-value.
        #
        # A row that was never scored (empty or unparseable) asserted
        # nothing, so it is NOT a stale assertion and must not count as
        # one.
        if task_type == "stale_assertion_probe":
            if not scored:
                continue
            buckets.setdefault(
                (seed, arm, "stale_assertion_rate"), []
            ).append(0.0 if correct else 1.0)

    # Build the outcome blocks.
    outcomes: Dict[int, Dict[str, Dict[str, Any]]] = {}
    for (seed, arm, metric), values in buckets.items():
        outcomes.setdefault(seed, {}).setdefault(arm, {})[metric] = (
            sum(values) / len(values) if values else None
        )

    # Every arm must have every metric the hypotheses need.
    required_metrics = {
        spec["metric"] for spec in HYPOTHESIS_SPECS.values()
    }
    for seed, arms in outcomes.items():
        for arm in ARMS:
            block = arms.setdefault(arm, {})
            for metric in required_metrics:
                block.setdefault(metric, None)

    return outcomes


def compute_aggregate(
    records: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Build the machine-readable aggregate from the ledger."""
    from gal_qwen.experiments.v4_corrected.gal23.analysis import (
        HYPOTHESIS_SPECS,
        PRIMARY_HYPOTHESES,
        analysis_fingerprint,
        apply_holm,
        run_hypothesis,
    )

    outcomes = per_seed_outcomes(records)
    seeds = sorted(outcomes)

    # -- per-arm summary -------------------------------------------------
    by_arm: Dict[str, Dict[str, Any]] = {}
    for arm in ARMS:
        primary = [
            outcomes[s][arm]["primary_accuracy"]
            for s in seeds
            if outcomes[s].get(arm, {}).get("primary_accuracy") is not None
        ]
        stale = [
            outcomes[s][arm]["stale_assertion_rate"]
            for s in seeds
            if outcomes[s].get(arm, {}).get("stale_assertion_rate") is not None
        ]
        transfer = [
            outcomes[s][arm]["transfer_accuracy"]
            for s in seeds
            if outcomes[s].get(arm, {}).get("transfer_accuracy") is not None
        ]
        status_counts: Dict[str, int] = {}
        for record in records:
            if record.get("arm") == arm:
                status = record.get("result_status", "unknown")
                status_counts[status] = status_counts.get(status, 0) + 1

        by_arm[arm] = {
            "n_seeds": len(primary),
            "primary_accuracy_mean": (
                sum(primary) / len(primary) if primary else None
            ),
            "primary_accuracy_sd": _sd(primary),
            "per_seed_primary_accuracy": primary,
            "stale_assertion_rate_mean": (
                sum(stale) / len(stale) if stale else None
            ),
            "transfer_accuracy_mean": (
                sum(transfer) / len(transfer) if transfer else None
            ),
            "status_counts": status_counts,
            "memory_tokens_mean": _mean(
                [
                    r.get("memory_tokens", 0) for r in records
                    if r.get("arm") == arm
                ]
            ),
            "latency_ms_mean": _mean(
                [
                    r.get("latency_ms", 0) for r in records
                    if r.get("arm") == arm
                ]
            ),
        }

    # -- the primary hypotheses ------------------------------------------
    results = []
    for hypothesis in PRIMARY_HYPOTHESES:
        result = run_hypothesis(hypothesis, outcomes, seeds)
        result["guard"] = _apply_guards(hypothesis, outcomes, seeds)
        results.append(result)
    results = apply_holm(results)

    # -- the realised F/G gap, per seed -----------------------------------
    #
    # A seed may have no F or G records yet (an interrupted run, or a
    # seed whose F/G arms have not executed). The gap for such a seed is
    # None, not a crash: the aggregate must be computable at every
    # intermediate state of a run.
    fg_gaps = []
    for seed in seeds:
        f_tokens = _mean([
            r.get("memory_tokens", 0) for r in records
            if r.get("seed") == seed
            and r.get("arm") == "F_verified_plus_raw_successor"
        ])
        g_tokens = _mean([
            r.get("memory_tokens", 0) for r in records
            if r.get("seed") == seed
            and r.get("arm") == "G_verified_plus_matched_reconciled"
        ])
        gap = (
            abs(f_tokens - g_tokens)
            if (f_tokens is not None and g_tokens is not None)
            else None
        )
        fg_gaps.append({
            "seed": seed,
            "f_memory_tokens": f_tokens,
            "g_memory_tokens": g_tokens,
            "gap": gap,
        })

    # -- failure accounting ----------------------------------------------
    status_counts: Dict[str, int] = {}
    for record in records:
        status = record.get("result_status", "unknown")
        status_counts[status] = status_counts.get(status, 0) + 1

    intended = len(GAL23_SEEDS) * len(ARMS) * 7
    return {
        "stage": "GAL-2.3-confirmatory",
        "protocol_version": "2.3-mechanism-isolation",
        "generated_utc": _now(),
        "analysis_fingerprint": analysis_fingerprint(),
        "seeds": seeds,
        "n_seeds": len(seeds),
        "arms": list(ARMS),
        "n_records": len(records),
        "intended_evaluations": intended,
        "by_arm": by_arm,
        "primary": {
            r["hypothesis"]: {
                "statement": r["statement"],
                "null": r.get("null"),
                "alternative": r.get("alternative"),
                "contrast": r.get("contrast"),
                "metric": r.get("metric"),
                "n": r.get("n", 0),
                # A hypothesis with no usable seed pairs has no effect
                # estimate. The aggregate must still be computable at
                # every intermediate run state, so these are None rather
                # than a missing key.
                "mean_difference": r.get("mean_difference"),
                "cliffs_delta": r.get("cliffs_delta"),
                "cohens_dz": r.get("cohens_dz"),
                "ci_low": r.get("ci_low"),
                "ci_high": r.get("ci_high"),
                "raw_p": r.get("raw_p"),
                "adjusted_p": r.get("adjusted_p"),
                "permutation_method": r.get("permutation_method"),
                "verdict": r.get("verdict"),
                "guard": r.get("guard"),
                "reason": r.get("reason"),
            }
            for r in results
        },
        "fg_realised_gaps": fg_gaps,
        "fg_gap_max": max(
            (g["gap"] for g in fg_gaps if g["gap"] is not None),
            default=None,
        ),
        "fg_gap_mean": _mean(
            [g["gap"] for g in fg_gaps if g["gap"] is not None]
        ),
        "failure_accounting": {
            "status_counts": status_counts,
            "intended_evaluations": intended,
            "valid": status_counts.get("scored", 0),
            "empty": status_counts.get("empty_response", 0),
            "unparseable": status_counts.get("unparseable_response", 0),
            "infrastructure": status_counts.get("infrastructure_failure", 0),
            "identity_holds": (
                status_counts.get("scored", 0)
                + status_counts.get("empty_response", 0)
                + status_counts.get("unparseable_response", 0)
                + status_counts.get("infrastructure_failure", 0)
                == len(records)
            ),
        },
        "ledger_sha256": hashlib.sha256(
            json.dumps(records, sort_keys=True, ensure_ascii=False).encode(
                "utf-8"
            )
        ).hexdigest(),
    }


def _apply_guards(
    hypothesis: str,
    outcomes: Dict[int, Dict[str, Dict[str, Any]]],
    seeds: List[int],
) -> Dict[str, Any]:
    """Apply the preregistered guards.

    **H4 degeneracy guard.** A reduction in stale assertions paired with
    a decrease in overall accuracy is a degenerate abstention strategy,
    not a win.

    **H5 difficulty guard.** If the transfer task type is solved by
    >90% or <10% of all arms, the contrast has no resolution.
    """
    guard = {"fired": False, "reason": None}

    if hypothesis == "H5":
        rates = []
        for seed in seeds:
            for arm in ARMS:
                value = (
                    outcomes.get(seed, {}).get(arm, {})
                    .get("transfer_accuracy")
                )
                if value is not None:
                    rates.append(value)
        if rates:
            overall = sum(rates) / len(rates)
            if overall > 0.90 or overall < 0.10:
                guard["fired"] = True
                guard["reason"] = (
                    f"the transfer task type was solved by {overall:.1%} of "
                    f"all arm-seed combinations, which is outside the "
                    f"10%-90% resolution window"
                )
                guard["observed_rate"] = overall

    if hypothesis == "H4":
        # A decrease in stale assertions with a decrease in overall
        # accuracy is a degenerate abstention strategy.
        stale_changes = []
        accuracy_changes = []
        for seed in seeds:
            g_block = outcomes.get(seed, {}).get(
                "G_verified_plus_matched_reconciled", {})
            f_block = outcomes.get(seed, {}).get(
                "F_verified_plus_raw_successor", {})
            g_stale = g_block.get("stale_assertion_rate")
            f_stale = f_block.get("stale_assertion_rate")
            g_acc = g_block.get("primary_accuracy")
            f_acc = f_block.get("primary_accuracy")
            if None in (g_stale, f_stale, g_acc, f_acc):
                continue
            stale_changes.append(f_stale - g_stale)
            accuracy_changes.append(g_acc - f_acc)
        if stale_changes and accuracy_changes:
            stale_delta = sum(stale_changes) / len(stale_changes)
            accuracy_delta = sum(accuracy_changes) / len(accuracy_changes)
            guard["stale_assertion_delta"] = stale_delta
            guard["primary_accuracy_delta"] = accuracy_delta
            if stale_delta > 0 and accuracy_delta < 0:
                guard["fired"] = True
                guard["reason"] = (
                    "G reduced stale assertions but also reduced overall "
                    "accuracy; this is a degenerate abstention strategy, "
                    "not a governance win"
                )

    return guard


def _mean(values: List[float]) -> Optional[float]:
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def _sd(values: List[float]) -> Optional[float]:
    values = [v for v in values if v is not None]
    if len(values) < 2:
        return None
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
    return variance ** 0.5


# ---------------------------------------------------------------------------
# execution
# ---------------------------------------------------------------------------

def run_seed(seed: int, dry_run: bool = False) -> Dict[str, Any]:
    """Run one seed, appending every evaluation to the ledger."""
    from gal_qwen.experiments.v4_corrected.gal23.arms import (
        build_arm_context,
    )
    from gal_qwen.experiments.v4_corrected.gal23.budget import (
        FG_GAP_TOLERANCE,
        FG_PAIR,
        check_fg_budget_match,
        check_fg_content_match,
        measure_records,
    )
    from gal_qwen.experiments.v4_corrected.gal23.dataset import (
        generate_dataset,
        validate_dataset,
    )
    from gal_qwen.experiments.v4_corrected.gal23.runner import (
        InferenceConfig,
        _run_arm,
    )
    from gal_qwen.experiments.v4_corrected.leakage import audit_leakage
    from gal_qwen.experiments.v4_corrected.memory import (
        adapt_to_successor_environment,
        inherit_verified,
    )

    dataset = generate_dataset(seed)

    errors = validate_dataset(dataset)
    if errors:
        return {"status": "aborted_validation_failed", "seed": seed,
                "errors": errors}

    findings = audit_leakage(dataset)
    actual = [f for f in findings if f["leakage_type"] == "actual"]
    if actual:
        return {"status": "aborted_leakage_detected", "seed": seed,
                "leaks": actual}

    store = inherit_verified(dataset["verification"])
    transition = adapt_to_successor_environment(
        store, dataset["successor_environment"]
    )

    config = InferenceConfig()
    config_dict = config.as_dict()

    existing = load_ledger()
    done = completed_keys(existing)

    # Build every arm's memory once.
    contexts = {}
    budgets = {}
    records_by_arm = {}
    for arm in ARMS:
        context_record = build_arm_context(
            arm, dataset, store, transition, as_record=True
        )
        contexts[arm] = context_record
        from gal_qwen.experiments.v4_corrected.gal23.arms import (
            build_arm_records,
            render_records,
        )
        records = build_arm_records(arm, dataset, store, transition)
        records_by_arm[arm] = records
        budgets[arm] = measure_records(render_records(records))

    # The F/G content and budget matches are HARD gates.
    f_arm, g_arm = FG_PAIR
    check_fg_content_match(records_by_arm[f_arm], records_by_arm[g_arm])
    check_fg_budget_match(
        budgets[f_arm]["memory_tokens"],
        budgets[g_arm]["memory_tokens"],
        tolerance=FG_GAP_TOLERANCE,
    )

    if dry_run:
        return {
            "status": "dry_run",
            "seed": seed,
            "arms": len(ARMS),
            "tasks": len(dataset["tasks"]),
            "budgets": {a: budgets[a]["memory_tokens"] for a in ARMS},
            "fg_gap": abs(
                budgets[f_arm]["memory_tokens"] - budgets[g_arm]["memory_tokens"]
            ),
            "pending": sum(
                1 for arm in ARMS for t in dataset["tasks"]
                if (seed, arm, t["task_id"]) not in done
            ),
        }

    # -- oracle join (only now) -----------------------------------------
    from gal_qwen.experiments.v4_corrected.gal23.dataset import join_oracle
    tasks = join_oracle(dataset["tasks"], dataset["scoring_oracle"])

    model_digest = _read_model_digest(config.model)

    for arm in ARMS:
        pending = [
            t for t in tasks
            if (seed, arm, t["task_id"]) not in done
        ]
        if not pending:
            continue
        results = _run_arm(
            arm, pending, contexts[arm]["context"], config
        )
        for task_result in results:
            record = build_ledger_record(
                seed, arm, task_result, contexts[arm], budgets[arm],
                config_dict, model_digest,
            )
            append_ledger(LEDGER_PATH, record)

    return {
        "status": "completed",
        "seed": seed,
        "n_records_appended": sum(
            1 for arm in ARMS for t in tasks
            if (seed, arm, t["task_id"]) not in done
        ),
    }


def _read_model_digest(model_name: str) -> Optional[str]:
    """Read the model's weight digest from the local Ollama install."""
    try:
        import ollama

        response = ollama.show(model=model_name)
        if isinstance(response, dict):
            for key in ("details", "model_info"):
                info = response.get(key)
                if isinstance(info, dict):
                    for digest_key, value in info.items():
                        if "digest" in str(digest_key).lower():
                            return str(value)
        return None
    except Exception:
        return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--seeds", type=int, nargs="*", default=None)
    args = parser.parse_args()

    seeds = tuple(args.seeds) if args.seeds else GAL23_SEEDS

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        print(f"DRY RUN — {len(seeds)} seeds")
        for seed in seeds:
            outcome = run_seed(seed, dry_run=True)
            if outcome["status"] != "dry_run":
                print(f"  seed {seed}: {outcome}")
                continue
            print(
                f"  seed {seed}: arms={outcome['arms']} "
                f"tasks={outcome['tasks']} "
                f"pending={outcome['pending']} "
                f"fg_gap={outcome['fg_gap']}"
            )
        return 0

    started = time.time()
    for index, seed in enumerate(seeds, 1):
        outcome = run_seed(seed)
        elapsed = time.time() - started
        print(
            f"[{index}/{len(seeds)}] seed {seed}: {outcome['status']} "
            f"({elapsed/60:.1f} min elapsed)",
            flush=True,
        )
        if outcome["status"].startswith("aborted"):
            print(f"  ABORTED: {outcome}", flush=True)
            return 2

    # -- the aggregate ----------------------------------------------------
    records = load_ledger()
    aggregate = compute_aggregate(records)
    out_path = REPORTS_DIR / "gal23_aggregate.json"
    out_path.write_text(
        json.dumps(aggregate, indent=2, sort_keys=True, ensure_ascii=False)
        + "\n",
        encoding="utf-8",
    )
    print(f"\naggregate written: {out_path}")
    print(f"  records: {aggregate['n_records']}/{aggregate['intended_evaluations']}")
    print(f"  fg gap max: {aggregate['fg_gap_max']}")
    for hypothesis, entry in aggregate["primary"].items():
        # A hypothesis with no usable seed pairs has no effect estimate,
        # so it must not be formatted as a float. The crashed run hit
        # this AFTER the aggregate was safely written, but a summary
        # print must never be the thing that fails.
        diff = entry.get("mean_difference")
        adjusted = entry.get("adjusted_p")
        diff_text = "n/a" if diff is None else f"{diff:+.4f}"
        p_text = "n/a" if adjusted is None else f"{adjusted:.6f}"
        print(
            f"  {hypothesis}: {entry['verdict']} "
            f"(diff={diff_text}, adj p={p_text})"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
