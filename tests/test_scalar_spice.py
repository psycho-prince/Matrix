import unittest

import numpy as np
from numpy.polynomial.legendre import leggauss

from research.cmb_anomaly_scalar import (
    cl_to_xi,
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


if __name__ == "__main__":
    unittest.main()
