"""GAL Protocol 2.2 corrected — build the immutable preregistration lock.

Run with::

    .venv/bin/python -m gal_qwen.experiments.v4_corrected.preregistration.build_lock

This hashes the preregistration, the environment lock, the analysis
module and every source file that determines pilot behaviour, and records
the frozen seed list, model configuration and planned sample size.

It performs no model inference. Once written, the preregistration must not
be altered; a material change requires a new version and a documented
amendment.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

PKG = Path(__file__).resolve().parents[1]
REPO_ROOT = PKG.parents[2]
PREREG_DIR = Path(__file__).resolve().parent

PREREGISTRATION_FILE = PREREG_DIR / "PREREGISTRATION_10_SEED_PILOT.md"
ENVIRONMENT_LOCK_FILE = PREREG_DIR / "ENVIRONMENT_LOCK.json"

PILOT_SEEDS: List[int] = [
    7301, 7302, 7303, 7304, 7305, 7306, 7307, 7308, 7309, 7310,
]

SOURCE_FILES = [
    "gal_qwen/experiments/v4_corrected/__init__.py",
    "gal_qwen/experiments/v4_corrected/arms.py",
    "gal_qwen/experiments/v4_corrected/analysis.py",
    "gal_qwen/experiments/v4_corrected/budget.py",
    "gal_qwen/experiments/v4_corrected/budget_arms.py",
    "gal_qwen/experiments/v4_corrected/dataset.py",
    "gal_qwen/experiments/v4_corrected/leakage.py",
    "gal_qwen/experiments/v4_corrected/memory.py",
    "gal_qwen/experiments/v4_corrected/metrics.py",
    "gal_qwen/experiments/v4_corrected/persistence.py",
    "gal_qwen/experiments/v4_corrected/pilot.py",
    "gal_qwen/experiments/v4_corrected/pilot_runner.py",
    "gal_qwen/experiments/v4_corrected/runner.py",
    "gal_qwen/experiments/v4_corrected/tokenization.py",
    "gal_qwen/experiments/v4_corrected/assets/qwen3_tokenizer.json",
    "gal_qwen/experiments/v4_corrected/assets/qwen3_tokenizer_config.json",
    "gal_qwen/experiments/v4_corrected/audit/audit_harness.py",
    "gal_qwen/experiments/v4_corrected/audit/IMPLEMENTATION_AUDIT.md",
    "gal_qwen/experiments/v4_corrected/audit/CONTEXT_BUDGET_DESIGN.md",
    "run_experiment_v4_corrected.py",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git(*args: str) -> str:
    try:
        out = subprocess.run(
            ["git", *args],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        return out.stdout.strip()
    except Exception:
        return ""


def build_lock() -> Dict[str, Any]:
    from gal_qwen.experiments.v4_corrected.analysis import (
        ANALYSIS_VERSION,
        analysis_fingerprint,
    )
    from gal_qwen.experiments.v4_corrected.budget import BUDGET_POLICY_VERSION
    from gal_qwen.experiments.v4_corrected.dataset import PROTOCOL_VERSION
    from gal_qwen.experiments.v4_corrected.pilot import PILOT_ARMS

    with ENVIRONMENT_LOCK_FILE.open("r", encoding="utf-8") as handle:
        env_lock = json.load(handle)

    source_hashes = {}
    for relative in SOURCE_FILES:
        path = REPO_ROOT / relative
        source_hashes[relative] = (
            sha256_file(path) if path.exists() else "MISSING"
        )

    settings = env_lock["generation_settings"]
    tasks_per_arm_per_seed = 5

    return {
        "lock_version": 1,
        "locked_utc": datetime.now(timezone.utc).isoformat(),

        "preregistration_path": str(PREREGISTRATION_FILE.relative_to(REPO_ROOT)),
        "preregistration_sha256": sha256_file(PREREGISTRATION_FILE),

        "environment_lock_path": str(
            ENVIRONMENT_LOCK_FILE.relative_to(REPO_ROOT)
        ),
        "environment_lock_sha256": sha256_file(ENVIRONMENT_LOCK_FILE),

        "analysis_version": ANALYSIS_VERSION,
        "analysis_source_sha256": analysis_fingerprint(),

        "dataset_generation_version": PROTOCOL_VERSION,
        "context_budget_policy_version": BUDGET_POLICY_VERSION,

        "source_sha256": source_hashes,

        "seed_list": PILOT_SEEDS,
        "excluded_seeds": {
            "7300": "already observed in the smoke test; cannot be used "
                    "confirmatorily",
        },

        "arms": list(PILOT_ARMS),
        "primary_arms": [
            a for a in PILOT_ARMS if a != "Dplus_raw_successor_observations"
        ],
        "supplementary_arms": ["Dplus_raw_successor_observations"],

        "model_id": env_lock["model"].get("name"),
        "model_digest": env_lock["model"].get("digest"),
        "model_quantization": env_lock["model"].get("quantization_level"),

        "generation_settings": {
            "model": settings["model"],
            "temperature": settings["temperature"],
            "repeat_penalty": settings["repeat_penalty"],
            "num_predict": settings["num_predict"],
            "top_p": settings["top_p"],
            "seed": settings["seed"],
            "think": settings["think"],
            "structured_output": settings["structured_output"],
        },

        "planned_seeds": len(PILOT_SEEDS),
        "planned_arms": len(PILOT_ARMS),
        "planned_tasks_per_arm_per_seed": tasks_per_arm_per_seed,
        "planned_evaluations": (
            len(PILOT_SEEDS) * len(PILOT_ARMS) * tasks_per_arm_per_seed
        ),

        "analysis_plan": {
            "primary_outcome": (
                "exact_match_accuracy on valid, answerable tasks; denominator "
                "= responses with result_status 'scored'"
            ),
            "primary_test": (
                "exact paired sign-flip permutation test on per-seed "
                "differences; all 1024 assignments enumerated"
            ),
            "effect_sizes": [
                "paired mean difference",
                "Cliff's delta",
                "Cohen's d_z",
            ],
            "confidence_interval": (
                "95% percentile bootstrap, 10000 resamples, RNG seed 20261118"
            ),
            "multiplicity": "Holm-Bonferroni over 4 primary hypotheses",
            "alpha": 0.05,
            "experimental_unit": "seed (n=10)",
            "primary_hypotheses": ["H1", "H2", "H3", "H4"],
            "supplementary_contrasts": ["S1", "S2", "S3", "S4"],
        },

        "git": {
            "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
            "head_commit": git("rev-parse", "HEAD"),
            "head_subject": git("log", "-1", "--pretty=%s"),
            "status_short": git("status", "--short").splitlines(),
            "working_tree_dirty": bool(git("status", "--short")),
        },

        "approval_status": "PENDING_USER_APPROVAL",

        "notes": [
            "This lock is immutable. The preregistration it hashes must not "
            "be altered.",
            "A material design change requires a new lock version and a "
            "documented amendment; the original is retained.",
            "The working tree is intentionally dirty: it contains the "
            "uncommitted corrected implementation and all pre-existing "
            "uncommitted work. No commit was made; no history was rewritten.",
        ],
    }


def main() -> int:
    lock = build_lock()
    path = PREREG_DIR / "LOCK.json"
    with path.open("w", encoding="utf-8") as handle:
        json.dump(lock, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print(json.dumps({
        "preregistration_sha256": lock["preregistration_sha256"],
        "environment_lock_sha256": lock["environment_lock_sha256"],
        "analysis_source_sha256": lock["analysis_source_sha256"],
        "source_files_hashed": len(lock["source_sha256"]),
        "seed_list": lock["seed_list"],
        "arms": len(lock["arms"]),
        "planned_evaluations": lock["planned_evaluations"],
        "approval_status": lock["approval_status"],
        "written": str(path),
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
