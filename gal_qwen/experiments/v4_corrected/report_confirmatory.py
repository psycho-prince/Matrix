"""GAL Protocol 2.2 corrected — confirmatory extension analysis.

Applies the preregistered analysis plan to the confirmatory extension
(seeds 7311–7340) and, as a secondary sensitivity analysis, to the pooled
set (seeds 7301–7340).

The primary analysis is **confirmatory-only**. The pooled analysis is
secondary; its validity rests on the amendment-invariance of the primary
outcome, which is verified by a deterministic test.

Performs no model inference.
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
    paired_permutation_p,
)
from gal_qwen.experiments.v4_corrected.report_pilot import (
    ARM_A,
    ARM_B,
    ARM_C,
    ARM_D,
    ARM_DPLUS,
    ARM_E,
    _answerable_means,
    _subset,
)

# The confirmatory runner writes to <package>/results; the pilot wrote to
# <package>/../results. Both are read here.
PKG = Path(__file__).resolve().parent
RESULTS_DIR = PKG / "results"
PILOT_RESULTS_DIR = PKG.parent / "results"
REPORTS_DIR = PKG / "reports"

CONFIRMATORY_SEEDS = tuple(range(7311, 7341))
PILOT_SEEDS = tuple(range(7301, 7311))

# The confirmatory family adds H5 (E vs D+). H5 is a NEW hypothesis
# specified after the pilot; the pilot's S2 result is not pooled into it.
PRIMARY_HYPOTHESES = [
    ("H1", "Arm E achieves higher exact-match accuracy than Arm B under a "
           "controlled information budget", ARM_E, ARM_B, None),
    ("H2", "Arm E achieves higher exact-match accuracy than Arm D under a "
           "controlled information budget", ARM_E, ARM_D, None),
    ("H3", "Arm D achieves higher exact-match accuracy than Arm C when "
           "rejected claims are relevant", ARM_D, ARM_C, None),
    ("H4", "Arm E has lower error rates on adaptation and contradiction-"
           "resolution tasks than Arm D", ARM_E, ARM_D, "adaptation_probe"),
    ("H5", "Arm E achieves higher exact-match accuracy than Arm D+ under a "
           "generous information budget, isolating state-transition "
           "behaviour from information availability", ARM_E, ARM_DPLUS, None),
]

SUPPLEMENTARY = [
    ("S1", "Information availability alone (D+ vs D)", ARM_DPLUS, ARM_D, None),
    ("S3", "Information quality via verification (B vs D)", ARM_B, ARM_D, None),
    ("S4", "Does any memory help (A vs B)", ARM_A, ARM_B, None),
    ("S5", "Does naive copying introduce harmful inherited knowledge "
           "(B vs C)", ARM_B, ARM_C, None),
]


def load_confirmatory_results(
    results_dir: Path = RESULTS_DIR,
) -> Dict[int, Dict[str, SeedArmResult]]:
    """Load the confirmatory per-seed result files."""
    by_seed: Dict[int, Dict[str, SeedArmResult]] = {}
    files = sorted(results_dir.glob("pilot_v4corrected_seed*.json"))
    for path in files:
        per_arm = load_seed_results(str(path))
        if not per_arm:
            continue
        seed = next(iter(per_arm.values())).seed
        if seed in CONFIRMATORY_SEEDS:
            by_seed[seed] = per_arm
    return by_seed


def load_pilot_results(
    results_dir: Path = PILOT_RESULTS_DIR,
) -> Dict[int, Dict[str, SeedArmResult]]:
    """Load the parent pilot's per-seed result files."""
    by_seed: Dict[int, Dict[str, SeedArmResult]] = {}
    for path in sorted(results_dir.glob("pilot_v4corrected_seed*.json")):
        per_arm = load_seed_results(str(path))
        if not per_arm:
            continue
        seed = next(iter(per_arm.values())).seed
        if seed in PILOT_SEEDS:
            by_seed[seed] = per_arm
    return by_seed


