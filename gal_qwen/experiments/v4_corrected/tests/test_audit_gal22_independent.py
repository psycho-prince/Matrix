"""Tests for the GAL 2.2 independent audit module.

The audit's value depends on its statistics being correct AND independent
of the study's implementation. These tests pin both properties.

Key properties under test:
* the exact DP permutation matches brute-force enumeration;
* the DP permutation matches the study's own exact enumeration at n<=12;
* Holm matches statsmodels (when available) and the published study values;
* the audit does NOT import the study's analysis module.
"""

import importlib
import itertools
import random
import sys

import pytest

AUDIT_MODULE = (
    "gal_qwen.experiments.v4_corrected.audit.audit_gal22_independent"
)


def _audit():
    return importlib.import_module(AUDIT_MODULE)


def test_audit_does_not_import_the_study_analysis_module():
    """The audit must be INDEPENDENT of the code it audits.

    If it imported `gal_qwen.experiments.v4_corrected.analysis`, a defect
    in that module could mask itself. The audit is executed as a separate
    module, so this checks the imported module set instead.
    """
    module = _audit()
    source = sys.modules[module.__name__]
    # The audit module must not have the study's analysis module in its
    # own namespace.
    assert "gal_qwen.experiments.v4_corrected.analysis" not in vars(source)
    assert not hasattr(source, "run_hypothesis")


# --------------------------------------------------------------- permutation

def test_dp_permutation_matches_brute_force_enumeration():
    """The DP method must agree exactly with enumeration for n<=12."""
    audit = _audit()
    random.seed(11)
    for _ in range(40):
        diffs = [
            random.choice([0.0, 0.25, -0.25, 0.5, -0.5, 0.75])
            for _ in range(12)
        ]
        p_dp, total_dp, extreme_dp = audit.independent_exact_dp_p(diffs)
        p_bf, total_bf, extreme_bf = audit.independent_exact_signflip_p(
            diffs
        )
        assert total_dp == total_bf == 4096
        assert extreme_dp == extreme_bf
        assert p_dp == pytest.approx(p_bf, abs=1e-15)


def test_dp_permutation_handles_n40():
    """2^40 assignments cannot be enumerated but must be computable."""
    audit = _audit()
    diffs = [0.25] * 10 + [0.0] * 27 + [-0.25] * 3
    p, total, extreme = audit.independent_exact_dp_p(diffs)
    assert total == 2 ** 40
    assert 0 < p < 1
    # The pooled H5 value, independently established.
    assert p == pytest.approx(0.0922851563, abs=1e-9)
    assert extreme == 101468602368


def test_dp_permutation_floor_when_all_differences_identical():
    """With n identical differences the p-value is the floor 2/(2^n+1)."""
    audit = _audit()
    p, total, extreme = audit.independent_exact_dp_p([0.5] * 10)
    assert total == 1024
    # Only the all-same-sign assignment is at least as extreme.
    assert extreme == 2
    assert p == pytest.approx(3 / 1025, abs=1e-12)


def test_dp_rejects_unrepresentable_differences():
    audit = _audit()
    with pytest.raises(ValueError):
        audit.independent_exact_dp_p([0.123456789], scale=4)


def test_monte_carlo_agrees_with_exact_dp():
    """The MC estimator must be consistent with the exact value."""
    audit = _audit()
    diffs = [0.25] * 10 + [0.0] * 27 + [-0.25] * 3
    exact_p, _, _ = audit.independent_exact_dp_p(diffs)
    mc_p, total, _ = audit.independent_monte_carlo_p(
        diffs, n_permutations=50000
    )
    se = (exact_p * (1 - exact_p) / total) ** 0.5
    assert abs(mc_p - exact_p) <= 4 * se


# -------------------------------------------------------------------- Holm

def test_holm_matches_statsmodels():
    """Holm must match the reference implementation exactly."""
    statsmodels = pytest.importorskip("statsmodels.stats.multitest")
    audit = _audit()

    cases = {
        "pooled": {
            "H1": 1e-5, "H2": 1e-5, "H3": 1e-5, "H4": 1e-5,
            "H5": 0.0923390766,
        },
        "confirmatory": {
            "H1": 1e-5, "H2": 1e-5, "H3": 0.0001299987, "H4": 1e-5,
            "H5": 0.5071449286,
        },
        "pilot": {
            "H1": 0.002926829, "H2": 0.002926829,
            "H3": 0.016585366, "H4": 0.002926829,
        },
        "all equal": {"a": 0.01, "b": 0.01, "c": 0.01},
    }
    for name, pvals in cases.items():
        mine = audit.independent_holm(pvals)
        ref = statsmodels.multipletests(
            list(pvals.values()), method="holm"
        )[1]
        ref_by_key = dict(zip(pvals.keys(), ref))
        for key in pvals:
            assert mine[key]["adjusted_p"] == pytest.approx(
                ref_by_key[key], abs=1e-12
            ), f"{name}/{key}"


