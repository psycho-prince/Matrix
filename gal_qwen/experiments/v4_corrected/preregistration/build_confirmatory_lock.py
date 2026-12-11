"""Build the immutable lock for the GAL Protocol 2.2 confirmatory extension.

Run with::

    .venv/bin/python -m gal_qwen.experiments.v4_corrected.preregistration.build_confirmatory_lock

Performs no model inference. Hashes the confirmatory preregistration, the
amended source files, the analysis module and the environment, and records
the frozen seed list, model configuration and planned sample size.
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

PREREGISTRATION_FILE = PREREG_DIR / "PREREGISTRATION_CONFIRMATORY_30_SEED.md"
PARENT_PREREGISTRATION_FILE = PREREG_DIR / "PREREGISTRATION_10_SEED_PILOT.md"
PARENT_LOCK_FILE = PREREG_DIR / "LOCK.json"
ENVIRONMENT_LOCK_FILE = PREREG_DIR / "ENVIRONMENT_LOCK.json"

CONFIRMATORY_SEEDS: List[int] = list(range(7311, 7341))
PILOT_SEEDS: List[int] = list(range(7301, 7311))

SOURCE_FILES = [
    "gal_qwen/experiments/v4_corrected/__init__.py",
    "gal_qwen/experiments/v4_corrected/arms.py",
    "gal_qwen/experiments/v4_corrected/analysis.py",
    "gal_qwen/experiments/v4_corrected/budget.py",
    "gal_qwen/experiments/v4_corrected/budget_arms.py",
    "gal_qwen/experiments/v4_corrected/confirmatory_runner.py",
    "gal_qwen/experiments/v4_corrected/dataset.py",
    "gal_qwen/experiments/v4_corrected/leakage.py",
    "gal_qwen/experiments/v4_corrected/memory.py",
    "gal_qwen/experiments/v4_corrected/metrics.py",
    "gal_qwen/experiments/v4_corrected/persistence.py",
    "gal_qwen/experiments/v4_corrected/pilot.py",
    "gal_qwen/experiments/v4_corrected/pilot_runner.py",
    "gal_qwen/experiments/v4_corrected/report_confirmatory.py",
    "gal_qwen/experiments/v4_corrected/report_pilot.py",
    "gal_qwen/experiments/v4_corrected/report_writer.py",
    "gal_qwen/experiments/v4_corrected/report_writer_confirmatory.py",
    "gal_qwen/experiments/v4_corrected/runner.py",
    "gal_qwen/experiments/v4_corrected/tokenization.py",
    "gal_qwen/experiments/v4_corrected/assets/qwen3_tokenizer.json",
    "gal_qwen/experiments/v4_corrected/assets/qwen3_tokenizer_config.json",
    "gal_qwen/experiments/v4_corrected/audit/audit_harness.py",
    "gal_qwen/experiments/v4_corrected/audit/IMPLEMENTATION_AUDIT.md",
    "gal_qwen/experiments/v4_corrected/audit/CONTEXT_BUDGET_DESIGN.md",
    "gal_qwen/experiments/v4_corrected/audit/probe_wdr_amendment.py",
    "gal_qwen/experiments/v4_corrected/audit/probe_amendment_budget.py",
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
    from gal_qwen.experiments.v4_corrected.budget import (
        BUDGET_POLICY_AMENDMENT,
        BUDGET_POLICY_VERSION,
        WITHDRAWN_VALUE,
        WITHDRAWN_VALUE_LEGACY,
    )
    from gal_qwen.experiments.v4_corrected.dataset import PROTOCOL_VERSION
    from gal_qwen.experiments.v4_corrected.pilot import PILOT_ARMS

    with ENVIRONMENT_LOCK_FILE.open("r", encoding="utf-8") as handle:
        env_lock = json.load(handle)
    with PARENT_LOCK_FILE.open("r", encoding="utf-8") as handle:
        parent_lock = json.load(handle)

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

        "preregistration_path": str(
            PREREGISTRATION_FILE.relative_to(REPO_ROOT)
        ),
        "preregistration_sha256": sha256_file(PREREGISTRATION_FILE),

        "parent_pilot_preregistration_sha256": sha256_file(
            PARENT_PREREGISTRATION_FILE
        ),
        "parent_lock_sha256": sha256_file(PARENT_LOCK_FILE),
        "parent_pilot_seed_list": parent_lock.get("seed_list"),

        "environment_lock_sha256": sha256_file(ENVIRONMENT_LOCK_FILE),

        "analysis_version": ANALYSIS_VERSION,
        "analysis_source_sha256": analysis_fingerprint(),

        "dataset_generation_version": PROTOCOL_VERSION,
        "context_budget_policy_version": BUDGET_POLICY_VERSION,
        "budget_policy_amendment": BUDGET_POLICY_AMENDMENT,
        "amendment": {
            "id": BUDGET_POLICY_AMENDMENT,
            "field": "budget.WITHDRAWN_VALUE",
            "legacy_value": WITHDRAWN_VALUE_LEGACY,
            "amended_value": WITHDRAWN_VALUE,
            "selection_criterion": (
                "must produce an abstention token on the unanswerable task "
                "in both the governed arm (E) and the raw-successor arm "
                "(D+), on the two already-observed seeds 7300 and 7301"
            ),
            "selection_probe": (
                "gal_qwen/experiments/v4_corrected/audit/"
                "probe_wdr_amendment.py"
            ),
            "budget_impact": {
                "max_abs_E_minus_D_tokens": 5,
                "tolerance_tokens": 5,
                "within_tolerance": True,
            },
            "primary_outcome_invariance_verified_by_test": (
                "gal_qwen/experiments/v4_corrected/tests/test_amendment_a1.py::"
                "test_primary_outcome_is_invariant_to_the_amendment"
            ),
        },

        "source_sha256": source_hashes,

        "seed_list": CONFIRMATORY_SEEDS,
        "excluded_seeds": {
            "7300": "smoke-test seed, already observed",
            "7301-7310": "parent pilot seeds; used only in the secondary "
                         "pooled sensitivity analysis",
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

        "planned_seeds": len(CONFIRMATORY_SEEDS),
        "planned_arms": len(PILOT_ARMS),
        "planned_tasks_per_arm_per_seed": tasks_per_arm_per_seed,
        "planned_evaluations": (
            len(CONFIRMATORY_SEEDS)
            * len(PILOT_ARMS)
            * tasks_per_arm_per_seed
        ),

        "analysis_plan": {
            "primary_analysis": "confirmatory-only (seeds 7311-7340, n=30)",
            "secondary_analysis": (
                "pooled sensitivity (seeds 7301-7340, n=40); valid because "
                "the primary outcome is invariant to Amendment A1"
            ),
            "primary_outcome": (
                "exact_match_accuracy on valid, answerable tasks; denominator "
                "= responses with result_status 'scored'"
            ),
            "primary_test": (
                "paired sign-flip permutation; exact enumeration when n<=12, "
                "Monte Carlo with 100000 permutations and RNG seed 20261118 "
                "when n=30; the method is recorded per hypothesis"
            ),
            "effect_sizes": [
                "paired mean difference",
                "Cliff's delta",
                "Cohen's d_z",
            ],
            "confidence_interval": (
                "95% percentile bootstrap, 10000 resamples, RNG seed 20261118"
            ),
            "multiplicity": "Holm-Bonferroni over 5 primary hypotheses",
            "alpha": 0.05,
            "experimental_unit": "seed (n=30 confirmatory, n=40 pooled)",
            "primary_hypotheses": ["H1", "H2", "H3", "H4", "H5"],
            "supplementary_contrasts": ["S1", "S3", "S4", "S5", "S6"],
            "note_on_H5": (
                "H5 (E vs D+) is a NEW hypothesis specified after the pilot; "
                "the pilot's S2 result is NOT pooled into its evidence"
            ),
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
            "This lock is immutable. The confirmatory preregistration it "
            "hashes must not be altered.",
            "Amendment A1 changes one field: budget.WITHDRAWN_VALUE. Its "
            "selection criterion, budget impact and primary-outcome "
            "invariance are recorded above and are independently testable.",
            "The working tree is intentionally dirty: it contains the "
            "uncommitted corrected implementation and all pre-existing "
            "uncommitted work. No commit was made; no history was rewritten.",
        ],
    }


def main() -> int:
    lock = build_lock()
    path = PREREG_DIR / "CONFIRMATORY_LOCK.json"
    with path.open("w", encoding="utf-8") as handle:
        json.dump(lock, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print(json.dumps({
        "preregistration_sha256": lock["preregistration_sha256"],
        "parent_pilot_sha256": lock["parent_pilot_preregistration_sha256"],
        "amendment": lock["budget_policy_amendment"],
        "source_files_hashed": len(lock["source_sha256"]),
        "seed_range": [lock["seed_list"][0], lock["seed_list"][-1]],
        "n_seeds": lock["planned_seeds"],
        "planned_evaluations": lock["planned_evaluations"],
        "approval_status": lock["approval_status"],
        "written": str(path),
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
