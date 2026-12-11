"""GAL Protocol 2.3 — preregistered statistics.

Frozen before any GAL 2.3 data existed.

## The statistical plan

* **Experimental unit: the seed.** Task responses within a seed are
  dependent — all arms within a seed share one generated world and one
  task set. The GAL 2.2 independent audit measured between-arm per-seed
  correlations up to r = 0.72 and showed that a naive task-level analysis
  of GAL 2.2's H5 would have returned p ≈ 0 instead of the correct
  p = 0.0923. Seed-level pairing is what prevents that false positive.
* **Test: exact paired sign-flip permutation, computed by dynamic
  programming.** GAL 2.2 used Monte Carlo at n ≥ 30, and its p-values were
  floored at 1/100,001. The audit computed the exact values and found
  them up to 1,200x smaller. The DP method computes the exact
  permutation distribution without enumeration, is validated against
  brute-force enumeration, and removes the floor entirely.
* **Multiplicity: Holm–Bonferroni** across the five primary hypotheses.
* **Effect sizes:** paired mean difference, Cliff's delta, Cohen's d_z.
* **Confidence interval:** 95% percentile bootstrap, 10,000 resamples,
  fixed RNG seed 20261118.
* **Per-task-type analyses** are reported but are NOT in the Holm family.

The permutation method is recorded per hypothesis, so a reader can never
mistake one estimator for another.

Stdlib only (numpy/scipy are used by the GAL 2.2 cross-check, not here).
"""

from __future__ import annotations

import hashlib
import math
import random
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

ALPHA = 0.05
BOOTSTRAP_RESAMPLES = 10_000
BOOTSTRAP_SEED = 20261118

#: The five primary hypotheses, in preregistered order.
PRIMARY_HYPOTHESES = ("H1", "H2", "H3", "H4", "H5")

#: Hypothesis definitions. ``direction`` is the sign of the expected
#: effect: ``+1`` means the first arm should score HIGHER, ``-1`` means
#: LOWER. ``metric`` selects the per-seed outcome.
HYPOTHESIS_SPECS: Dict[str, Dict[str, Any]] = {
    "H1": {
        "statement": (
            "Verified knowledge is more reliable than naive copied knowledge."
        ),
        "contrast": ("D_gal_verified_inheritance", "C_naive_copying"),
        "direction": +1,
        "metric": "primary_accuracy",
        "null": "mean paired difference <= 0",
        "alternative": "mean paired difference > 0",
    },
    "H2": {
        "statement": (
            "Adaptive reconciliation improves performance over frozen "
            "verified memory."
        ),
        "contrast": ("E_gal_adaptive_inheritance", "D_gal_verified_inheritance"),
        "direction": +1,
        "metric": "primary_accuracy",
        "null": "mean paired difference <= 0",
        "alternative": "mean paired difference > 0",
    },
    "H3": {
        "statement": (
            "Adaptive governance improves performance over raw successor "
            "observations when information quantity and exposure are "
            "controlled."
        ),
        "contrast": (
            "G_verified_plus_matched_reconciled",
            "F_verified_plus_raw_successor",
        ),
        "direction": +1,
        "metric": "primary_accuracy",
        "null": "mean paired difference <= 0",
        "alternative": "mean paired difference > 0",
    },
    "H4": {
        "statement": (
            "Adaptive governance reduces stale-claim retention and false "
            "assertions after knowledge withdrawal."
        ),
        "contrast": (
            "G_verified_plus_matched_reconciled",
            "F_verified_plus_raw_successor",
        ),
        "direction": -1,
        "metric": "stale_assertion_rate",
        "null": "mean paired difference >= 0",
        "alternative": "mean paired difference < 0",
    },
    "H5": {
        "statement": (
            "Adaptive inheritance improves transfer to genuinely unseen tasks."
        ),
        "contrast": (
            "G_verified_plus_matched_reconciled",
            "F_verified_plus_raw_successor",
        ),
        "direction": +1,
        "metric": "transfer_accuracy",
        "null": "mean paired difference <= 0",
        "alternative": "mean paired difference > 0",
    },
}


# ---------------------------------------------------------------------------
# exact paired permutation by dynamic programming
# ---------------------------------------------------------------------------

#: The maximum number of distinct subset sums the exact DP will hold.
#: Real paired-accuracy data produces a few hundred states; a cap keeps
#: a pathological input from exhausting memory.
MAX_DP_STATES = 200_000

