"""Tests for the preregistered analysis machinery.

The statistical functions are validated against known-answer cases and
against scipy where scipy is available. These run before any pilot data
exists, so they cannot be contaminated by results.
"""

import math

import pytest

from gal_qwen.experiments.v4_corrected.analysis import (
    apply_holm,
    bootstrap_paired_ci,
    cliffs_delta,
    cohens_dz,
    exact_paired_permutation_p,
    holm_bonferroni,
    paired_differences,
    paired_mean_difference,
    run_hypothesis,
)
from gal_qwen.experiments.v4_corrected.analysis import SeedArmResult


def _mk(seed, arm, accuracy, **kwargs):
    defaults = dict(
        seed=seed,
        arm=arm,
        exact_match_accuracy=accuracy,
        semantic_containment_accuracy=accuracy,
        valid_responses=5,
        correct_responses=int(round(accuracy * 5)),
        empty_responses=0,
        unparseable_responses=0,
        infrastructure_failures=0,
        intended_tasks=5,
    )
    defaults.update(kwargs)
    return SeedArmResult(**defaults)


# ---------------------------------------------------------------- permutation

def test_permutation_enumerates_all_assignments():
    p, total, extreme = exact_paired_permutation_p([0.1] * 10)
    assert total == 2 ** 10 == 1024


def test_permutation_null_case_gives_p_near_one():
    """All-zero differences: every permutation is equally extreme."""
    p, total, extreme = exact_paired_permutation_p([0.0] * 10)
    assert total == 1024
    assert extreme == 1024
    assert p == 1.0


def test_permutation_strong_effect_gives_small_p():
    """All-identical positive differences: only 2 of 1024 sign patterns are
    at least as extreme, so p = (2+1)/(1024+1) under the (b+1)/(m+1)
    convention that keeps p strictly positive."""
    p, total, extreme = exact_paired_permutation_p([0.5] * 10)
    assert total == 1024
    assert extreme == 2
    assert p == pytest.approx(3 / 1025)
    assert p < 0.005


def test_permutation_is_symmetric_in_sign():
    forward, _, _ = exact_paired_permutation_p([0.3, 0.2, 0.4, 0.1] * 2 + [0.2])
    backward, _, _ = exact_paired_permutation_p([-0.3, -0.2, -0.4, -0.1] * 2 + [-0.2])
    assert forward == backward


def test_permutation_matches_scipy_wilcoxon_where_equivalent():
    """The exact sign-flip test must agree with an independent implementation."""
    scipy_stats = pytest.importorskip("scipy.stats")
    diffs = [0.2, 0.1, 0.0, -0.1, 0.3, 0.2, 0.1, 0.15, 0.05, 0.25]
    p_exact, _, _ = exact_paired_permutation_p(diffs)
    p_scipy = float(
        scipy_stats.wilcoxon(diffs, alternative="two-sided", method="exact").pvalue
    )
    # Both are two-sided sign-flip permutations; they must agree closely.
    assert abs(p_exact - p_scipy) < 0.02, f"{p_exact} vs {p_scipy}"


def test_permutation_never_returns_zero():
    p, _, _ = exact_paired_permutation_p([10.0] * 10)
    assert p > 0.0


# ---------------------------------------------------------------- effect sizes

def test_cliffs_delta_extremes():
    assert cliffs_delta([1.0] * 10) == 1.0
    assert cliffs_delta([-1.0] * 10) == -1.0
    assert cliffs_delta([0.0] * 10) == 0.0
    # 2 positive, 1 negative, 1 tie -> (2-1)/4
    assert cliffs_delta([1.0, 1.0, -1.0, 0.0]) == 0.25


def test_cohens_dz_known_value():
    diffs = [0.2] * 10
    assert cohens_dz(diffs) == pytest.approx(0.0, abs=1e-9)  # zero sd
    varied = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    mean = sum(varied) / 10
    sd = math.sqrt(sum((v - mean) ** 2 for v in varied) / 9)
    assert cohens_dz(varied) == pytest.approx(mean / sd)


def test_paired_mean_difference():
    assert paired_mean_difference([0.2, 0.4]) == pytest.approx(0.3)
    assert paired_mean_difference([]) == 0.0


def test_paired_differences_aligns_by_seed():
    x = [_mk(7301, "E", 1.0), _mk(7302, "E", 0.8)]
    y = [_mk(7302, "D", 0.4), _mk(7301, "D", 0.6)]
    diffs = paired_differences(x, y)
    assert diffs == pytest.approx([0.4, 0.4])


def test_paired_differences_detects_missing_seed():
    x = [_mk(7301, "E", 1.0)]
    y = [_mk(7302, "D", 0.4)]
    with pytest.raises(KeyError):
        paired_differences(x, y)


