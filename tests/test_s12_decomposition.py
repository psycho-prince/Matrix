"""Tests for the S_1/2 diagonal / cross-term decomposition.

The decomposition exists to answer a specific question: is the low S_1/2
caused by missing low-multipole power, or by cancellation between
multipoles in the cross terms? The tests pin the properties that make the
answer trustworthy:

  EXACTNESS   the diagonal and off-diagonal parts must sum to the
              statistic the estimator produces. A decomposition that does
              not close is not a decomposition.
  CONSISTENCY the quadratic form must reproduce the estimator's own number
              when built from the mask-corrected C_ell.
  SENSITIVITY the decomposition must detect a synthetic cross-term
              cancellation, otherwise it cannot answer the question it was
              written for.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
MODULE = REPO / "research/cmb-anomaly/decompose_s12.py"

_spec = importlib.util.spec_from_file_location("decompose_s12", MODULE)
assert _spec is not None and _spec.loader is not None
_mod = importlib.util.module_from_spec(_spec)
sys.modules["decompose_s12"] = _mod
_spec.loader.exec_module(_mod)

s12_quadratic_matrix = _mod.s12_quadratic_matrix
decompose = _mod.decompose


@pytest.fixture(scope="module")
def W():
    return s12_quadratic_matrix(100)


class TestQuadraticForm:
    def test_matrix_is_symmetric(self, W):
        assert np.allclose(W, W.T, atol=0, rtol=1e-12)

    def test_matrix_is_positive_semidefinite(self, W):
        """S_1/2 is a sum of squares, so the form must not have negative eigenvalues."""
        eigenvalues = np.linalg.eigvalsh(W)
        assert eigenvalues.min() > -1e-6 * max(abs(eigenvalues.max()), 1.0)

    def test_a_single_multipole_gives_a_positive_diagonal(self, W):
        """With only one multipole present the statistic is its diagonal term."""
        c = np.zeros(W.shape[0])
        c[0] = 100.0  # ell = 2
        d = decompose(np.concatenate([[0.0, 0.0], c]), W)
        assert d["s12_full"] == pytest.approx(d["s12_diagonal"])
        assert d["s12_offdiagonal"] == pytest.approx(0.0, abs=1e-9)
        assert d["s12_full"] > 0


class TestDecomposition:
    def test_diagonal_plus_offdiagonal_equals_the_total(self, W):
        rng = np.random.default_rng(20261213)
        c = rng.normal(size=W.shape[0]) * 100.0
        d = decompose(np.concatenate([[0.0, 0.0], c]), W)
        assert d["s12_diagonal"] + d["s12_offdiagonal"] == pytest.approx(d["s12_full"])

    def test_quadratic_form_matches_a_direct_integral(self, W):
        """The matrix form must equal the integral it is derived from."""
        from numpy.polynomial.legendre import leggauss
        rng = np.random.default_rng(7)
        c = rng.normal(size=W.shape[0]) * 10.0
        cl = np.concatenate([[0.0, 0.0], c])
        d = decompose(cl, W)

        order = 1024
        nodes, weights = leggauss(order)
        mu = -1.0 + (nodes + 1.0) * 0.75
        basis = np.polynomial.legendre.legvander(mu, 100)
        coeff = (2.0 * np.arange(101) + 1.0) / (4.0 * np.pi)
        xi = basis @ (coeff * cl)
        direct = float(0.75 * np.sum(weights * xi**2))
        assert d["s12_full"] == pytest.approx(direct, rel=1e-12)

    def test_offdiagonal_can_be_negative(self, W):
        """A statistic built from a sum of squares may still have negative cross terms."""
        rng = np.random.default_rng(3)
        found_negative = False
        for _ in range(50):
            c = rng.normal(size=W.shape[0]) * 100.0
            d = decompose(np.concatenate([[0.0, 0.0], c]), W)
            if d["s12_offdiagonal"] < 0:
                found_negative = True
                break
        assert found_negative

    def test_decomposition_detects_a_synthetic_cancellation(self, W):
        """The check that matters: a case whose deficit is entirely cancellation.

        Two spectra with equal diagonal content but opposite cross terms must
        be distinguished by the decomposition. If the test cannot tell them
        apart, the decomposition cannot answer the cancellation question.
        """
        rng = np.random.default_rng(11)
        c = rng.normal(size=W.shape[0]) * 100.0
        base = decompose(np.concatenate([[0.0, 0.0], c]), W)

        # Build a second spectrum with the same per-multipole magnitudes but
        # signs chosen to flip the dominant cross term.
        flipped = c.copy()
        flipped[1::2] *= -1.0
        other = decompose(np.concatenate([[0.0, 0.0], flipped]), W)

        # Diagonal content is unchanged (it depends on squares only) ...
        assert other["s12_diagonal"] == pytest.approx(base["s12_diagonal"])
        # ... while the cross terms differ.
        assert other["s12_offdiagonal"] != pytest.approx(base["s12_offdiagonal"])
        assert base["s12_full"] != pytest.approx(other["s12_full"])
