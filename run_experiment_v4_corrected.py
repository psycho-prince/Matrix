#!/usr/bin/env python3
"""GAL Protocol 2.2 corrected — experiment entry point.

Runs the five-arm GAL experiment against Qwen3 via Ollama and writes an
immutable, uniquely named result record.

Usage::

    python run_experiment_v4_corrected.py --seed 7300
    python run_experiment_v4_corrected.py --seeds 7300 7301 7302
    python run_experiment_v4_corrected.py --seed 7300 --dry-run

The legacy ``run_experiment.py`` is left untouched as an audit artifact; it
still invokes the v1 runner.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from gal_qwen.experiments.v4_corrected.dataset import generate_dataset, validate_dataset
from gal_qwen.experiments.v4_corrected.leakage import audit_leakage
from gal_qwen.experiments.v4_corrected.runner import (
    DEFAULT_MODEL,
    InferenceConfig,
    run_five_arm_experiment,
)


def print_arm_table(result: dict) -> None:
    header = (
        f"{'arm':<34} {'exact':>7} {'semantic':>9} {'complete':>9} "
        f"{'empty':>7} {'unparse':>8} {'infra':>7} {'tokens':>8}"
    )
    print(header)
    print("-" * len(header))
    for arm in result.get("arm_results", []):
        print(
            f"{arm['arm']:<34} "
            f"{arm['exact_match_accuracy']:>7.3f} "
            f"{arm['semantic_containment_accuracy']:>9.3f} "
            f"{arm['response_completion_rate']:>9.3f} "
            f"{arm['empty_response_rate']:>7.3f} "
            f"{arm['unparseable_response_rate']:>8.3f} "
            f"{arm['infrastructure_failure_rate']:>7.3f} "
            f"{arm['tokens_total']:>8d}"
        )


def print_task_type_table(result: dict) -> None:
    print()
    print("Per-task-type exact-match accuracy:")
    for arm in result.get("arm_results", []):
        breakdown = arm.get("by_task_type", {})
        cells = "  ".join(
            f"{task_type}={stats['exact_match_accuracy']:.2f}"
            for task_type, stats in sorted(breakdown.items())
        )
        print(f"  {arm['arm']:<34} {cells}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="GAL Protocol 2.2 corrected five-arm experiment",
    )
    parser.add_argument(
        "--seed", type=int, action="append", dest="seeds",
        help="seed to run; repeat for multiple seeds",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--num-predict", type=int, default=128)
    parser.add_argument(
        "--output-dir",
        default=str(Path(__file__).resolve().parent / "gal_qwen" / "experiments" / "results"),
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="generate and validate the dataset without calling the model",
    )
    args = parser.parse_args()

    seeds = args.seeds or [7300]
    output_dir = Path(args.output_dir)

    if args.dry_run:
        for seed in seeds:
            data = generate_dataset(seed)
            errors = validate_dataset(data)
            findings = audit_leakage(data)
            actual = [f for f in findings if f["leakage_type"] == "actual"]
            print(f"seed {seed}: validation_errors={len(errors)} actual_leaks={len(actual)}")
            for error in errors:
                print(f"  ! {error}")
            for finding in actual:
                print(f"  ! {finding}")
        return 0

    config = InferenceConfig(
        model=args.model,
        temperature=args.temperature,
        num_predict=args.num_predict,
    )

    for seed in seeds:
        print(f"\n{'=' * 78}")
        print(f"SEED {seed}  model={args.model}")
        print("=" * 78)
        result = run_five_arm_experiment(
            seed=seed,
            model_name=args.model,
            output_dir=output_dir,
            config=config,
        )

        if result.get("status") != "completed":
            print(f"RUN ABORTED: {result.get('status')}")
            print(json.dumps(
                result.get("validation_errors") or result.get("leakage_findings"),
                indent=2,
            ))
            return 1

        print(f"run_id: {result['run_id']}")
        print_arm_table(result)
        print_task_type_table(result)
        print(f"\nresult written to: {result.get('result_path')}")

    print(
        "\nNOTE: single-seed output is an engineering record, not a statistical\n"
        "conclusion. A superiority claim requires the paired-seed pilot."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
