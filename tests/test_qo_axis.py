"""Tests for the published quadrupole-octopole axis.

This statistic is the easiest one in this repository to get wrong, and two
distinct mistakes were made here:

1. The axis construction. The published definition (de Oliveira-Costa,
   Tegmark, Zaldarriaga & Hamilton, arXiv:astro-ph/0307282) is the axis n
   that maximises sum_m m^2 |a_lm(n)|^2. An "m-weighted axis" and a
   "Land-Magueijo style axis" were both tried first and both are wrong.

2. The healpy alm indexing. ``Alm.getidx(lmax, l, m)`` returns a NEGATIVE
   index for m < 0, because the alm array stores only the m = 0, +1, +2, ...
   blocks. Reading ``alm[getidx(lmax, l, -m)]`` therefore silently reads a
   different coefficient through Python's negative indexing, or raises
   IndexError. The negative-m coefficients must come from the reality
   condition a_{l,-m} = (-1)^m conj(a_{lm}).

The tests below pin the definition against the paper's own published
numbers, the null distribution against the paper's analytic statement, and
the tensor construction against healpy's own rotate_alm.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "research/cmb-anomaly"))

import healpy as hp

import qo_axis as qa

# Table 3 of arXiv:astro-ph/0307282: the real-valued a_lm of the
# foreground-cleaned WMAP map, in Galactic coordinates and in the preferred
# frame. The paper's published axes are
#   n2 = (-0.1145, -0.5265, 0.8424)
#   n3 = (-0.2578, -0.4207, 0.8698)
# with "|n2 . n3| ~ 0.9838, corresponding to a separation of 10.3 degrees".
PAPER_REAL_A2_GAL = {-2: -21.43, -1: 6.03, 0: 10.73, 1: -8.30, 2: -19.39}
PAPER_REAL_A2_ROT = {-2: 13.32, -1: -0.40, 0: 6.72, 1: -0.40, 2: 28.86}
PAPER_REAL_A3_GAL = {-3: 40.71, -2: 2.45, -1: 0.96, 0: -6.52, 1: -12.84,
                     2: 30.50, 3: -19.29}
PAPER_REAL_A3_ROT = {-3: 50.58, -2: -1.67, -1: -0.50, 0: -13.60, 1: -0.27,
                     2: 0.71, 3: -20.68}
PAPER_N2 = np.array([-0.1145, -0.5265, 0.8424])
PAPER_N3 = np.array([-0.2578, -0.4207, 0.8698])


def _alm_from_real(table, l, lmax=3):
    """Build a complex alm from the paper's real-valued a_lm."""
    alm = np.zeros(hp.Alm.getsize(lmax), dtype=complex)
    for m in range(0, l + 1):
        re = table[m] / np.sqrt(2)
        im = table[-m] / np.sqrt(2)
        alm[hp.Alm.getidx(lmax, l, m)] = re + 1j * im
    return alm


class TestAlmIndexing:
    """The healpy negative-index trap must be pinned."""

    def test_getidx_is_negative_for_negative_m(self):
        """Document the trap itself, so the guard below is meaningful."""
        assert hp.Alm.getidx(383, 2, -1) < 0
        assert hp.Alm.getidx(383, 3, -3) < 0
        assert hp.Alm.getidx(383, 2, 1) > 0

    def test_alm_coefficients_use_the_reality_condition(self):
        np.random.seed(1)
        lmax = 5
        alm = hp.synalm(np.array([0.0, 0.0, 50.0, 30.0, 20.0, 15.0]),
                        lmax=lmax, new=False)
        for l in (2, 3):
            coeffs = qa.alm_coefficients(alm, lmax, l)
            for m in range(1, l + 1):
                # a_{l,-m} = (-1)^m conj(a_{l,m})
                assert np.isclose(coeffs[l - m],
                                  ((-1) ** m) * np.conj(coeffs[l + m]))

    def test_a_direct_negative_index_would_read_the_wrong_coefficient(self):
        """Guard against the specific failure that occurred."""
        np.random.seed(2)
        lmax = 5
        alm = hp.synalm(np.array([0.0, 0.0, 50.0, 30.0, 20.0, 15.0]),
                        lmax=lmax, new=False)
        wrong = alm[hp.Alm.getidx(lmax, 2, -1)]
        right = qa.alm_coefficients(alm, lmax, 2)[1]   # m = -1
        assert not np.isclose(wrong, right)


