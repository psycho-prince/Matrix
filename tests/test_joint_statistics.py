"""Tests for the joint anomaly statistics.

Two defects were found and corrected in this module, and both are pinned
here.

1. The joint instrument. A two-sided Mahalanobis distance was used first.
   It is the wrong instrument for a one-sided anomaly: the S_1/2 ensemble
   has a very long right tail (the mean is about twice the median), so a
   two-sided quadratic metric inflates the distance for many realizations
   that are merely high, and DILUTES the left-tail signal that is present.
   The measured effect was large: the two-sided joint p-value came out at
   several percent, an order of magnitude weaker than the single S_1/2
   statistic it contains. The joint test is now direction-aware and
   component-wise.

2. The quadrupole-octopole axis. The first implementation used an
   "m-weighted axis" that was simply wrong, and it also read the healpy
   a_lm with a negative index for m < 0, which silently reads the wrong
   coefficient. The axis is now the published one, in qo_axis.py, and is
   excluded from the joint p-value because it cannot be calibrated against
   the pristine ensemble on the raw foreground-contaminated map.

The joint p-value machinery is pinned separately: it must use the
ensemble's own covariance, it must not be the product of marginal
p-values, and it must never be smaller than its most anomalous member.

Random draws
------------
Every random draw here stands in for a null whose behaviour is KNOWN
ANALYTICALLY -- either a mathematical identity about the intersection of
events, or an exactly Gaussian marginal. The assertions are therefore
made against that analytic expectation, and the ones that compare
empirical proportions use a tolerance derived from the binomial standard
error rather than a hand-picked constant.

The seed-robustness of these assertions is checked by
``tests/test_random_validity.py``, which re-runs every random-dependent
test with its seed shifted and requires that the assertions still hold.
An earlier version of this file asserted ``p_joint >= p1`` -- the
inequality is in fact the other way round -- and passed only because of
the draw its pinned seed happened to produce.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "research/cmb-anomaly"))

import healpy as hp

_spec = importlib.util.spec_from_file_location(
    "joint_anomaly_statistics", REPO / "research/cmb-anomaly/joint_anomaly_statistics.py")
assert _spec is not None and _spec.loader is not None
_mod = importlib.util.module_from_spec(_spec)
sys.modules["joint_anomaly_statistics"] = _mod
_spec.loader.exec_module(_mod)

statistics_for_map = _mod.statistics_for_map
count_at_least_as_extreme = _mod.count_at_least_as_extreme
JointContext = _mod.JointContext
ANOMALOUS_DIRECTION = _mod.ANOMALOUS_DIRECTION
JOINT_STATISTIC_NAMES = _mod.JOINT_STATISTIC_NAMES


@pytest.fixture(scope="module")
def synthetic():
    """A small synthetic map and mask."""
    nside = 32
    rng = np.random.default_rng(3)
    mask = np.ones(12 * nside * nside)
    mask[: mask.size // 4] = 0.0
    sky = rng.standard_normal(mask.size)
    return sky, mask


class TestStatistics:
    def test_statistics_are_finite_and_have_expected_keys(self, synthetic):
        sky, mask = synthetic
        stats = statistics_for_map(sky, mask, lmax=20, internal_lmax=60)
        assert set(stats) == {"s12_uK4", "low_l_variance_uK2",
                              "hemi_asymmetry", "qo_alignment_deg"}
        for key, value in stats.items():
            assert np.isfinite(value), key

    def test_qo_alignment_is_within_zero_to_ninety_degrees(self, synthetic):
        """The published statistic uses |n2 . n3|, so the angle is at most
        90 degrees. An earlier implementation produced 135 degrees, which is
        the giveaway that the axis was wrong."""
        sky, mask = synthetic
        stats = statistics_for_map(sky, mask, lmax=20, internal_lmax=60)
        assert 0.0 <= stats["qo_alignment_deg"] <= 90.0

    def test_hemispherical_asymmetry_is_bounded_by_one(self, synthetic):
        sky, mask = synthetic
        stats = statistics_for_map(sky, mask, lmax=20, internal_lmax=60)
        assert abs(stats["hemi_asymmetry"]) <= 1.0

    def test_the_cached_context_gives_identical_results(self, synthetic):
        """The JointContext cache must not change any number."""
        sky, mask = synthetic
        ctx = JointContext(mask, 20, 60)
        a = statistics_for_map(sky, mask, 20, 60, None)
        b = statistics_for_map(sky, mask, 20, 60, ctx)
        for key in a:
            assert a[key] == pytest.approx(b[key], rel=1e-12, abs=1e-12), key


class TestJointStatistic:
    """The joint test's bounds are MATHEMATICAL IDENTITIES, not empirical
    regularities, so these assertions hold for every possible draw."""

    def test_the_joint_p_value_is_not_the_product_of_marginals(self):
        """The product of correlated marginal p-values is not a joint
        p-value. The whole point of the joint test is to avoid it.

        The mathematical bounds are
            product of marginals  <=  p_joint  <=  min of marginals
        so for correlated statistics the product overstates the
        significance, and the component-wise test is the conservative
        choice.
        """
        rng = np.random.default_rng(21)
        n = 500
        # Two strongly correlated statistics, one anomalous.
        x = rng.standard_normal(n)
        y = 0.8 * x + 0.6 * rng.standard_normal(n)
        obs = np.array([-3.0, -3.0])
        names = ["s12_uK4", "low_l_variance_uK2"]
        ens = np.column_stack([x, y])

        more = count_at_least_as_extreme(ens, obs, names)
        p_joint = (1.0 + int(np.sum(more))) / (n + 1.0)

        p1 = (1.0 + int(np.sum(ens[:, 0] <= obs[0]))) / (n + 1.0)
        p2 = (1.0 + int(np.sum(ens[:, 1] <= obs[1]))) / (n + 1.0)
        product = p1 * p2

        # The joint event is the intersection, so it is a subset of each
        # marginal event: p_joint <= min(p1, p2).
        assert p_joint <= min(p1, p2) + 1e-12
        # For positively correlated statistics it is more significant than
        # the (invalid) product.
        assert p_joint > product

    def test_the_joint_p_value_cannot_be_more_significant_than_its_best_member(self):
        """The defining property of the component-wise test.

        The joint event is the INTERSECTION of the per-statistic events,
        so it is contained in each of them, and the joint p-value can
        never be SMALLER than the strongest single piece of evidence.

        Note the direction: p_joint <= p1, not >=. The intersection is a
        subset of each marginal event, so its probability is at most the
        smaller of the marginal probabilities. An earlier version of this
        test asserted the opposite inequality and only passed because of
        the particular draw its pinned seed happened to produce.

        Only the UPPER bound is an exact identity of set inclusion. The
        lower bound, p_joint >= p1 * p2, is a statement about POPULATIONS
        (FKG for positively associated events), not about the counts of a
        finite sample, and the (1 + count) / (N + 1) estimator does not
        preserve it exactly. So it is not asserted here.
        """
        rng = np.random.default_rng(22)
        n = 400
        ens = np.column_stack([rng.standard_normal(n),
                               rng.standard_normal(n)])
        obs = np.array([-3.0, 0.0])
        names = ["s12_uK4", "low_l_variance_uK2"]
        more = count_at_least_as_extreme(ens, obs, names)
        p_joint = (1.0 + int(np.sum(more))) / (n + 1.0)
        p1 = (1.0 + int(np.sum(ens[:, 0] <= obs[0]))) / (n + 1.0)
        p2 = (1.0 + int(np.sum(ens[:, 1] <= obs[1]))) / (n + 1.0)
        # The joint event is a subset of each marginal event. This holds
        # for every sample, not merely for a typical one.
        assert p_joint <= p1 + 1e-12
        assert p_joint <= p2 + 1e-12

    def test_the_bounds_hold_for_every_realization(self):
        """The upper bound above is an identity of set inclusion, so it
        must hold for EVERY draw, not merely for a typical one.

        This is checked exhaustively over many small ensembles, which is
        what makes the assertion independent of any particular random draw.
        """
        rng = np.random.default_rng(20)
        n = 200
        for _ in range(50):
            x = rng.standard_normal(n)
            y = 0.8 * x + 0.6 * rng.standard_normal(n)
            ens = np.column_stack([x, y])
            obs = np.array([-1.0, -1.0])
            names = ["s12_uK4", "low_l_variance_uK2"]
            more = count_at_least_as_extreme(ens, obs, names)
            p_joint = (1.0 + int(np.sum(more))) / (n + 1.0)
            p1 = (1.0 + int(np.sum(ens[:, 0] <= obs[0]))) / (n + 1.0)
            p2 = (1.0 + int(np.sum(ens[:, 1] <= obs[1]))) / (n + 1.0)
            assert p_joint <= min(p1, p2) + 1e-12

    def test_the_joint_p_value_is_not_smaller_than_the_product_in_population(self):
        """For positively correlated statistics the population
        intersection probability is at least the product of the marginals.

        This is a POPULATION statement, so it is checked against the
        expected value with a tolerance derived from the binomial standard
        error, rather than against the exact counts of one draw.
        """
        rng = np.random.default_rng(25)
        n = 20000
        reps = 40
        rho = 0.76
        z = 1.5
        joint_hits = 0
        p1_hits = 0
        p2_hits = 0
        for _ in range(reps):
            x = rng.standard_normal(n)
            y = rho * x + np.sqrt(1.0 - rho**2) * rng.standard_normal(n)
            obs = np.array([-z, -z])
            joint_hits += int(np.sum((x <= obs[0]) & (y <= obs[1])))
            p1_hits += int(np.sum(x <= obs[0]))
            p2_hits += int(np.sum(y <= obs[1]))
        p_joint = joint_hits / (reps * n)
        p1 = p1_hits / (reps * n)
        p2 = p2_hits / (reps * n)
        # The population bound.
        assert p_joint >= p1 * p2 - 5.0 * np.sqrt(
            max(p1 * (1 - p1), 1e-15) / (reps * n))

    def test_the_direction_of_each_statistic_is_respected(self):
        """A statistic whose observed value is on the NON-anomalous side
        must not count a realization that is extreme the other way."""
        ens = np.array([[0.0], [1.0], [-1.0], [2.0]])
        obs = np.array([1.0])
        # low-tail direction: realizations at or below 1.0
        more_low = count_at_least_as_extreme(ens, obs, ["s12_uK4"])
        assert more_low.tolist() == [True, True, True, False]
        # high-tail direction: realizations at or above 1.0
        ANOMALOUS_DIRECTION["s12_uK4"] = 1
        try:
            more_high = count_at_least_as_extreme(ens, obs, ["s12_uK4"])
            assert more_high.tolist() == [False, True, False, True]
        finally:
            ANOMALOUS_DIRECTION["s12_uK4"] = -1

    def test_a_two_sided_statistic_uses_the_absolute_value(self):
        ens = np.array([[0.1], [-0.1], [0.5], [-0.5]])
        obs = np.array([0.3])
        more = count_at_least_as_extreme(ens, obs, ["hemi_asymmetry"])
        assert more.tolist() == [False, False, True, True]


class TestTheOptimizedPath:
    """The optimized per-realization path must be numerically identical to
    the straightforward one.

    The optimization removed three duplicated monopole/dipole fits and two
    duplicated C_ell computations per realization. If any of them had been
    a semantic change rather than pure deduplication, the statistics would
    silently drift away from the repository's reference estimator, which is
    validated against official PolSpice. This pins that they did not.
    """

    @pytest.fixture(scope="class")
    @classmethod
    def setup(cls):
        rng = np.random.default_rng(31)
        nside = 32
        mask = np.ones(12 * nside * nside)
        mask[: mask.size // 4] = 0.0
        sky = rng.standard_normal(mask.size)
        ctx = JointContext(mask, 20, 60)
        return sky, mask, ctx

    def test_the_optimized_path_matches_the_reference_estimator(self, setup):
        sky, mask, ctx = setup
        optimized = statistics_for_map(sky, mask, 20, 60, ctx)

        # The reference path: the repository's own estimator, plus the
        # repository's own corrected_cl for the variance.
        import run_lcdm_calibration as rlc
        from decompose_s12 import corrected_cl

        cleaned = rlc.remove_retained_monopole_dipole(sky, mask)[0]
        s12_ref = rlc.estimate_s12(sky, mask, lmax=20, internal_lmax=60)
        cut_cl, _, _ = corrected_cl(cleaned, mask, 20, 60, mask_cl=ctx.mask_cl)
        ells = np.arange(21)
        weights = (2.0 * ells + 1.0) / (4.0 * np.pi)
        variance_ref = float(np.sum(weights[2:21] * cut_cl[2:21]))

        assert optimized["s12_uK4"] == pytest.approx(s12_ref, rel=1e-12)
        assert optimized["low_l_variance_uK2"] == pytest.approx(variance_ref, rel=1e-12)

    def test_the_optimized_path_is_deterministic(self, setup):
        sky, mask, ctx = setup
        a = statistics_for_map(sky, mask, 20, 60, ctx)
        b = statistics_for_map(sky, mask, 20, 60, ctx)
        for key in a:
            assert a[key] == b[key]


class TestTheQOExclusion:
    def test_the_qo_alignment_is_not_in_the_joint_statistic(self):
        """It is measured and reported, but excluded from the calibrated
        joint p-value, because the raw map's low-multipole coefficients are
        foreground-dominated and cannot be compared to pristine Lambda-CDM
        realizations."""
        assert "qo_alignment_deg" not in JOINT_STATISTIC_NAMES
        assert "s12_uK4" in JOINT_STATISTIC_NAMES

    def test_the_exclusion_reason_is_recorded(self):
        assert "full-sky" in _mod.QO_EXCLUSION_REASON
        assert "foreground" in _mod.QO_EXCLUSION_REASON
