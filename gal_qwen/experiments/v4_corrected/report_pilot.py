"""GAL Protocol 2.2 corrected — preregistered pilot analysis and report.

Reads the immutable per-seed pilot result files, applies the statistical
plan fixed in ``preregistration/PREREGISTRATION_10_SEED_PILOT.md``, and
writes the machine-readable aggregate plus the markdown report.

This module performs **no model inference**. It only reads results and
computes statistics that were specified before the data existed.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from gal_qwen.experiments.v4_corrected.analysis import (
    ANALYSIS_VERSION,
    SeedArmResult,
    apply_holm,
    descriptive_summary,
    load_seed_results,
    run_hypothesis,
)

# Pilot result files live alongside the other experiment results, one level
# up. Reports belong inside this package, per the preregistration.
PKG = Path(__file__).resolve().parent
RESULTS_DIR = PKG.parents[0] / "results"
REPORTS_DIR = PKG / "reports"

ARM_A = "A_no_persistence"
ARM_B = "B_static_retrieval"
ARM_C = "C_naive_copying"
ARM_D = "D_gal_verified_inheritance"
ARM_E = "E_gal_adaptive_inheritance"
ARM_DPLUS = "Dplus_raw_successor_observations"

# The preregistered primary family.
PRIMARY_HYPOTHESES = [
    ("H1", "Arm E achieves higher exact-match accuracy than Arm B under a "
           "controlled information budget", ARM_E, ARM_B, None),
    ("H2", "Arm E achieves higher exact-match accuracy than Arm D under a "
           "controlled information budget", ARM_E, ARM_D, None),
    ("H3", "Arm D achieves higher exact-match accuracy than Arm C when "
           "rejected claims are relevant", ARM_D, ARM_C, None),
    ("H4", "Arm E has lower error rates on adaptation and contradiction-"
           "resolution tasks than Arm D", ARM_E, ARM_D, "adaptation_probe"),
]

SUPPLEMENTARY = [
    ("S1", "Information availability alone (D+ vs D)", ARM_DPLUS, ARM_D, None),
    ("S2", "State-transition behaviour alone (E vs D+)", ARM_E, ARM_DPLUS, None),
    ("S3", "Information quality via verification (B vs D)", ARM_B, ARM_D, None),
    ("S4", "Does any memory help (A vs B)", ARM_A, ARM_B, None),
    ("S5", "Does naive copying introduce harmful inherited knowledge "
           "(B vs C)", ARM_B, ARM_C, None),
]


def load_all_results(results_dir: Path = RESULTS_DIR) -> Dict[int, Dict[str, SeedArmResult]]:
    """Load every immutable pilot result file, keyed by seed."""
    by_seed: Dict[int, Dict[str, SeedArmResult]] = {}
    files = sorted(results_dir.glob("pilot_v4corrected_seed*.json"))
    if not files:
        raise SystemExit(
            f"no pilot result files found in {results_dir}. "
            "The pilot must be executed before analysis."
        )
    for path in files:
        per_arm = load_seed_results(str(path))
        if not per_arm:
            continue
        seed = next(iter(per_arm.values())).seed
        # If several runs exist for one seed, keep the most recent file.
        by_seed[seed] = per_arm
    return by_seed


def _subset(
    arm_results: Sequence[SeedArmResult],
    task_type: Optional[str],
) -> List[SeedArmResult]:
    """Restrict an arm's per-seed results to one task type."""
    if task_type is None:
        return list(arm_results)

    out = []
    for result in arm_results:
        stats = result.by_task_type.get(task_type)
        if not stats:
            continue
        out.append(SeedArmResult(
            seed=result.seed,
            arm=result.arm,
            exact_match_accuracy=float(stats["exact_match_accuracy"]),
            semantic_containment_accuracy=float(
                stats.get("semantic_containment_accuracy", 0.0)
            ),
            valid_responses=int(stats.get("valid_responses", 0)),
            correct_responses=int(stats.get("total_correct", 0)),
            empty_responses=int(stats.get("empty_responses", 0)),
            unparseable_responses=int(stats.get("unparseable_responses", 0)),
            infrastructure_failures=int(
                stats.get("infrastructure_failures", 0)
            ),
            intended_tasks=int(stats.get("n_tasks", 0)),
            by_task_type={task_type: stats},
        ))
    return out


def _arm_means(by_seed: Dict[int, Dict[str, SeedArmResult]], arm: str):
    """Per-seed results for one arm, using ALL tasks (including abstention)."""
    return [
        by_seed[seed][arm] for seed in sorted(by_seed) if arm in by_seed[seed]
    ]