class TestAxisDefinition:
    def test_the_tensor_reproduces_healpys_own_rotation(self):
        """F(n) = n^T M n must equal the published statistic computed from
        healpy's rotated coefficients."""
        np.random.seed(3)
        lmax = 5
        alm = hp.synalm(np.array([0.0, 0.0, 50.0, 30.0, 20.0, 15.0]),
                        lmax=lmax, new=False)
        for l in (2, 3):
            M = qa.angular_momentum_tensor(alm, l)
            mvals = np.arange(-l, l + 1)
            for _ in range(8):
                n = np.random.randn(3)
                n /= np.linalg.norm(n)
                theta = np.arccos(np.clip(n[2], -1, 1))
                alpha = np.arctan2(n[1], n[0]) if (abs(n[0]) > 1e-14 or abs(n[1]) > 1e-14) else 0.0
                rot = np.array(alm, dtype=complex)
                hp.rotate_alm(rot, psi=alpha, theta=theta, phi=0.0, lmax=lmax)
                ar = qa.alm_coefficients(rot, lmax, l)
                f_direct = float(np.sum(mvals**2 * np.abs(ar)**2))
                f_tensor = float(n @ M @ n)
                assert f_direct == pytest.approx(f_tensor, rel=1e-10)

    def test_the_statistic_is_even_in_n(self):
        """The paper: the statistic 'does not distinguish between n and -n'."""
        np.random.seed(4)
        lmax = 5
        alm = hp.synalm(np.array([0.0, 0.0, 50.0, 30.0, 20.0, 15.0]),
                        lmax=lmax, new=False)
        for l in (2, 3):
            M = qa.angular_momentum_tensor(alm, l)
            n = np.array([0.3, -0.5, 0.81])
            n /= np.linalg.norm(n)
            assert float(n @ M @ n) == pytest.approx(float((-n) @ M @ (-n)), rel=1e-12)

    def test_the_preferred_axis_is_a_unit_vector(self):
        np.random.seed(5)
        lmax = 5
        alm = hp.synalm(np.array([0.0, 0.0, 50.0, 30.0, 20.0, 15.0]),
                        lmax=lmax, new=False)
        for l in (2, 3):
            axis = qa.preferred_axis(alm, l)
            assert np.linalg.norm(axis) == pytest.approx(1.0)


