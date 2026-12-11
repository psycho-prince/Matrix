"""GAL Protocol 2.2 corrected — preregistered statistical analysis.

This module is written and frozen **before** the pilot data is collected.
It contains no knowledge of pilot outcomes.

## Why these methods

The pilot has 10 seeds. Within each seed, all arms face the *same* task
set generated from the *same* world. The observations are therefore
**paired within seed** and **clustered by seed**. Two consequences:

1. An independent-samples t-test across all 250 responses would treat
   responses from the same seed as independent and would badly understate
   the variance. The design effect from shared task generation is real.
2. With 10 seeds, a parametric normal approximation is fragile. A
   **paired permutation test** on the seed-level differences makes no
   distributional assumption and is exact under the randomisation
   assumption of exchangeability of arm labels within a seed.

Accordingly:

* The **experimental unit is the seed** (n = 10), not the task (n = 50).
* Primary tests use a **paired permutation test** on per-seed accuracy
  differences, with **all 2^10 = 1024 sign-flip permutations enumerated**
  exactly (no sampling).
* Effect size is the **paired mean difference** with a **bootstrap 95% CI**
  (BCa is not used because n = 10 is too small for its bias correction to
  behave; the percentile bootstrap is reported and its limitation is
  stated).
* Secondary per-task-type analyses use the same machinery on the subset of
  tasks of that type, and are labelled **exploratory**.
* Multiplicity across the four primary hypotheses is controlled with the
  **Holm–Bonferroni** procedure, which is uniformly more powerful than
  Bonferroni while controlling the family-wise error rate.

Missing data and infrastructure failures are handled by the *intention to
evaluate* principle: every intended task stays in the denominator, and
failures are reported in their own category. They are never silently
dropped.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import math
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

ANALYSIS_VERSION = "2.2-prereg-paired-permutation-v1"

# Fixed seed for the bootstrap. Chosen in advance; the bootstrap is
# deterministic given this value.
BOOTSTRAP_SEED = 20261118
BOOTSTRAP_RESAMPLES = 10000


# ---------------------------------------------------------------------------
# result loading
# ---------------------------------------------------------------------------

@dataclass
class SeedArmResult:
    """Per-seed, per-arm aggregate extracted from an immutable result file."""

    seed: int
    arm: str
    exact_match_accuracy: float
    semantic_containment_accuracy: float
    valid_responses: int
    correct_responses: int
    empty_responses: int
    unparseable_responses: int
    infrastructure_failures: int
    intended_tasks: int
    by_task_type: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    @property
    def intention_to_evaluate_accuracy(self) -> float:
        """Correct responses over *intended* tasks.

        Failures remain in the denominator. They are never removed from
        every metric; this view is reported alongside the valid-response
        accuracy so a system cannot hide behind exclusions.
        """
        return (
            self.correct_responses / self.intended_tasks
            if self.intended_tasks
            else 0.0
        )


def load_seed_results(path: str) -> Dict[str, SeedArmResult]:
    """Extract per-arm aggregates from one immutable pilot result file."""
    with open(path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)

    seed = payload["seed"]
    out: Dict[str, SeedArmResult] = {}
    for arm in payload.get("arm_results", []):
        out[arm["arm"]] = SeedArmResult(
            seed=seed,
            arm=arm["arm"],
            exact_match_accuracy=float(arm["exact_match_accuracy"]),
            semantic_containment_accuracy=float(
                arm.get("semantic_containment_accuracy", 0.0)
            ),
            valid_responses=int(arm["valid_responses"]),
            correct_responses=int(arm["total_correct"]),
            empty_responses=int(arm.get("empty_responses", 0)),
            unparseable_responses=int(arm.get("unparseable_responses", 0)),
            infrastructure_failures=int(arm["infrastructure_failures"]),
            intended_tasks=int(arm["intended_tasks"]),
            by_task_type=arm.get("by_task_type", {}),
        )
    return out


# ---------------------------------------------------------------------------
# core statistics
# ---------------------------------------------------------------------------

def paired_differences(
    arm_x: Sequence[SeedArmResult],
    arm_y: Sequence[SeedArmResult],
) -> List[float]:
    """Per-seed differences ``accuracy(x) - accuracy(y)``, seed-aligned."""
    by_seed_y = {r.seed: r for r in arm_y}
    diffs = []
    for x in arm_x:
        y = by_seed_y.get(x.seed)
        if y is None:
            raise KeyError(f"seed {x.seed} missing from the comparison arm")
        diffs.append(x.exact_match_accuracy - y.exact_match_accuracy)
    return diffs


def exact_paired_permutation_p(
    differences: Sequence[float],
) -> Tuple[float, int, int]:
    """Two-sided exact paired permutation (sign-flip) test.

    Enumerates all ``2^n`` sign assignments. ``n`` is the number of seeds
    (10), so this is 1024 assignments — exact, not sampled.

    Returns ``(p_value, n_permutations, n_extreme)``.

    The p-value uses the ``(b + 1) / (m + 1)`` convention so it is never
    zero.
    """
    diffs = [float(d) for d in differences]
    n = len(diffs)
    if n == 0:
        return 1.0, 0, 0

    observed = abs(sum(diffs) / n)

    extreme = 0
    total = 0
    for signs in itertools.product((1, -1), repeat=n):
        total += 1
        permuted = abs(sum(s * d for s, d in zip(signs, diffs)) / n)
        if permuted >= observed - 1e-12:
            extreme += 1

    p_value = (extreme + 1) / (total + 1)
    return p_value, total, extreme


def monte_carlo_paired_permutation_p(
    differences: Sequence[float],
    n_permutations: int = 100000,
    seed: int = BOOTSTRAP_SEED,
) -> Tuple[float, int, int]:
    """Two-sided paired permutation (sign-flip) test by Monte Carlo.

    Required when ``n`` is too large for exact enumeration: the confirmatory
    extension has 30 seeds, so ``2^30`` sign assignments cannot be
    enumerated. This samples sign assignments with a fixed, preregistered
    RNG seed, making the test reproducible.

    The p-value uses the ``(b + 1) / (m + 1)`` convention, so it is never
    zero and is conservative for the number of sampled permutations.

    Returns ``(p_value, n_permutations, n_extreme)``.
    """
    import random

    diffs = [float(d) for d in differences]
    n = len(diffs)
    if n == 0:
        return 1.0, 0, 0

    observed = abs(sum(diffs) / n)

    rng = random.Random(seed)
    extreme = 0
    total = 0
    for _ in range(n_permutations):
        total += 1
        permuted = abs(sum(
            d if rng.random() < 0.5 else -d for d in diffs
        ) / n)
        if permuted >= observed - 1e-12:
            extreme += 1

    p_value = (extreme + 1) / (total + 1)
    return p_value, total, extreme


def paired_permutation_p(
    differences: Sequence[float],
    n_permutations: int = 100000,
    seed: int = BOOTSTRAP_SEED,
    exact_max_n: int = 12,
) -> Tuple[float, int, int, str]:
    """Dispatch to the exact or Monte Carlo permutation test.

    Exact enumeration is used when ``2^n`` is small enough to enumerate
    (``n <= exact_max_n``, i.e. up to 4096 assignments). Beyond that the
    Monte Carlo variant is used.

    Returns ``(p_value, n_permutations, n_extreme, method)`` where method
    is ``"exact"`` or ``"monte_carlo"``. The method is recorded in every
    result so a reader can see which was used.
    """
    n = len(differences)
    if n == 0:
        return 1.0, 0, 0, "none"
    if n <= exact_max_n:
        p, total, extreme = exact_paired_permutation_p(differences)
        return p, total, extreme, "exact"
    p, total, extreme = monte_carlo_paired_permutation_p(
        differences, n_permutations=n_permutations, seed=seed
    )
    return p, total, extreme, "monte_carlo"


def paired_mean_difference(differences: Sequence[float]) -> float:
    diffs = [float(d) for d in differences]
    return sum(diffs) / len(diffs) if diffs else 0.0


def bootstrap_paired_ci(
    differences: Sequence[float],
    resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
    alpha: float = 0.05,
) -> Tuple[float, float]:
    """Percentile bootstrap CI for the paired mean difference.

    Deterministic: the RNG is seeded with a fixed value chosen in advance.
    """
    import random

    diffs = [float(d) for d in differences]
    if not diffs:
        return 0.0, 0.0

    rng = random.Random(seed)
    n = len(diffs)
    means = []
    for _ in range(resamples):
        sample = [diffs[rng.randrange(n)] for _ in range(n)]
        means.append(sum(sample) / n)
    means.sort()

    lower_index = max(0, int(math.floor((alpha / 2) * resamples)) - 1)
    upper_index = min(resamples - 1, int(math.ceil((1 - alpha / 2) * resamples)) - 1)
    return means[lower_index], means[upper_index]


def cliffs_delta(differences: Sequence[float]) -> float:
    """Paired effect size: proportion of seeds favouring arm X, minus the
    proportion favouring arm Y.

    Range −1..+1. Non-parametric, robust at n = 10, and directly
    interpretable as "how consistently did X win".
    """
    diffs = [float(d) for d in differences]
    if not diffs:
        return 0.0
    positive = sum(1 for d in diffs if d > 0)
    negative = sum(1 for d in diffs if d < 0)
    return (positive - negative) / len(diffs)


def cohens_dz(differences: Sequence[float]) -> float:
    """Standardised paired mean difference (Cohen's d_z).

    Undefined when the standard deviation is zero; returns 0.0 in that
    case and the caller must report it as such.
    """
    diffs = [float(d) for d in differences]
    n = len(diffs)
    if n < 2:
        return 0.0
    mean = sum(diffs) / n
    variance = sum((d - mean) ** 2 for d in diffs) / (n - 1)
    sd = math.sqrt(variance)
    if sd == 0:
        return 0.0
    return mean / sd


# ---------------------------------------------------------------------------
# multiplicity
# ---------------------------------------------------------------------------

def holm_bonferroni(p_values: Dict[str, float]) -> Dict[str, Dict[str, Any]]:
    """Holm–Bonferroni step-down adjustment.

    Returns, per hypothesis, the raw p-value, the adjusted p-value, the
    Holm rank and whether the hypothesis survives at alpha = 0.05.
    """
    alpha = 0.05
    ordered = sorted(p_values.items(), key=lambda kv: kv[1])
    m = len(ordered)
    adjusted: Dict[str, Dict[str, Any]] = {}
    running_max = 0.0

    for rank, (key, p) in enumerate(ordered, start=1):
        candidate = (m - rank + 1) * p
        running_max = max(running_max, candidate)
        adj = min(1.0, running_max)
        adjusted[key] = {
            "raw_p": p,
            "adjusted_p": adj,
            "holm_rank": rank,
            "family_size": m,
            "significant_at_0.05": adj <= alpha,
        }
    return adjusted


# ---------------------------------------------------------------------------
# hypothesis testing
# ---------------------------------------------------------------------------

@dataclass
class HypothesisResult:
    key: str
    label: str
    arm_x: str
    arm_y: str
    outcome: str
    n_seeds: int
    mean_difference: float
    ci_low: float
    ci_high: float
    p_value: float
    cliffs_delta: float
    cohens_dz: float
    raw_p_value: float
    adjusted_p_value: float
    holm_rank: int
    significant_after_holm: bool
    verdict: str
    exploratory: bool = False
    notes: str = ""

    def as_dict(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "arm_x": self.arm_x,
            "arm_y": self.arm_y,
            "outcome": self.outcome,
            "n_seeds": self.n_seeds,
            "mean_difference": self.mean_difference,
            "ci_95_low": self.ci_low,
            "ci_95_high": self.ci_high,
            "p_value": self.p_value,
            "cliffs_delta": self.cliffs_delta,
            "cohens_dz": self.cohens_dz,
            "raw_p_value": self.raw_p_value,
            "adjusted_p_value": self.adjusted_p_value,
            "holm_rank": self.holm_rank,
            "significant_after_holm": self.significant_after_holm,
            "verdict": self.verdict,
            "exploratory": self.exploratory,
            "notes": self.notes,
        }


def run_hypothesis(
    key: str,
    label: str,
    arm_x: str,
    arm_y: str,
    arm_x_results: Sequence[SeedArmResult],
    arm_y_results: Sequence[SeedArmResult],
    outcome: str = "exact_match_accuracy",
) -> Tuple[HypothesisResult, float]:
    """Run the preregistered test for one hypothesis.

    Returns the result and its raw p-value (for later Holm adjustment).
    """
    if outcome != "exact_match_accuracy":
        raise ValueError(f"unsupported primary outcome {outcome!r}")

    diffs = paired_differences(arm_x_results, arm_y_results)
    p_value, n_perm, n_extreme = exact_paired_permutation_p(diffs)
    mean_diff = paired_mean_difference(diffs)
    ci_low, ci_high = bootstrap_paired_ci(diffs)
    cliffs = cliffs_delta(diffs)
    dz = cohens_dz(diffs)

    result = HypothesisResult(
        key=key,
        label=label,
        arm_x=arm_x,
        arm_y=arm_y,
        outcome=outcome,
        n_seeds=len(diffs),
        mean_difference=mean_diff,
        ci_low=ci_low,
        ci_high=ci_high,
        p_value=p_value,
        cliffs_delta=cliffs,
        cohens_dz=dz,
        raw_p_value=p_value,
        adjusted_p_value=p_value,
        holm_rank=0,
        significant_after_holm=False,
        verdict="pending",
    )
    result.notes = (
        f"exact sign-flip permutation over {n_perm} assignments "
        f"({n_extreme} at least as extreme); "
        f"percentile bootstrap CI ({BOOTSTRAP_RESAMPLES} resamples, "
        f"seed {BOOTSTRAP_SEED})"
    )
    return result, p_value


def apply_holm(results: List[HypothesisResult]) -> List[HypothesisResult]:
    """Apply the preregistered Holm–Bonferroni correction and assign
    verdicts."""
    p_values = {r.key: r.raw_p_value for r in results}
    adjusted = holm_bonferroni(p_values)

    for result in results:
        info = adjusted[result.key]
        result.adjusted_p_value = info["adjusted_p"]
        result.holm_rank = info["holm_rank"]
        result.significant_after_holm = info["significant_at_0.05"]

        if result.significant_after_holm and result.mean_difference > 0:
            result.verdict = "Supported"
        elif result.significant_after_holm and result.mean_difference < 0:
            result.verdict = "Not supported (opposite direction)"
        else:
            result.verdict = "Inconclusive"

    return results


# ---------------------------------------------------------------------------
# descriptives
# ---------------------------------------------------------------------------

def descriptive_summary(
    arm_results: Sequence[SeedArmResult],
) -> Dict[str, Any]:
    """Pooled and per-seed descriptives for one arm."""
    accuracies = [r.exact_match_accuracy for r in arm_results]
    n = len(accuracies)
    mean = sum(accuracies) / n if n else 0.0
    if n > 1:
        variance = sum((a - mean) ** 2 for a in accuracies) / (n - 1)
        sd = math.sqrt(variance)
        sem = sd / math.sqrt(n)
    else:
        sd = 0.0
        sem = 0.0

    return {
        "arm": arm_results[0].arm if arm_results else None,
        "n_seeds": n,
        "mean_exact_match_accuracy": mean,
        "sd_exact_match_accuracy": sd,
        "sem_exact_match_accuracy": sem,
        "median_exact_match_accuracy": (
            sorted(accuracies)[n // 2] if n else 0.0
        ),
        "min_exact_match_accuracy": min(accuracies) if accuracies else 0.0,
        "max_exact_match_accuracy": max(accuracies) if accuracies else 0.0,
        "per_seed_accuracy": {
            str(r.seed): r.exact_match_accuracy for r in arm_results
        },
        "total_intended_tasks": sum(r.intended_tasks for r in arm_results),
        "total_valid_responses": sum(r.valid_responses for r in arm_results),
        "total_correct_responses": sum(r.correct_responses for r in arm_results),
        "total_empty_responses": sum(r.empty_responses for r in arm_results),
        "total_unparseable_responses": sum(
            r.unparseable_responses for r in arm_results
        ),
        "total_infrastructure_failures": sum(
            r.infrastructure_failures for r in arm_results
        ),
        "pooled_response_completion_rate": (
            sum(r.valid_responses for r in arm_results)
            / sum(r.intended_tasks for r in arm_results)
            if sum(r.intended_tasks for r in arm_results)
            else 0.0
        ),
        "pooled_intention_to_evaluate_accuracy": (
            sum(r.correct_responses for r in arm_results)
            / sum(r.intended_tasks for r in arm_results)
            if sum(r.intended_tasks for r in arm_results)
            else 0.0
        ),
    }


def analysis_fingerprint() -> str:
    """SHA-256 of this analysis module — recorded in the lock file."""
    import pathlib

    source = pathlib.Path(__file__).read_text(encoding="utf-8")
    return hashlib.sha256(source.encode("utf-8")).hexdigest()