def _run_test(
    key: str,
    label: str,
    arm_x: str,
    arm_y: str,
    by_seed: Dict[int, Dict[str, SeedArmResult]],
    task_type: Optional[str] = None,
) -> Dict[str, Any]:
    """Run one preregistered contrast with the n-appropriate permutation
    method."""
    x = _subset(_answerable_means(by_seed, arm_x), task_type)
    y = _subset(_answerable_means(by_seed, arm_y), task_type)

    from gal_qwen.experiments.v4_corrected.analysis import (
        bootstrap_paired_ci,
        cliffs_delta,
        cohens_dz,
        paired_differences,
        paired_mean_difference,
    )

    diffs = paired_differences(x, y)
    p_value, n_perm, n_extreme, method = paired_permutation_p(diffs)
    mean_diff = paired_mean_difference(diffs)
    ci_low, ci_high = bootstrap_paired_ci(diffs)
    cliffs = cliffs_delta(diffs)
    dz = cohens_dz(diffs)

    return {
        "key": key,
        "label": label,
        "arm_x": arm_x,
        "arm_y": arm_y,
        "outcome": "exact_match_accuracy",
        "task_type": task_type,
        "n_seeds": len(diffs),
        "mean_difference": mean_diff,
        "ci_95_low": ci_low,
        "ci_95_high": ci_high,
        "p_value": p_value,
        "raw_p_value": p_value,
        "adjusted_p_value": p_value,
        "cliffs_delta": cliffs,
        "cohens_dz": dz,
        "n_permutations": n_perm,
        "n_extreme": n_extreme,
        "permutation_method": method,
        "holm_rank": 0,
        "significant_after_holm": False,
        "verdict": "pending",
        "exploratory": task_type is not None,
        "notes": (
            f"{method} sign-flip permutation over {n_perm} assignments "
            f"({n_extreme} at least as extreme); percentile bootstrap CI "
            f"(10000 resamples, seed 20261118)"
        ),
    }