class TestAgainstThePublishedNumbers:
    def test_in_the_papers_preferred_frame_the_axis_is_along_z(self):
        """The paper's 'Rotated' column is in the preferred frame, so the
        maximising axis must be +/- z there."""
        for l, rot in ((2, PAPER_REAL_A2_ROT), (3, PAPER_REAL_A3_ROT)):
            alm = _alm_from_real(rot, l)
            axis = qa.preferred_axis(alm, l)
            angle = np.degrees(np.arccos(np.clip(abs(axis[2]), -1.0, 1.0)))
            assert angle < 5.0, (l, angle)

    def test_the_papers_galactic_coefficients_give_the_published_separation(self):
        """Table 3's Galactic column must give the published 10.3 degrees.

        Table 3 is rounded to two decimals, and the maximising axis is
        sensitive to that rounding, so the agreement is checked with a
        tolerance rather than to the last digit.
        """
        a2 = _alm_from_real(PAPER_REAL_A2_GAL, 2)
        a3 = _alm_from_real(PAPER_REAL_A3_GAL, 3)
        sep = qa.qo_alignment_deg(a2) if False else None
        # qo_alignment_deg takes one alm; combine the two multipoles.
        alm = np.zeros(hp.Alm.getsize(3), dtype=complex)
        for m in range(0, 3):
            alm[hp.Alm.getidx(3, 2, m)] = a2[hp.Alm.getidx(3, 2, m)]
        for m in range(0, 4):
            alm[hp.Alm.getidx(3, 3, m)] = a3[hp.Alm.getidx(3, 3, m)]
        sep = qa.qo_alignment_deg(alm)
        assert 8.0 < sep < 14.0, sep

    def test_the_quadrupole_axis_matches_the_published_one(self):
        a2 = _alm_from_real(PAPER_REAL_A2_GAL, 2)
        axis = qa.preferred_axis(a2, 2)
        angle = np.degrees(np.arccos(np.clip(abs(np.dot(axis, PAPER_N2)), -1.0, 1.0)))
        assert angle < 20.0, angle

    def test_the_table_is_internally_consistent(self):
        """Rotation preserves sum_m (a_lm^real)^2, so the two columns of
        Table 3 must agree."""
        for gal, rot in ((PAPER_REAL_A2_GAL, PAPER_REAL_A2_ROT),
                         (PAPER_REAL_A3_GAL, PAPER_REAL_A3_ROT)):
            sg = sum(v ** 2 for v in gal.values())
            sr = sum(v ** 2 for v in rot.values())
            assert abs(sg - sr) / sg < 0.005


class TestNullDistribution:
    def test_the_null_is_uniform_in_the_absolute_dot_product(self):
        """The paper: '|n2 . n3| which has a uniform distribution on the
        unit interval [0,1]', hence P(angle < a) = 1 - cos(a)."""
        np.random.seed(11)
        angles = []
        for _ in range(400):
            cl = np.zeros(11)
            cl[2:] = np.random.rand(9) * 100.0
            alm = hp.synalm(cl, lmax=10, new=False)
            angles.append(qa.qo_alignment_deg(alm))
        angles = np.asarray(angles)
        for a in (20.0, 30.0, 45.0, 60.0):
            expected = 1.0 - np.cos(np.radians(a))
            assert np.mean(angles < a) == pytest.approx(expected, abs=0.04), a

    def test_the_mean_angle_is_one_radian_not_ninety_degrees(self):
        """The mean angle under the published statistic is 1 radian.

        A common mistake is to assume the mean is 90 degrees, which is the
        mean of the ANGLE for the un-absolute dot product. The published
        statistic uses the absolute value, so the mean is 1 radian.
        """
        np.random.seed(12)
        angles = []
        for _ in range(400):
            cl = np.zeros(11)
            cl[2:] = np.random.rand(9) * 100.0
            alm = hp.synalm(cl, lmax=10, new=False)
            angles.append(qa.qo_alignment_deg(alm))
        angles = np.asarray(angles)
        # angles is already in degrees.
        assert angles.mean() == pytest.approx(57.2958, abs=6.0)

    def test_the_alignment_angle_is_bounded(self):
        np.random.seed(13)
        cl = np.zeros(11)
        cl[2:] = np.random.rand(9) * 100.0
        alm = hp.synalm(cl, lmax=10, new=False)
        angle = qa.qo_alignment_deg(alm)
        assert 0.0 <= angle <= 90.0


class TestRealBasisConversion:
    def test_the_round_trip_is_exact(self):
        np.random.seed(14)
        lmax = 5
        alm = hp.synalm(np.array([0.0, 0.0, 50.0, 30.0, 20.0, 15.0]),
                        lmax=lmax, new=False)
        for l in (2, 3):
            a_real = qa.complex_to_real(alm, lmax, l)
            alm_back = qa.real_to_complex(a_real, lmax, l)
            for m in range(0, l + 1):
                assert alm_back[hp.Alm.getidx(lmax, l, m)] == \
                    pytest.approx(alm[hp.Alm.getidx(lmax, l, m)], abs=1e-12)