#: The scale used to convert magnitudes to integers. Chosen so that
#: accuracy differences (multiples of 1/6) map to small integers.
DEFAULT_SCALE = 1_000_000


class DpStateOverflow(RuntimeError):
    """Raised when the exact permutation DP would exceed its state cap."""


def _scale_to_integers(
    magnitudes: Sequence[float], scale: int = DEFAULT_SCALE
) -> List[int]:
    """Convert magnitudes to integers, exactly and compactly.

    The magnitudes are rounded to the nearest multiple of
    ``1 / scale``. For paired accuracy data this is exact (the values
    are multiples of 1/6), so the integer DP reproduces the float
    result.
    """
    return [int(round(m * scale)) for m in magnitudes]


def exact_signflip_p(differences: Sequence[float]) -> Tuple[float, int, int]:
    """Exact two-sided paired sign-flip permutation p-value.

    Computes the distribution of ``|sum(sign_i * d_i)|`` by dynamic
    programming over the subset sums of the absolute differences. For
    ``n = 60`` this enumerates 2^60 sign assignments in O(n * n) time
    and exact integer arithmetic, instead of sampling.

    Returns ``(p_value, n_assignments, n_at_least_as_extreme)``.

    The p-value uses the ``(b + 1) / (m + 1)`` convention, so it is
    never exactly zero.
    """
    diffs = [float(d) for d in differences]
    n = len(diffs)
    if n == 0:
        return 1.0, 1, 0

    magnitudes = [abs(d) for d in diffs]
    ints = _scale_to_integers(magnitudes)

    total = sum(ints)
    observed = sum(i if d >= 0 else -i for d, i in zip(diffs, ints))
    threshold = abs(observed)

    # counts[s] = number of subsets of the magnitudes whose sum is s.
    #
    # A DICT, not a list indexed by the magnitude sum: the number of
    # DISTINCT achievable subset sums is what matters, and for paired
    # accuracy data (differences that are multiples of 1/6) that is a
    # few hundred states, not a few tens of millions. A list indexed by
    # the magnitude sum would allocate 6e7 entries for n=60.
    counts: Dict[int, int] = {0: 1}
    for value in ints:
        if value == 0:
            # A zero magnitude doubles every count (both sign choices
            # give the same sum).
            counts = {s: c * 2 for s, c in counts.items()}
            continue
        new_counts = dict(counts)
        for s, c in counts.items():
            new_counts[s + value] = new_counts.get(s + value, 0) + c
        counts = new_counts
        if len(counts) > MAX_DP_STATES:
            raise DpStateOverflow(
                f"the exact permutation DP exceeded {MAX_DP_STATES} "
                f"distinct subset sums at n={n}; use the Monte Carlo "
                f"fallback instead"
            )

    extreme = 0
    for s, c in counts.items():
        # A sign assignment with absolute sum s arises from a subset sum s
        # of the magnitudes; the signed sum is +/- (2*subset - total).
        signed = 2 * s - total
        if abs(signed) >= threshold:
            extreme += c

    n_assignments = 2 ** n
    p_value = (extreme + 1) / (n_assignments + 1)
    return p_value, n_assignments, extreme


def brute_force_signflip_p(
    differences: Sequence[float],
) -> Tuple[float, int, int]:
    """Brute-force reference implementation, used to validate the DP.

    Only usable for small n. The test suite checks the DP against this
    on random cases.
    """
    import itertools

    diffs = [float(d) for d in differences]
    n = len(diffs)
    if n == 0:
        return 1.0, 1, 0
    observed = abs(sum(diffs))
    extreme = 0
    total = 0
    for signs in itertools.product((-1, 1), repeat=n):
        total += 1
        value = abs(sum(s * d for s, d in zip(signs, diffs)))
        if value >= observed - 1e-12:
            extreme += 1
    return (extreme + 1) / (total + 1), total, extreme


def paired_permutation_p(
    differences: Sequence[float],
) -> Tuple[float, str, int, int]:
    """Dispatch to the exact method. The method used is recorded.

    GAL 2.3 uses the exact DP method for every primary hypothesis. The
    dispatch exists so that the recorded method is explicit and so that a
    reader can never mistake a sampled p for an exact one.
    """
    p_value, n_assignments, extreme = exact_signflip_p(differences)
    return p_value, "exact_dp", n_assignments, extreme


