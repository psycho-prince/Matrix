"""GAL Protocol 2.2 corrected — preregistered pilot entry point.

Executes the fixed seed list under the frozen implementation.

Usage::

    .venv/bin/python -m gal_qwen.experiments.v4_corrected.pilot_runner
    .venv/bin/python -m gal_qwen.experiments.v4_corrected.pilot_runner --dry-run

The seeds, arms, model and generation settings are fixed by
``preregistration/LOCK.json``. This module does **not** accept arbitrary
seeds: the preregistration is the authority.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from gal_qwen.experiments.v4_corrected.analysis import (
    apply_holm,
    descriptive_summary,
    run_hypothesis,
)
from gal_qwen.experiments.v4_corrected.dataset import generate_dataset
from gal_qwen.experiments.v4_corrected.leakage import audit_leakage
from gal_qwen.experiments.v4_corrected.pilot import PILOT_ARMS, PilotRunner
from gal_qwen.experiments.v4_corrected.runner import DEFAULT_MODEL, InferenceConfig

PREREG_DIR = Path(__file__).resolve().parent / "preregistration"
LOCK_PATH = PREREG_DIR / "LOCK.json"


def load_lock() -> Dict[str, Any]:
    if not LOCK_PATH.exists():
        raise SystemExit(
            f"preregistration lock not found at {LOCK_PATH}. "
            "The pilot must not run without a locked preregistration."
        )
    with LOCK_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="GAL Protocol 2.2 corrected — preregistered 10-seed pilot",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="validate every seed and print the plan; make no model calls",
    )
    parser.add_argument(
        "--output-dir",
        default=str(Path(__file__).resolve().parents[1] / "results"),
    )
    args = parser.parse_args()

    lock = load_lock()
    seeds = lock["seed_list"]
    arms = lock["arms"]
    settings = lock["generation_settings"]

    print("=" * 78)
    print("GAL PROTOCOL 2.2 — PREREGISTERED PILOT")
    print("=" * 78)
    print(f"preregistration sha256: {lock['preregistration_sha256']}")
    print(f"environment lock sha256: {lock['environment_lock_sha256']}")
    print(f"seeds: {seeds}")
    print(f"arms:  {arms}")
    print(f"model: {settings['model']}")
    print(f"planned evaluations: {lock['planned_evaluations']}")

    if args.dry_run:
        print()
        print("--- dry run: validating every seed (no model calls) ---")
        problems = []
        for seed in seeds:
            data = generate_dataset(seed)
            errors = [
                e for e in __import__(
                    "gal_qwen.experiments.v4_corrected.dataset",
                    fromlist=["validate_dataset"],
                ).validate_dataset(data)
            ]
            leaks = [
                f for f in audit_leakage(data)
                if f["leakage_type"] == "actual"
            ]
            status = "OK" if not errors and not leaks else "FAIL"
            print(
                f"  seed {seed}: {status} "
                f"(validation_errors={len(errors)}, actual_leaks={len(leaks)})"
            )
            if errors or leaks:
                problems.append(seed)
        if problems:
            print(f"\nFAILED seeds: {problems}")
            print("STOP: report and do not replace the seeds.")
            return 1
        print("\nAll preregistered seeds validated. Ready for execution.")
        return 0

    config = InferenceConfig(
        model=settings["model"],
        temperature=settings["temperature"],
        repeat_penalty=settings["repeat_penalty"],
        num_predict=settings["num_predict"],
        top_p=settings["top_p"],
        seed=settings["seed"],
        think=settings["think"],
        structured_output=settings["structured_output"],
    )

    runner = PilotRunner(
        seeds=seeds,
        arms=arms,
        output_dir=Path(args.output_dir),
        config=config,
    )
    summary = runner.run()

    print()
    print("=" * 78)
    print("PILOT COMPLETE — DESCRIPTIVE SUMMARY")
    print("=" * 78)
    for result in summary["results"]:
        for arm in result["arm_results"]:
            print(
                f"  seed {result['seed']} {arm['arm']:<34} "
                f"exact={arm['exact_match_accuracy']:.3f} "
                f"complete={arm['response_completion_rate']:.3f} "
                f"infra={arm['infrastructure_failure_rate']:.3f}"
            )

    print()
    print("Run the preregistered analysis with:")
    print("  .venv/bin/python -m gal_qwen.experiments.v4_corrected.report_pilot")
    return 0


if __name__ == "__main__":
    sys.exit(main())