def _answerable_means(
    by_seed: Dict[int, Dict[str, SeedArmResult]],
    arm: str,
) -> List[SeedArmResult]:
    """Per-seed results restricted to ANSWERABLE tasks.

    This is the preregistered primary outcome: exact-match accuracy on
    valid, answerable tasks. The unanswerable task is excluded because it
    has no oracle answer; it is measured separately by the abstention
    secondary outcome. The exclusion is determined by the dataset before
    inference and is identical for every arm.
    """
    out: List[SeedArmResult] = []
    for seed in sorted(by_seed):
        result = by_seed[seed].get(arm)
        if result is None:
            continue
        intended = 0
        correct = 0
        valid = 0
        for task_type, stats in result.by_task_type.items():
            if task_type == "unanswerable":
                continue
            intended += int(stats.get("n_tasks", 0))
            correct += int(stats.get("total_correct", 0))
            valid += int(stats.get("valid_responses", stats.get("n_tasks", 0)))
        out.append(SeedArmResult(
            seed=seed,
            arm=arm,
            exact_match_accuracy=(correct / valid) if valid else 0.0,
            semantic_containment_accuracy=0.0,
            valid_responses=valid,
            correct_responses=correct,
            empty_responses=0,
            unparseable_responses=0,
            infrastructure_failures=0,
            intended_tasks=intended,
            by_task_type={
                k: v for k, v in result.by_task_type.items()
                if k != "unanswerable"
            },
        ))
    return out


def run_analysis(by_seed: Dict[int, Dict[str, SeedArmResult]]) -> Dict[str, Any]:
    """Execute the preregistered analysis plan."""
    arms_present = sorted({
        arm for per_arm in by_seed.values() for arm in per_arm
    })

    # ---- descriptives --------------------------------------------------
    descriptives = {}
    for arm in arms_present:
        descriptives[arm] = descriptive_summary(_arm_means(by_seed, arm))
        descriptives[arm]["answerable_only"] = descriptive_summary(
            _answerable_means(by_seed, arm)
        )

    # ---- per task type -------------------------------------------------
    task_types = sorted({
        task_type
        for per_arm in by_seed.values()
        for arm_result in per_arm.values()
        for task_type in arm_result.by_task_type
    })

    by_task_type: Dict[str, Any] = {}
    for task_type in task_types:
        by_task_type[task_type] = {}
        for arm in arms_present:
            subset = _subset(_arm_means(by_seed, arm), task_type)
            if subset:
                by_task_type[task_type][arm] = descriptive_summary(subset)

    # ---- primary hypotheses -------------------------------------------
    primary_results = []
    for key, label, arm_x, arm_y, task_type in PRIMARY_HYPOTHESES:
        if arm_x not in arms_present or arm_y not in arms_present:
            continue
        x = _subset(_answerable_means(by_seed, arm_x), task_type)
        y = _subset(_answerable_means(by_seed, arm_y), task_type)
        if len(x) != len(y) or not x:
            primary_results.append({
                "key": key, "label": label, "verdict": "Not testable with the "
                "current design", "exploratory": task_type is not None,
                "notes": "no paired observations available",
            })
            continue

        result, _ = run_hypothesis(key, label, arm_x, arm_y, x, y)
        result.exploratory = task_type is not None
        if task_type:
            result.notes += f"; restricted to task_type={task_type}"
        primary_results.append(result)

    # Apply Holm to the primary family only.
    testable = [r for r in primary_results if hasattr(r, "raw_p_value")]
    if testable:
        apply_holm(testable)
    primary_payload = [
        r.as_dict() if hasattr(r, "as_dict") else r for r in primary_results
    ]

    # ---- supplementary contrasts (exploratory) ------------------------
    supplementary_payload = []
    for key, label, arm_x, arm_y, task_type in SUPPLEMENTARY:
        if arm_x not in arms_present or arm_y not in arms_present:
            continue
        x = _subset(_answerable_means(by_seed, arm_x), task_type)
        y = _subset(_answerable_means(by_seed, arm_y), task_type)
        if not x or not y:
            continue
        result, _ = run_hypothesis(key, label, arm_x, arm_y, x, y)
        payload = result.as_dict()
        payload["exploratory"] = True
        payload["verdict"] = (
            "Supported (exploratory)" if result.raw_p_value <= 0.05
            and result.mean_difference > 0
            else "Not supported (exploratory, opposite direction)"
            if result.raw_p_value <= 0.05
            else "Inconclusive (exploratory)"
        )
        supplementary_payload.append(payload)

    # ---- secondary outcomes -------------------------------------------
    secondary = compute_secondary_outcomes(by_seed, arms_present)

    # ---- robustness ----------------------------------------------------
    robustness = compute_robustness(by_seed, arms_present)

    return {
        "analysis_version": ANALYSIS_VERSION,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "n_seeds": len(by_seed),
        "seeds": sorted(by_seed),
        "arms": arms_present,
        "descriptives": descriptives,
        "by_task_type": by_task_type,
        "primary_hypotheses": primary_payload,
        "supplementary_contrasts": supplementary_payload,
        "secondary_outcomes": secondary,
        "robustness": robustness,
    }


