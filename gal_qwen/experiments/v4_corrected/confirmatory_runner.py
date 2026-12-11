"""GAL Protocol 2.2 corrected — confirmatory extension runner.

Executes the preregistered confirmatory seed list (7311–7340) under the
amended protocol (Amendment A1) and writes immutable per-seed result
files plus an append-only evaluation ledger.

The seed list, arms and generation settings are fixed by
``preregistration/CONFIRMATORY_LOCK.json``. This module does **not**
accept arbitrary seeds.

Run::

    .venv/bin/python -m gal_qwen.experiments.v4_corrected.confirmatory_runner
    .venv/bin/python -m gal_qwen.experiments.v4_corrected.confirmatory_runner --dry-run
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from gal_qwen.experiments.v4_corrected.dataset import generate_dataset, validate_dataset
from gal_qwen.experiments.v4_corrected.leakage import audit_leakage
from gal_qwen.experiments.v4_corrected.pilot import PILOT_ARMS, PilotRunner
from gal_qwen.experiments.v4_corrected.runner import InferenceConfig

PREREG_DIR = Path(__file__).resolve().parent / "preregistration"
LOCK_PATH = PREREG_DIR / "CONFIRMATORY_LOCK.json"

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def load_lock() -> Dict[str, Any]:
    if not LOCK_PATH.exists():
        raise SystemExit(
            f"confirmatory lock not found at {LOCK_PATH}. "
            "The extension must not run without a locked preregistration."
        )
    with LOCK_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="GAL Protocol 2.2 — preregistered confirmatory extension",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="validate every seed and print the plan; make no model calls",
    )
    parser.add_argument("--output-dir", default=str(RESULTS_DIR))
    args = parser.parse_args()

    lock = load_lock()
    seeds = lock["seed_list"]
    arms = lock["arms"]
    settings = lock["generation_settings"]

    print("=" * 78)
    print("GAL PROTOCOL 2.2 — CONFIRMATORY EXTENSION")
    print("=" * 78)
    print(f"preregistration sha256: {lock['preregistration_sha256']}")
    print(f"amendment:              {lock['budget_policy_amendment']}")
    print(f"parent pilot sha256:    {lock['parent_pilot_preregistration_sha256']}")
    print(f"seeds: {seeds[0]}–{seeds[-1]} ({len(seeds)} seeds)")
    print(f"arms:  {len(arms)}")
    print(f"model: {settings['model']}")
    print(f"planned evaluations: {lock['planned_evaluations']}")

    if args.dry_run:
        print()
        print("--- dry run: validating every seed (no model calls) ---")
        problems = []
        for seed in seeds:
            data = generate_dataset(seed)
            errors = validate_dataset(data)
            leaks = [
                f for f in audit_leakage(data)
                if f["leakage_type"] == "actual"
            ]
            ok = not errors and not leaks
            print(
                f"  seed {seed}: {'OK' if ok else 'FAIL'} "
                f"(validation_errors={len(errors)}, actual_leaks={len(leaks)})"
            )
            if not ok:
                problems.append(seed)
        if problems:
            print(f"\nFAILED seeds: {problems}")
            print("STOP: report and do not replace the seeds.")
            return 1
        print("\nAll confirmatory seeds validated. Ready for execution.")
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
    print("CONFIRMATORY EXTENSION COMPLETE")
    print("=" * 78)
    for result in summary["results"]:
        cells = "  ".join(
            f"{a['arm'].split('_')[0]}={a['exact_match_accuracy']:.2f}"
            for a in result["arm_results"]
        )
        print(f"  seed {result['seed']}: {cells}")

    print()
    print("Run the preregistered analysis with:")
    print("  .venv/bin/python -m gal_qwen.experiments.v4_corrected.report_confirmatory")
    return 0


if __name__ == "__main__":
    sys.exit(main())