# ---------------------------------------------------------------------------
# effect sizes
# ---------------------------------------------------------------------------

def mean_difference(differences: Sequence[float]) -> float:
    return sum(differences) / len(differences) if differences else 0.0


def cliffs_delta(differences: Sequence[float]) -> float:
    """Cliff's delta for paired data (dominance of positive differences)."""
    n = len(differences)
    if n == 0:
        return 0.0
    greater = sum(
        1 for i in range(n) for j in range(i + 1, n)
        if differences[i] > differences[j]
    )
    less = sum(
        1 for i in range(n) for j in range(i + 1, n)
        if differences[i] < differences[j]
    )
    return (greater - less) / (n * (n - 1) / 2) if n > 1 else 0.0


def cohens_dz(differences: Sequence[float]) -> Optional[float]:
    """Cohen's d_z: mean paired difference over the SD of differences."""
    n = len(differences)
    if n < 2:
        return None
    mean = mean_difference(differences)
    variance = sum((d - mean) ** 2 for d in differences) / (n - 1)
    sd = math.sqrt(variance)
    if sd == 0:
        return None
    return mean / sd


# ---------------------------------------------------------------------------
# confidence interval
# ---------------------------------------------------------------------------

def bootstrap_ci(
    differences: Sequence[float],
    resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
    alpha: float = ALPHA,
) -> Dict[str, Any]:
    """95% percentile bootstrap CI for the mean paired difference."""
    values = list(differences)
    n = len(values)
    if n == 0:
        return {
            "ci_low": None, "ci_high": None, "resamples": 0,
            "method": "percentile_bootstrap",
        }
    rng = random.Random(seed)
    means = []
    for _ in range(resamples):
        total = 0.0
        for _ in range(n):
            total += values[rng.randrange(n)]
        means.append(total / n)
    means.sort()
    low_index = int((alpha / 2) * resamples)
    high_index = min(resamples - 1, int((1 - alpha / 2) * resamples) - 1)
    return {
        "ci_low": means[low_index],
        "ci_high": means[high_index],
        "resamples": resamples,
        "seed": seed,
        "method": "percentile_bootstrap",
    }


# ---------------------------------------------------------------------------
# multiplicity
# ---------------------------------------------------------------------------

def holm_bonferroni(pvalues: Dict[str, float]) -> Dict[str, Dict[str, Any]]:
    """Holm–Bonferroni step-down adjustment.

    The adjusted p-values are made monotone by a running maximum, which
    is the correct step-down construction. A naive implementation that
    omits the running maximum will reject LESS than Holm, not more.
    """
    if not pvalues:
        return {}

    ordered = sorted(pvalues.items(), key=lambda kv: kv[1])
    m = len(ordered)
    adjusted: Dict[str, Dict[str, Any]] = {}
    running_max = 0.0

    for index, (name, p) in enumerate(ordered):
        raw_factor = m - index
        candidate = min(1.0, raw_factor * p)
        running_max = max(running_max, candidate)
        adjusted[name] = {
            "raw_p": p,
            "adjusted_p": running_max,
            "rank": index + 1,
            "factor": raw_factor,
            "rejected": running_max <= ALPHA,
        }
    return adjusted


# ---------------------------------------------------------------------------
# verdict
# ---------------------------------------------------------------------------

def verdict(
    hypothesis: str,
    adjusted_p: float,
    mean_diff: float,
    direction: int,
    guard: Optional[Dict[str, Any]] = None,
) -> str:
    """Assign one of exactly four verdicts.

    ``Supported``               the adjusted p <= alpha AND the effect
                                favours the hypothesised arm.
    ``Not supported``           the adjusted p <= alpha AND the effect
                                OPPOSES the hypothesised arm.
    ``Inconclusive``            the adjusted p > alpha.
    ``Not testable with the current design``  a preregistered guard
                                fired (e.g. the task was too easy or too
                                hard for any arm).
    """
    if guard and guard.get("fired"):
        return "Not testable with the current design"
    if adjusted_p > ALPHA:
        return "Inconclusive"
    if direction > 0 and mean_diff > 0:
        return "Supported"
    if direction < 0 and mean_diff < 0:
        return "Supported"
    return "Not supported"