def compute_secondary_outcomes(
    by_seed: Dict[int, Dict[str, SeedArmResult]],
    arms_present: Sequence[str],
) -> Dict[str, Any]:
    """Compute the preregistered secondary outcomes."""
    out: Dict[str, Any] = {}

    # Response parse success and latency/token usage are in the result
    # files; aggregate them from the ledger-free per-arm metrics.
    for arm in arms_present:
        results = _arm_means(by_seed, arm)
        intended = sum(r.intended_tasks for r in results)
        valid = sum(r.valid_responses for r in results)
        correct = sum(r.correct_responses for r in results)
        empty = sum(r.empty_responses for r in results)
        unparse = sum(r.unparseable_responses for r in results)
        infra = sum(r.infrastructure_failures for r in results)

        out[arm] = {
            "intended_tasks": intended,
            "valid_responses": valid,
            "correct_responses": correct,
            "incorrect_responses": valid - correct,
            "empty_responses": empty,
            "unparseable_responses": unparse,
            "infrastructure_failures": infra,
            "response_completion_rate": (valid / intended) if intended else 0.0,
            "valid_response_accuracy": (correct / valid) if valid else 0.0,
            "intention_to_evaluate_accuracy": (
                (correct / intended) if intended else 0.0
            ),
            "response_parse_success": (valid / intended) if intended else 0.0,
            "task_accounting_ok": (
                valid + empty + unparse + infra == intended
            ),
        }
    return out


def compute_robustness(
    by_seed: Dict[int, Dict[str, SeedArmResult]],
    arms_present: Sequence[str],
) -> Dict[str, Any]:
    """Robustness and consistency checks."""
    out: Dict[str, Any] = {}

    # Seed-level consistency: how often does each arm lead the field?
    wins = {arm: 0 for arm in arms_present}
    ties = 0
    for seed in sorted(by_seed):
        per_arm = by_seed[seed]
        accuracies = {
            arm: r.exact_match_accuracy
            for arm, r in per_arm.items() if arm in arms_present
        }
        best = max(accuracies.values())
        leaders = [a for a, v in accuracies.items() if v == best]
        if len(leaders) == 1:
            wins[leaders[0]] += 1
        else:
            ties += 1
    out["arm_wins_across_seeds"] = wins
    out["seed_ties"] = ties
    out["n_seeds"] = len(by_seed)

    # Infrastructure failures, separately classified.
    out["infrastructure_failures_by_arm"] = {
        arm: sum(r.infrastructure_failures for r in _arm_means(by_seed, arm))
        for arm in arms_present
    }

    # Per-seed spread of the primary contrast.
    def _pair_diff(arm_x: str, arm_y: str) -> Dict[str, float]:
        """Per-seed answerable-only difference, arm_x minus arm_y."""
        xs = {r.seed: r.exact_match_accuracy
              for r in _answerable_means(by_seed, arm_x)}
        ys = {r.seed: r.exact_match_accuracy
              for r in _answerable_means(by_seed, arm_y)}
        return {
            str(seed): round(xs[seed] - ys[seed], 4)
            for seed in sorted(set(xs) & set(ys))
        }

    out["per_seed_E_minus_D"] = _pair_diff(ARM_E, ARM_D)
    out["per_seed_E_minus_B"] = _pair_diff(ARM_E, ARM_B)
    out["per_seed_E_minus_Dplus"] = _pair_diff(ARM_E, ARM_DPLUS)
    out["per_seed_Dplus_minus_D"] = _pair_diff(ARM_DPLUS, ARM_D)
    return out


def write_report(analysis: Dict[str, Any], path: Path) -> Path:
    """Render the preregistered pilot report."""
    from gal_qwen.experiments.v4_corrected.report_writer import render_report

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_report(analysis), encoding="utf-8")
    return path


def main() -> int:
    by_seed = load_all_results()
    analysis = run_analysis(by_seed)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    json_path = REPORTS_DIR / "pilot_10_seed_aggregate.json"
    with json_path.open("w", encoding="utf-8") as handle:
        json.dump(analysis, handle, indent=2, sort_keys=True)
        handle.write("\n")

    md_path = write_report(analysis, REPORTS_DIR / "PILOT_10_SEED_REPORT.md")

    print(f"aggregate: {json_path}")
    print(f"report:    {md_path}")
    print()
    for arm, stats in sorted(analysis["descriptives"].items()):
        print(
            f"  {arm:<34} mean={stats['mean_exact_match_accuracy']:.3f} "
            f"sd={stats['sd_exact_match_accuracy']:.3f} "
            f"completion={stats['pooled_response_completion_rate']:.3f}"
        )
    print()
    for hyp in analysis["primary_hypotheses"]:
        print(
            f"  {hyp.get('key')}: {hyp.get('verdict')} "
            f"(raw p={hyp.get('raw_p_value', hyp.get('p_value'))}, "
            f"adj p={hyp.get('adjusted_p_value')})"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