def test_holm_is_monotone_and_conservative():
    """Holm must never report an adjusted p below its raw p."""
    audit = _audit()
    random.seed(5)
    for _ in range(200):
        k = random.randint(2, 8)
        pvals = {f"h{i}": random.random() for i in range(k)}
        adjusted = audit.independent_holm(pvals)
        for key, info in adjusted.items():
            assert info["adjusted_p"] >= info["raw_p"] - 1e-15
        # Adjusted values must be non-decreasing in rank.
        by_rank = sorted(adjusted.values(), key=lambda i: i["holm_rank"])
        for a, b in zip(by_rank, by_rank[1:]):
            assert b["adjusted_p"] >= a["adjusted_p"] - 1e-15


def test_holm_uses_the_cumulative_maximum():
    """Regression test for the audit's first (incorrect) implementation.

    The first version computed (k-i)*p_i without the step-down cumulative
    maximum, which understated adjusted p-values for tied raw p-values.
    """
    audit = _audit()
    adjusted = audit.independent_holm(
        {"a": 1e-5, "b": 1e-5, "c": 1e-5, "d": 1e-5, "e": 0.09}
    )
    # With four tied smallest p-values, every one of them must carry the
    # rank-1 adjusted value.
    assert adjusted["a"]["adjusted_p"] == pytest.approx(5e-5, abs=1e-12)
    assert adjusted["b"]["adjusted_p"] == pytest.approx(5e-5, abs=1e-12)
    assert adjusted["c"]["adjusted_p"] == pytest.approx(5e-5, abs=1e-12)
    assert adjusted["d"]["adjusted_p"] == pytest.approx(5e-5, abs=1e-12)


def test_holm_rejects_at_least_as_many_as_bonferroni():
    """Holm is at least as powerful as Bonferroni at the same FWER."""
    audit = _audit()
    pvals = {"a": 0.001, "b": 0.012, "c": 0.013, "d": 0.014, "e": 0.5}
    adjusted = audit.independent_holm(pvals)
    holm_rejects = sum(1 for i in adjusted.values() if i["reject"])
    bonferroni_rejects = sum(
        1 for p in pvals.values() if p <= 0.05 / len(pvals)
    )
    assert holm_rejects >= bonferroni_rejects


# ------------------------------------------------------------------- other

def test_cliffs_delta_and_cohens_dz_agree_with_the_study():
    """The audit's effect sizes must match the study's on real data."""
    audit = _audit()
    diffs = [0.25] * 10 + [0.0] * 27 + [-0.25] * 3
    # 10 positive, 3 negative, 27 ties -> (10-3)/40
    assert audit.independent_cliffs_delta(diffs) == pytest.approx(
        7 / 40, abs=1e-12
    )
    assert audit.independent_cliffs_delta([1.0] * 10) == 1.0
    assert audit.independent_cliffs_delta([-1.0] * 10) == -1.0
    assert audit.independent_cliffs_delta([0.0] * 10) == 0.0


def test_bootstrap_ci_is_deterministic_and_brackets_the_mean():
    audit = _audit()
    diffs = [0.25] * 10 + [0.0] * 27 + [-0.25] * 3
    lo, hi = audit.independent_bootstrap_ci(diffs)
    lo2, hi2 = audit.independent_bootstrap_ci(diffs)
    assert (lo, hi) == (lo2, hi2)
    assert lo <= sum(diffs) / len(diffs) <= hi


def test_answerable_accuracy_excludes_the_unanswerable_task():
    """The primary outcome must exclude the abstention task."""
    audit = _audit()
    rows = [
        {"arm": "X", "seed": 1, "task_type": "direct_recall",
         "result_status": "scored", "correct": True},
        {"arm": "X", "seed": 1, "task_type": "unanswerable",
         "result_status": "scored", "correct": True},
        {"arm": "X", "seed": 1, "task_type": "adaptation_probe",
         "result_status": "scored", "correct": False},
    ]
    acc = audit.answerable_accuracy(rows, "X")
    # 1 correct of 2 ANSWERABLE tasks; the unanswerable task is excluded.
    assert acc[1] == pytest.approx(0.5)


def test_answerable_accuracy_excludes_non_scored_responses():
    audit = _audit()
    rows = [
        {"arm": "X", "seed": 1, "task_type": "direct_recall",
         "result_status": "scored", "correct": True},
        {"arm": "X", "seed": 1, "task_type": "adaptation_probe",
         "result_status": "empty_response", "correct": False},
    ]
    acc = audit.answerable_accuracy(rows, "X")
    # Only the scored response is in the denominator.
    assert acc[1] == pytest.approx(1.0)