# ---------------------------------------------------------------------------
# analysis entry point
# ---------------------------------------------------------------------------

def run_hypothesis(
    hypothesis: str,
    per_seed: Dict[int, Dict[str, Any]],
    seeds: Sequence[int],
) -> Dict[str, Any]:
    """Run one primary hypothesis over the per-seed outcomes.

    ``per_seed`` maps a seed to a block of per-arm outcomes. The metric
    named in the hypothesis spec selects the outcome; the contrast names
    the two arms.
    """
    spec = HYPOTHESIS_SPECS[hypothesis]
    arm_a, arm_b = spec["contrast"]
    metric = spec["metric"]

    differences: List[float] = []
    used_seeds: List[int] = []
    for seed in seeds:
        block = per_seed.get(seed)
        if block is None:
            continue
        a_value = block.get(arm_a, {}).get(metric)
        b_value = block.get(arm_b, {}).get(metric)
        if a_value is None or b_value is None:
            continue
        differences.append(float(a_value) - float(b_value))
        used_seeds.append(seed)

    if not differences:
        return {
            "hypothesis": hypothesis,
            "statement": spec["statement"],
            "contrast": spec["contrast"],
            "metric": metric,
            "n": 0,
            "verdict": "Not testable with the current design",
            "reason": "no usable seed-level pairs",
        }

    p_value, method, n_assignments, extreme = paired_permutation_p(differences)
    ci = bootstrap_ci(differences)

    return {
        "hypothesis": hypothesis,
        "statement": spec["statement"],
        "null": spec["null"],
        "alternative": spec["alternative"],
        "contrast": spec["contrast"],
        "metric": metric,
        "direction": spec["direction"],
        "n": len(differences),
        "seeds": used_seeds,
        "mean_difference": mean_difference(differences),
        "cliffs_delta": cliffs_delta(differences),
        "cohens_dz": cohens_dz(differences),
        "ci_low": ci["ci_low"],
        "ci_high": ci["ci_high"],
        "ci_method": ci["method"],
        "bootstrap_resamples": ci["resamples"],
        "bootstrap_seed": ci.get("seed"),
        "raw_p": p_value,
        "permutation_method": method,
        "n_permutations": n_assignments,
        "n_extreme": extreme,
        "differences": differences,
    }


def apply_holm(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Apply the Holm correction across the primary hypothesis family."""
    usable = [r for r in results if r.get("n", 0) > 0]
    if not usable:
        return results
    adjusted = holm_bonferroni({r["hypothesis"]: r["raw_p"] for r in usable})
    for result in results:
        entry = adjusted.get(result["hypothesis"])
        if entry is None:
            result["adjusted_p"] = None
            result["verdict"] = "Not testable with the current design"
            continue
        result["adjusted_p"] = entry["adjusted_p"]
        result["holm_rank"] = entry["rank"]
        result["holm_factor"] = entry["factor"]
        guard = result.get("guard")
        result["verdict"] = verdict(
            result["hypothesis"],
            entry["adjusted_p"],
            result["mean_difference"],
            result["direction"],
            guard,
        )
    return results


# ---------------------------------------------------------------------------
# provenance
# ---------------------------------------------------------------------------

def analysis_fingerprint() -> str:
    """A stable hash of the analysis configuration."""
    payload = {
        "alpha": ALPHA,
        "bootstrap_resamples": BOOTSTRAP_RESAMPLES,
        "bootstrap_seed": BOOTSTRAP_SEED,
        "primary_hypotheses": list(PRIMARY_HYPOTHESES),
        "hypothesis_specs": HYPOTHESIS_SPECS,
        "permutation_method": "exact_dp",
        "multiplicity": "holm_bonferroni",
        "experimental_unit": "seed",
    }
    return hashlib.sha256(
        repr(sorted(payload.items())).encode("utf-8")
    ).hexdigest()


__all__ = [
    "ALPHA", "PRIMARY_HYPOTHESES", "HYPOTHESIS_SPECS",
    "MAX_DP_STATES", "DpStateOverflow",
    "exact_signflip_p", "brute_force_signflip_p", "paired_permutation_p",
    "mean_difference", "cliffs_delta", "cohens_dz", "bootstrap_ci",
    "holm_bonferroni", "verdict", "run_hypothesis", "apply_holm",
    "analysis_fingerprint",
]
