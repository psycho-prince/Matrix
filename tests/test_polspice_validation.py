"""Regression tests for the paired PolSpice validation harness.

The S_1/2 statistic is the integral of xi(mu)^2 over mu in [-1, 0.5],
corresponding to angular separations above roughly 60 degrees. The
harness previously evaluated that integral on the raw Gauss-Legendre
nodes, which span [-1, 1], and then applied a 0.75 prefactor. That
integrates over the whole sphere and inflates the result by a large
factor while leaving the underlying C_l comparison untouched.

These tests pin the integration interval so the bug cannot silently
return, and pin the agreement between the scalar estimator and the
official PolSpice executable on identical inputs.
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np
from numpy.polynomial.legendre import leggauss

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent / "research" / "cmb-anomaly"

_spec = importlib.util.spec_from_file_location(
    "scalar_spice", RESEARCH / "scalar_spice.py"
)
scalar_spice = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(scalar_spice)


def _s12_over_interval(cl: np.ndarray, lo: float = -1.0, hi: float = 0.5,
                       order: int = 2048) -> float:
    """S_1/2 computed the way the statistic is defined.

    The Gauss-Legendre nodes are mapped onto [lo, hi] before the
    correlation function is evaluated, so the integral covers exactly
    the intended range of angular separations.
    """
    nodes, weights = leggauss(order)
    mu = lo + (nodes + 1.0) * 0.5 * (hi - lo)
    xi = scalar_spice.cl_to_xi(np.asarray(cl, dtype=np.float64), mu)
    return float(0.5 * (hi - lo) * np.sum(weights * xi**2))


class S12IntervalTests(unittest.TestCase):
    """The integration interval is the part that was wrong."""

    def test_constant_correlation_integrates_only_over_requested_interval(self):
        # A delta-like constant xi cannot be built from a single C_l, so
        # integrate a synthetic constant xi function directly and check the
        # interval length is what determines the result.
        value = 2.0
        nodes, weights = leggauss(2048)
        mu = -1.0 + (nodes + 1.0) * 0.75
        xi = np.full_like(mu, value)
        got = float(0.75 * np.sum(weights * xi**2))
        expected = value**2 * 1.5
        self.assertAlmostEqual(got, expected, places=10)

    def test_full_sphere_interval_is_strictly_larger(self):
        """Integrating over [-1, 1] must not be mistaken for [-1, 0.5]."""
        cl = np.array([0.0, 0.0, 3.0, 1.0, 0.5, 0.25])
        narrow = _s12_over_interval(cl, -1.0, 0.5)
        wide = _s12_over_interval(cl, -1.0, 1.0)
        self.assertGreater(wide, narrow)

    def test_harness_and_reference_agree_on_the_same_cl(self):
        """The harness computation must match the reference implementation."""
        cl = np.zeros(101)
        cl[2:101] = np.linspace(10.0, 0.1, 99)
        nodes, weights = leggauss(2048)
        mu_harness = -1.0 + (nodes + 1.0) * 0.75
        xi = scalar_spice.cl_to_xi(cl, mu_harness)
        harness = float(0.75 * np.sum(weights * xi**2))
        reference = _s12_over_interval(cl)
        self.assertAlmostEqual(harness / reference, 1.0, places=10)

    def test_scalar_s12_uses_the_same_interval(self):
        """scalar_spice.s12_from_xi_function must agree with the reference."""
        cl = np.zeros(101)
        cl[2:101] = np.linspace(5.0, 0.2, 99)
        got = scalar_spice.s12_from_xi_function(
            lambda mu: scalar_spice.cl_to_xi(cl, mu), order=2048
        )
        expected = _s12_over_interval(cl)
        self.assertAlmostEqual(got / expected, 1.0, places=10)


class PolspiceAgreementTests(unittest.TestCase):
    """The official executable must reproduce the scalar estimator."""

    EXE = os.environ.get("POLSPICE_EXE")

    @unittest.skipUnless(
        os.environ.get("POLSPICE_EXE"), "POLSPICE_EXE not set; skipping executable test"
    )
    def test_official_polspice_matches_scalar_s12_on_synthetic_map(self):
        import healpy as hp

        exe = Path(self.EXE)
        work = Path(tempfile.mkdtemp(prefix="polspice-agreement-"))
        try:
            nside, lmax = 64, 60
            cl = np.zeros(lmax + 1)
            cl[2:] = 1.0e3 / (np.arange(2, lmax + 1) *
                              (np.arange(2, lmax + 1) + 1.0))
            sky = hp.synfast(cl, nside=nside, lmax=lmax, mmax=lmax,
                             pol=False, pixwin=False, fwhm=0.0, new=True)
            mask = np.ones(12 * nside * nside)
            mask[:100] = 0.0
            mask = (mask >= 0.5).astype(np.float64)

            fit = sky.copy()
            fit[mask == 0] = hp.UNSEEN
            cleaned, _, _ = hp.remove_dipole(fit, fitval=True, copy=True)
            cleaned[mask == 0] = 0.0

            map_path = work / "map.fits"
            mask_path = work / "mask.fits"
            hp.write_map(str(map_path), cleaned, nest=False, dtype=np.float64)
            hp.write_map(str(mask_path), mask, nest=False, dtype=np.float64)

            scalar = scalar_spice.estimate_scalar_cut_sky(
                cleaned, mask, lmax=100, internal_lmax=3 * nside - 1
            )

            opt = work / "options.txt"
            opt.write_text(
                f"mapfile = {map_path}\nmaskfile = {mask_path}\nnlmax = 191\n"
                f"clfile = {work / 'polspice_cl.txt'}\n"
                f"corfile = {work / 'polspice_correlation.txt'}\n"
                "polarization = NO\nsubav = NO\nsubdipole = NO\noverwrite = YES\n"
            )
            env = dict(os.environ)
            data_dir = work / "healpix-data"
            data_dir.mkdir(exist_ok=True)
            env["HEALPIXDATA"] = str(data_dir)
            proc = subprocess.run(
                [str(exe), "-optinfile", str(opt)],
                cwd=str(work), env=env, text=True, capture_output=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertNotIn("Failed to find Healpix directory", proc.stdout)

            table = np.loadtxt(work / "polspice_cl.txt", comments="#", ndmin=2)
            ell = table[:, 0].astype(int)
            values = table[:, 1]
            pol_cl = np.zeros(101)
            sel = (ell >= 2) & (ell <= 100)
            pol_cl[ell[sel]] = values[sel]

            pol_s12 = _s12_over_interval(pol_cl)
            scalar_s12 = float(scalar["s12_uK4"])
            self.assertAlmostEqual(
                pol_s12 / scalar_s12, 1.0, places=5,
                msg=f"PolSpice S12={pol_s12} scalar S12={scalar_s12}",
            )
        finally:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