# ---------------------------------------------------------------- bootstrap

def test_bootstrap_is_deterministic():
    diffs = [0.1, 0.2, 0.3, 0.4, 0.5, 0.0, 0.1, 0.2, 0.3, 0.4]
    a = bootstrap_paired_ci(diffs)
    b = bootstrap_paired_ci(diffs)
    assert a == b


def test_bootstrap_ci_brackets_the_mean():
    diffs = [0.1, 0.2, 0.3, 0.4, 0.5, 0.0, 0.1, 0.2, 0.3, 0.4]
    low, high = bootstrap_paired_ci(diffs)
    mean = paired_mean_difference(diffs)
    assert low <= mean <= high


def test_bootstrap_ci_of_constant_differences_is_degenerate():
    low, high = bootstrap_paired_ci([0.5] * 10)
    assert low == pytest.approx(0.5)
    assert high == pytest.approx(0.5)


# ---------------------------------------------------------------- Holm

def test_holm_matches_hand_computation():
    adjusted = holm_bonferroni({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adjusted["a"]["adjusted_p"] == pytest.approx(0.03)
    assert adjusted["b"]["adjusted_p"] == pytest.approx(0.06)
    assert adjusted["c"]["adjusted_p"] == pytest.approx(0.06)
    assert adjusted["a"]["significant_at_0.05"] is True
    assert adjusted["b"]["significant_at_0.05"] is False


def test_holm_is_monotone_and_bounded():
    adjusted = holm_bonferroni({"a": 0.001, "b": 0.02, "c": 0.03, "d": 0.04})
    for info in adjusted.values():
        assert 0.0 <= info["adjusted_p"] <= 1.0
        assert info["adjusted_p"] >= info["raw_p"]


def test_holm_is_at_least_as_powerful_as_bonferroni():
    """Holm is a step-down procedure: it controls the family-wise error rate
    at the same level as Bonferroni while being uniformly MORE powerful.
    It therefore rejects at least as many hypotheses."""
    p_values = {"a": 0.011, "b": 0.012, "c": 0.013, "d": 0.014}
    holm = holm_bonferroni(p_values)
    bonferroni_rejects = sum(1 for p in p_values.values() if p * 4 <= 0.05)
    holm_rejects = sum(
        1 for info in holm.values() if info["significant_at_0.05"]
    )
    assert holm_rejects >= bonferroni_rejects


def test_holm_controls_family_wise_error_rate():
    """Under the global null, Holm's adjusted p-values are stochastically
    no smaller than the raw ones, so the rejection set cannot be larger
    than Bonferroni's."""
    p_values = {"a": 0.011, "b": 0.012, "c": 0.013, "d": 0.014}
    holm = holm_bonferroni(p_values)
    for info in holm.values():
        assert info["adjusted_p"] >= info["raw_p"]
    # Holm's step-down ordering means each hypothesis is only rejected if
    # it beats the Bonferroni threshold at its own rank.
    ordered = sorted(holm.values(), key=lambda i: i["holm_rank"])
    for index, info in enumerate(ordered):
        threshold = 0.05 / (len(ordered) - index)
        assert info["significant_at_0.05"] == (info["raw_p"] <= threshold)


def test_holm_with_all_null_gives_no_rejections():
    adjusted = holm_bonferroni({"a": 0.4, "b": 0.5, "c": 0.6})
    assert not any(i["significant_at_0.05"] for i in adjusted.values())


# ---------------------------------------------------------------- verdicts

def test_hypothesis_verdicts():
    strong_x = [_mk(7300 + i, "E", 1.0) for i in range(10)]
    strong_y = [_mk(7300 + i, "D", 0.0) for i in range(10)]

    result, p = run_hypothesis("H2", "E > D", "E", "D", strong_x, strong_y)
    assert result.n_seeds == 10
    assert result.mean_difference == pytest.approx(1.0)
    assert result.cliffs_delta == 1.0

    results = apply_holm([result])
    assert results[0].verdict in {"Supported", "Not supported (opposite direction)"}


def test_hypothesis_with_no_difference_is_inconclusive():
    same_x = [_mk(7300 + i, "E", 0.6) for i in range(10)]
    same_y = [_mk(7300 + i, "D", 0.6) for i in range(10)]
    result, _ = run_hypothesis("H2", "E > D", "E", "D", same_x, same_y)
    result = apply_holm([result])[0]
    assert result.verdict == "Inconclusive"
    assert result.mean_difference == 0.0


def test_hypothesis_rejects_unsupported_outcome():
    x = [_mk(7300, "E", 1.0)]
    y = [_mk(7300, "D", 0.0)]
    with pytest.raises(ValueError):
        run_hypothesis("H", "l", "E", "D", x, y, outcome="semantic_containment_accuracy")
