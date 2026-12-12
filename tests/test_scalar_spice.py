import unittest

import healpy as hp
import numpy as np
from numpy.polynomial.legendre import leggauss

from research.cmb_anomaly_scalar import (
    cl_to_xi,
    estimate_scalar_cut_sky,
    scalar_mask_corrected_xi,
    s12_from_xi_function,
    xi_to_cl,
)


class ScalarSpiceMathTests(unittest.TestCase):
    def test_full_sky_mask_leaves_correlation_unchanged(self):
        cl = np.array([0.0, 0.0, 2.5, 0.75, 0.2])
        mu, _ = leggauss(128)
        mask_cl = np.zeros_like(cl)
        mask_cl[0] = 4.0 * np.pi
        got = scalar_mask_corrected_xi(cl, mask_cl, mu)
        expected = cl_to_xi(cl, mu)
        np.testing.assert_allclose(got, expected, rtol=1e-12, atol=1e-12)

    def test_xi_cl_round_trip_for_low_order_polynomial(self):
        cl = np.array([0.0, 0.0, 3.0, 1.25, 0.5, 0.125])
        mu, weights = leggauss(128)
        xi = cl_to_xi(cl, mu)
        recovered = xi_to_cl(xi, mu, weights, len(cl) - 1)
        np.testing.assert_allclose(recovered, cl, rtol=1e-11, atol=1e-11)

    def test_s12_constant_correlation(self):
        value = 2.0
        got = s12_from_xi_function(lambda mu: np.full_like(mu, value))
        self.assertAlmostEqual(got, value**2 * 1.5, places=12)

    def test_masked_scalar_pipeline_on_controlled_healpix_sky(self):
        nside, lmax = 16, 20
        ells = np.arange(lmax + 1)
        theory_cl = np.zeros(lmax + 1)
        theory_cl[2:] = 1.0 / (ells[2:] * (ells[2:] + 1.0))
        sky = hp.synfast(theory_cl, nside=nside, lmax=lmax, new=True, verbose=False)
        theta, _ = hp.pix2ang(nside, np.arange(hp.nside2npix(nside)))
        mask = (theta > 0.35).astype(float)
        result = estimate_scalar_cut_sky(
            sky, mask, lmax=lmax, internal_lmax=lmax, quadrature_order=128
        )
        self.assertTrue(np.isfinite(result["s12_uK4"]))
        self.assertGreaterEqual(result["s12_uK4"], 0.0)
        self.assertAlmostEqual(result["f_sky"], float(mask.mean()))
        self.assertEqual(result["internal_lmax"], lmax)
        output_cl = np.asarray(result["cut_sky_cl"])
        np.testing.assert_array_equal(output_cl[:2], np.zeros(2))
        expected_s12 = s12_from_xi_function(
            lambda mu: cl_to_xi(output_cl[2:], mu) if False else cl_to_xi(output_cl, mu),
            order=128
        )
        self.assertAlmostEqual(result["s12_uK4"], expected_s12, places=10)
        self.assertIn("s12_internal_lmax_diagnostic_uK4", result)

    def test_namaster_spin0_crosscheck_on_controlled_map(self):
        try:
            from research.cmb_anomaly_scalar import estimate_namaster_spin0
            import pymaster  # noqa: F401
        except ImportError:
            self.skipTest("pymaster is not installed in this test environment")
        nside, lmax = 16, 20
        ells = np.arange(lmax + 1)
        theory_cl = np.zeros(lmax + 1)
        theory_cl[2:] = 1.0 / (ells[2:] * (ells[2:] + 1.0))
        sky = hp.synfast(theory_cl, nside=nside, lmax=lmax, new=True, verbose=False)
        theta, _ = hp.pix2ang(nside, np.arange(hp.nside2npix(nside)))
        mask = (theta > 0.35).astype(float)
        result = estimate_namaster_spin0(sky, mask, lmax=lmax)
        self.assertEqual(len(result["bandpowers_uK2"]), lmax - 1)
        self.assertTrue(np.isfinite(result["s12_from_bandpowers_uK4"]))


if __name__ == "__main__":
    unittest.main()