def _apply_holm(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Holm-Bonferroni over the primary family, recording verdicts."""
    from gal_qwen.experiments.v4_corrected.analysis import holm_bonferroni

    p_values = {r["key"]: r["raw_p_value"] for r in results}
    adjusted = holm_bonferroni(p_values)

    for result in results:
        info = adjusted[result["key"]]
        result["adjusted_p_value"] = info["adjusted_p"]
        result["holm_rank"] = info["holm_rank"]
        result["significant_after_holm"] = info["significant_at_0.05"]
        if result["significant_after_holm"] and result["mean_difference"] > 0:
            result["verdict"] = "Supported"
        elif result["significant_after_holm"] and result["mean_difference"] < 0:
            result["verdict"] = "Not supported (opposite direction)"
        else:
            result["verdict"] = "Inconclusive"
    return results


def analyse(
    by_seed: Dict[int, Dict[str, SeedArmResult]],
    label: str,
) -> Dict[str, Any]:
    """Run the full preregistered analysis on one seed set."""
    arms_present = sorted({
        arm for per_arm in by_seed.values() for arm in per_arm
    })

    descriptives = {}
    for arm in arms_present:
        stats = descriptive_summary(
            [by_seed[s][arm] for s in sorted(by_seed) if arm in by_seed[s]]
        )
        stats["answerable_only"] = descriptive_summary(
            _answerable_means(by_seed, arm)
        )
        descriptives[arm] = stats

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
            subset = _subset(
                _answerable_means(by_seed, arm), task_type
            )
            if subset:
                by_task_type[task_type][arm] = descriptive_summary(subset)

    primary = []
    for key, hyp_label, arm_x, arm_y, task_type in PRIMARY_HYPOTHESES:
        if arm_x not in arms_present or arm_y not in arms_present:
            continue
        primary.append(_run_test(
            key, hyp_label, arm_x, arm_y, by_seed, task_type
        ))
    primary = _apply_holm(primary)

    supplementary = []
    for key, sup_label, arm_x, arm_y, task_type in SUPPLEMENTARY:
        if arm_x not in arms_present or arm_y not in arms_present:
            continue
        payload = _run_test(
            key, sup_label, arm_x, arm_y, by_seed, task_type
        )
        payload["exploratory"] = True
        payload["verdict"] = (
            "Supported (exploratory)" if payload["raw_p_value"] <= 0.05
            and payload["mean_difference"] > 0
            else "Not supported (exploratory, opposite direction)"
            if payload["raw_p_value"] <= 0.05
            else "Inconclusive (exploratory)"
        )
        supplementary.append(payload)

    secondary = compute_secondary(by_seed, arms_present)
    robustness = compute_robustness(by_seed, arms_present)

    return {
        "label": label,
        "analysis_version": ANALYSIS_VERSION,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "n_seeds": len(by_seed),
        "seeds": sorted(by_seed),
        "arms": arms_present,
        "descriptives": descriptives,
        "by_task_type": by_task_type,
        "primary_hypotheses": primary,
        "supplementary_contrasts": supplementary,
        "secondary_outcomes": secondary,
        "robustness": robustness,
    }


def compute_secondary(
    by_seed: Dict[int, Dict[str, SeedArmResult]],
    arms_present: Sequence[str],
) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for arm in arms_present:
        results = [
            by_seed[s][arm] for s in sorted(by_seed) if arm in by_seed[s]
        ]
        intended = sum(r.intended_tasks for r in results)
        valid = sum(r.valid_responses for r in results)
        correct = sum(r.correct_responses for r in results)
        empty = sum(r.empty_responses for r in results)
        unparse = sum(r.unparseable_responses for r in results)
        infra = sum(r.infrastructure_failures for r in results)

        # Aggregate the abstention outcome ACROSS seeds. Taking the first
        # seed's stats would misreport the rate whenever any seed differs.
        abstention_correct = 0
        abstention_total = 0
        for r in results:
            stats = r.by_task_type.get("unanswerable")
            if not stats:
                continue
            abstention_total += int(stats.get("n_tasks", 0))
            abstention_correct += int(stats.get("total_correct", 0))
        abstention_accuracy = (
            abstention_correct / abstention_total if abstention_total else None
        )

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
            "unanswerable_task_accuracy": abstention_accuracy,
            "unanswerable_task_correct": abstention_correct,
            "unanswerable_task_total": abstention_total,
        }
    return out


def compute_robustness(
    by_seed: Dict[int, Dict[str, SeedArmResult]],
    arms_present: Sequence[str],
) -> Dict[str, Any]:
    out: Dict[str, Any] = {}

    wins = {arm: 0 for arm in arms_present}
    ties = 0
    answerable_by_arm = {
        arm: {r.seed: r.exact_match_accuracy
              for r in _answerable_means(by_seed, arm)}
        for arm in arms_present
    }
    for seed in sorted(by_seed):
        accuracies = {
            arm: answerable_by_arm[arm][seed]
            for arm in arms_present
            if seed in answerable_by_arm.get(arm, {})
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

    out["infrastructure_failures_by_arm"] = {
        arm: sum(
            r.infrastructure_failures
            for s in sorted(by_seed)
            for r in [by_seed[s][arm]] if arm in by_seed[s]
        )
        for arm in arms_present
    }

    def pair_diff(arm_x, arm_y):
        xs = {r.seed: r.exact_match_accuracy
              for r in _answerable_means(by_seed, arm_x)}
        ys = {r.seed: r.exact_match_accuracy
              for r in _answerable_means(by_seed, arm_y)}
        return {
            str(seed): round(xs[seed] - ys[seed], 4)
            for seed in sorted(set(xs) & set(ys))
        }

    out["per_seed_E_minus_D"] = pair_diff(ARM_E, ARM_D)
    out["per_seed_E_minus_B"] = pair_diff(ARM_E, ARM_B)
    out["per_seed_E_minus_Dplus"] = pair_diff(ARM_E, ARM_DPLUS)
    out["per_seed_Dplus_minus_D"] = pair_diff(ARM_DPLUS, ARM_D)
    out["per_seed_D_minus_C"] = pair_diff(ARM_D, ARM_C)
    out["per_seed_B_minus_D"] = pair_diff(ARM_B, ARM_D)
    return out


def main() -> int:
    confirmatory = load_confirmatory_results()
    pilot = load_pilot_results()

    if not confirmatory:
        raise SystemExit(
            "no confirmatory result files found — run the confirmatory "
            "extension before analysing it"
        )

    pooled = dict(pilot)
    pooled.update(confirmatory)

    confirmatory_analysis = analyse(confirmatory, "confirmatory-only")
    pooled_analysis = analyse(pooled, "pooled sensitivity")

    payload = {
        "analysis_version": ANALYSIS_VERSION,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "primary": confirmatory_analysis,
        "pooled": pooled_analysis,
        "amendment": {
            "id": "A1-wdr-abstention-protocol-v1",
            "note": (
                "The primary outcome excludes the unanswerable task, so it "
                "is invariant to the amendment. The pooled analysis is "
                "therefore valid for all arms; the amendment affects only "
                "the secondary abstention outcome for E and D+."
            ),
        },
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    json_path = REPORTS_DIR / "confirmatory_30_seed_aggregate.json"
    with json_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")

    from gal_qwen.experiments.v4_corrected.report_writer_confirmatory import (
        render_confirmatory_report,
    )

    md_path = REPORTS_DIR / "CONFIRMATORY_30_SEED_REPORT.md"
    md_path.write_text(
        render_confirmatory_report(payload), encoding="utf-8"
    )

    print(f"aggregate: {json_path}")
    print(f"report:    {md_path}")
    for name, analysis in (
        ("confirmatory", confirmatory_analysis),
        ("pooled", pooled_analysis),
    ):
        print(f"\n{name} (n={analysis['n_seeds']}):")
        for arm, stats in sorted(
            analysis["descriptives"].items(),
            key=lambda kv: -kv[1]["answerable_only"]["mean_exact_match_accuracy"],
        ):
            s = stats["answerable_only"]
            print(
                f"  {arm:<34} mean={s['mean_exact_match_accuracy']:.3f} "
                f"sd={s['sd_exact_match_accuracy']:.3f}"
            )
        for h in analysis["primary_hypotheses"]:
            print(
                f"  {h['key']}: {h['verdict']} "
                f"(raw p={h['raw_p_value']:.4f}, "
                f"adj p={h['adjusted_p_value']:.4f}, "
                f"{h['permutation_method']})"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
