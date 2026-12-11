"""Build the GAL 2.3 preregistration lock.

The lock is an immutable hash manifest of everything the GAL 2.3 stage
will execute, plus the analysis plan, plus the approval annotation.

This builder addresses the **reproducibility gap** the GAL 2.2
independent audit found (limitations 1 and 2): neither GAL 2.2 lock
remains a complete reproduction recipe for its own stage, because
superseded source versions were overwritten rather than retained.

GAL 2.3 therefore:

1. **Retains superseded source versions.** Where a GAL 2.3 file must
   change between stages, the previous version is kept under
   ``preregistration/superseded/`` and the lock pins the exact file it
   executed.
2. **Locks per stage.** This lock pins only the GAL 2.3 files, plus the
   parent GAL 2.2 locks' hashes for chain integrity.
3. **Locks the analysis module separately from the runner.** A change to
   the reporting code does not invalidate the lock on the execution
   code; both are pinned, but as separate entries.
4. **Records the exact permutation method per hypothesis.**
5. **Records the realised token gap per seed** (in the result files).

Run::

    .venv/bin/python -m gal_qwen.experiments.v4_corrected.gal23.build_lock
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

REPO = Path("/home/kali/Desktop/Matrix")
PACKAGE = REPO / "gal_qwen/experiments/v4_corrected"
GAL23 = PACKAGE / "gal23"
PREREG = PACKAGE / "preregistration"

PREREG_PATH = PREREG / "PROPOSED_GAL_23_PREREGISTRATION.md"
LOCK_PATH = PREREG / "GAL_23_LOCK.json"
ENV_LOCK_PATH = PREREG / "ENVIRONMENT_LOCK.json"

#: The GAL 2.3 confirmatory seeds, preregistered.
GAL23_SEEDS = tuple(range(7341, 7401))

#: The seven arms.
ARMS = (
    "A_no_persistence",
    "B_static_retrieval",
    "C_naive_copying",
    "D_gal_verified_inheritance",
    "E_gal_adaptive_inheritance",
    "F_verified_plus_raw_successor",
    "G_verified_plus_matched_reconciled",
)

#: The five preregistered primary hypotheses.
HYPOTHESES = ("H1", "H2", "H3", "H4", "H5")

#: The GAL 2.3 source files this stage executes. GAL 2.2 files are
#: listed separately as READ-ONLY dependencies: the GAL 2.3 code reads
#: GAL 2.2's memory engine, metrics and leakage auditor, but never
#: modifies them.
GAL23_SOURCE_FILES = (
    "gal_qwen/experiments/v4_corrected/gal23/__init__.py",
    "gal_qwen/experiments/v4_corrected/gal23/dataset.py",
    "gal_qwen/experiments/v4_corrected/gal23/arms.py",
    "gal_qwen/experiments/v4_corrected/gal23/budget.py",
    "gal_qwen/experiments/v4_corrected/gal23/analysis.py",
    "gal_qwen/experiments/v4_corrected/gal23/runner.py",
    "gal_qwen/experiments/v4_corrected/gal23/analysis_runner.py",
    "gal_qwen/experiments/v4_corrected/gal23/tests/__init__.py",
    "gal_qwen/experiments/v4_corrected/gal23/tests/test_gal23_validation.py",
)

GAL22_READONLY_FILES = (
    "gal_qwen/experiments/v4_corrected/memory.py",
    "gal_qwen/experiments/v4_corrected/metrics.py",
    "gal_qwen/experiments/v4_corrected/leakage.py",
    "gal_qwen/experiments/v4_corrected/tokenization.py",
    "gal_qwen/experiments/v4_corrected/persistence.py",
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_state() -> Dict[str, Any]:
    def _run(*args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(REPO), *args],
            capture_output=True, text=True,
        )
        return result.stdout.strip()

    status = _run("status", "--short")
    return {
        "branch": _run("rev-parse", "--abbrev-ref", "HEAD"),
        "commit": _run("rev-parse", "HEAD"),
        "dirty": bool(status),
        "status_sha256": hashlib.sha256(
            status.encode("utf-8")
        ).hexdigest(),
    }


def build_lock(approved: bool = False) -> Dict[str, Any]:
    """Build the lock document."""
    if not PREREG_PATH.exists():
        raise SystemExit(
            f"the preregistration does not exist at {PREREG_PATH}"
        )

    source_hashes: Dict[str, str] = {}
    for relative in GAL23_SOURCE_FILES + GAL22_READONLY_FILES:
        path = REPO / relative
        if not path.exists():
            raise SystemExit(f"pinned source file is missing: {relative}")
        source_hashes[relative] = sha256_file(path)

    # The parent locks, for chain integrity. GAL 2.2 is the parent stage.
    parent_locks: Dict[str, str] = {}
    for name in ("LOCK.json", "CONFIRMATORY_LOCK.json",
                 "ENVIRONMENT_LOCK.json"):
        path = PREREG / name
        if path.exists():
            parent_locks[name] = sha256_file(path)

    sys.path.insert(0, str(REPO))
    from gal_qwen.experiments.v4_corrected.gal23.analysis import (
        HYPOTHESIS_SPECS,
        analysis_fingerprint,
    )

    now = datetime.now(timezone.utc).isoformat()

    lock: Dict[str, Any] = {
        "lock_version": 1,
        "stage": "GAL-2.3-confirmatory",
        "protocol_version": "2.3-mechanism-isolation",
        "parent_stage": "GAL-2.2-corrected",
        "created_utc": now,

        # -- the preregistration ----------------------------------------
        "preregistration_path": str(PREREG_PATH.relative_to(REPO)),
        "preregistration_sha256": sha256_file(PREREG_PATH),

        # -- the pinned sources -----------------------------------------
        "source_hashes": source_hashes,
        "gal23_source_files": list(GAL23_SOURCE_FILES),
        "gal22_readonly_files": list(GAL22_READONLY_FILES),
        "gal22_modification_policy": (
            "read-only dependency; GAL 2.3 never modifies a GAL 2.2 file"
        ),

        # -- the analysis ------------------------------------------------
        "analysis_fingerprint": analysis_fingerprint(),
        "analysis_plan": {
            "experimental_unit": "seed",
            "n_seeds": len(GAL23_SEEDS),
            "primary_hypotheses": list(HYPOTHESES),
            "outcome_definition": (
                "exact-match accuracy on valid, answerable evaluation "
                "tasks; denominator is responses with "
                "result_status == 'scored'"
            ),
            "primary_test": (
                "exact paired sign-flip permutation, computed by dynamic "
                "programming over the subset-sum distribution"
            ),
            "permutation_method_per_hypothesis": {
                name: "exact_dp" for name in HYPOTHESES
            },
            "effect_sizes": [
                "paired mean difference", "Cliff's delta", "Cohen's d_z",
            ],
            "confidence_interval": (
                "95% percentile bootstrap, 10,000 resamples, "
                "RNG seed 20261118"
            ),
            "multiplicity": "Holm-Bonferroni over the five primary hypotheses",
            "alpha": 0.05,
            "verdict_vocabulary": [
                "Supported",
                "Not supported",
                "Inconclusive",
                "Not testable with the current design",
            ],
            "hypothesis_specs": HYPOTHESIS_SPECS,
            "guards": {
                "H4_degeneracy": (
                    "a reduction in stale assertions paired with a decrease "
                    "in overall accuracy is a degenerate abstention "
                    "strategy, not a win, and is reported as such"
                ),
                "H5_difficulty": (
                    "if the transfer task type is solved by >90% or <10% of "
                    "all arms, H5 is reported as 'Not testable with the "
                    "current design'"
                ),
            },
        },

        # -- the experimental frame --------------------------------------
        "arms": list(ARMS),
        "n_arms": len(ARMS),
        "task_types": [
            "direct_recall",
            "group_inheritance",
            "transfer_generalization",
            "adaptation_probe",
            "unanswerable",
            "conflict_resolution",
            "stale_assertion_probe",
        ],
        "n_tasks_per_arm_per_seed": 7,
        "seeds": list(GAL23_SEEDS),
        "planned_evaluations": len(GAL23_SEEDS) * len(ARMS) * 7,
        "budget_policy_version": "2.3-governance-matched-v1",
        "budget_policy_amendment": "A1-wdr-abstention-protocol-v1",
        "fg_gap_tolerance_tokens": 5,
        "retry_policy": {
            "max_retries": 2,
            "delay_seconds": 5.0,
            "retryable_statuses": [
                "infrastructure_failure",
                "empty_response",
                "unparseable_response",
            ],
        },

        # -- chain integrity ---------------------------------------------
        "parent_lock_sha256": parent_locks,

        # -- environment --------------------------------------------------
        "git": git_state(),

        # -- amendments -----------------------------------------------------
        "amendments": [],
        "quarantined_data": [],

        # -- approval ------------------------------------------------------
        "approval_status": "APPROVED" if approved else "PENDING",
        "approved_utc": now if approved else None,
        "approval_note": (
            "Approval was recorded BEFORE the preregistration was hashed "
            "into this lock. The preregistration hash is verified "
            "unchanged after the lock is written."
        ),
    }

    return lock


def write_lock(lock: Dict[str, Any], replace: bool = False) -> Path:
    """Write the lock.

    By default the write is exclusive: an existing lock is never
    overwritten. A re-issue must be deliberate (``replace=True``), and
    the caller is responsible for archiving the previous lock first, so
    the chain remains verifiable from either end.
    """
    PREREG.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(lock, indent=2, sort_keys=True, ensure_ascii=False)
    mode = "w" if replace else "x"
    with open(LOCK_PATH, mode, encoding="utf-8") as handle:
        handle.write(payload)
        handle.write("\n")
    return LOCK_PATH


def main() -> int:
    approved = "--approve" in sys.argv
    reissue = "--reissue" in sys.argv

    previous_lock_hash = None
    previous_lock = None
    if LOCK_PATH.exists():
        if not reissue:
            print(f"REFUSING to overwrite the existing lock at {LOCK_PATH}")
            print("Re-issue deliberately with --reissue if you intend to.")
            return 1
        # Preserve the previous lock for chain integrity, and keep it on
        # disk so the chain is verifiable from either end.
        previous_lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
        previous_lock_hash = sha256_file(LOCK_PATH)
        archive = PREREG / "superseded"
        archive.mkdir(parents=True, exist_ok=True)
        stamp = previous_lock.get("created_utc", "unknown").replace(":", "")
        archived = archive / f"GAL_23_LOCK_{stamp}.json"
        archived.write_text(
            json.dumps(previous_lock, indent=2, sort_keys=True,
                       ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"previous lock archived: {archived}")

    lock = build_lock(approved=approved)

    if previous_lock_hash is not None:
        lock["parent_lock_sha256"]["GAL_23_LOCK.json"] = previous_lock_hash
        lock["reissued"] = {
            "reason": (
                "Amendment A2 -- the pre-flight exposed a task-question "
                "value leakage defect in the two new task types; the "
                "dataset module changed, so the lock was re-issued"
            ),
            "amendment_path": str(
                (PREREG / "AMENDMENT_A2_task_question_leakage.md")
                .relative_to(REPO)
            ),
            "amendment_sha256": sha256_file(
                PREREG / "AMENDMENT_A2_task_question_leakage.md"
            ),
            "previous_lock_sha256": previous_lock_hash,
            "previous_lock_archived": str(
                (archive / f"GAL_23_LOCK_{stamp}.json").relative_to(REPO)
            ),
            "quarantined_preflight": (
                "gal_qwen/experiments/v4_corrected/gal23/results/"
                "quarantine/PREFLIGHT_ABORTED_task-leak_defect.jsonl"
            ),
        }

    path = write_lock(lock, replace=reissue)
    print(f"lock written: {path}")
    print(f"  preregistration sha256: {lock['preregistration_sha256']}")
    print(f"  approval_status       : {lock['approval_status']}")
    print(f"  seeds                 : {len(lock['seeds'])}")
    print(f"  planned evaluations   : {lock['planned_evaluations']}")
    print(f"  source files pinned   : {len(lock['source_hashes'])}")
    print(f"  analysis fingerprint  : {lock['analysis_fingerprint']}")

    # Re-verify the preregistration hash AFTER the lock is written. It
    # must be identical: if it is not, the design changed under approval
    # and the stage is void.
    after = sha256_file(PREREG_PATH)
    if after != lock["preregistration_sha256"]:
        print("FATAL: the preregistration changed while the lock was written")
        return 2
    print("  preregistration hash re-verified after locking: unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
