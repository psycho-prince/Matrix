"""Tests for the paired scalar-adapter / official-PolSpice validation harness.

The S_1/2 statistic is the integral of xi(mu)^2 over mu in [-1, 0.5],
corresponding to angular separations above roughly 60 degrees. The
harness previously evaluated that integral on the raw Gauss-Legendre
nodes, which span [-1, 1], and then applied a 0.75 prefactor, which
integrates over the whole sphere and inflates the result.

These tests call the harness's own comparison routine, so a regression
in its integration interval is detected here rather than silently
producing a wrong statistic in CI.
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

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent / "research" / "cmb-anomaly"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


scalar_spice = _load("scalar_spice", RESEARCH / "scalar_spice.py")
validation = _load("run_polspice_validation", RESEARCH / "run_polspice_validation.py")


class S12IntervalTests(unittest.TestCase):
    """The harness must integrate S_1/2 over mu in [-1, 0.5]."""

    def test_full_sphere_interval_is_strictly_larger(self):
        """Integrating over [-1, 1] must not be mistaken for [-1, 0.5]."""
        cl = np.array([0.0, 0.0, 3.0, 1.0, 0.5, 0.25])
        from numpy.polynomial.legendre import leggauss

        nodes, weights = leggauss(2048)
        mu_narrow = -1.0 + (nodes + 1.0) * 0.75
        xi_narrow = scalar_spice.cl_to_xi(cl, mu_narrow)
        narrow = float(0.75 * np.sum(weights * xi_narrow**2))

        xi_wide = scalar_spice.cl_to_xi(cl, nodes)
        wide = float(0.75 * np.sum(weights * xi_wide**2))
        self.assertGreater(wide, narrow)

    def test_scalar_s12_uses_the_same_interval(self):
        """scalar_spice.s12_from_xi_function must agree with the reference."""
        cl = np.zeros(101)
        cl[2:101] = np.linspace(5.0, 0.2, 99)
        got = scalar_spice.s12_from_xi_function(
            lambda mu: scalar_spice.cl_to_xi(cl, mu), order=2048
        )
        nodes, weights = np.polynomial.legendre.leggauss(2048)
        mu = -1.0 + (nodes + 1.0) * 0.75
        xi = scalar_spice.cl_to_xi(cl, mu)
        expected = float(0.75 * np.sum(weights * xi**2))
        self.assertAlmostEqual(got / expected, 1.0, places=12)


class HarnessAgreementTests(unittest.TestCase):
    """The harness must report agreement between the two estimators.

    These exercise `run_polspice_validation.compare_case` end to end
    with a stub PolSpice executable, so the harness's own S_1/2
    arithmetic is what is under test.
    """

    @staticmethod
    def _stub_executable(directory: Path, cl_values: np.ndarray) -> Path:
        """Write a fake `spice` that emits the documented plain-text files."""
        exe = directory / "spice"
        exe.write_text(
            "#!/usr/bin/env python3\n"
            "import sys\n"
            "args = sys.argv[1:]\n"
            "if '-about' in args:\n"
            "    print('SpICE : stub Version 3.8.3_DP')\n"
            "    sys.exit(0)\n"
            "opt = args[args.index('-optinfile') + 1]\n"
            "params = {}\n"
            "for line in open(opt):\n"
            "    if '=' in line:\n"
            "        k, v = line.split('=', 1)\n"
            "        params[k.strip()] = v.strip()\n"
            f"cl = {[float(v) for v in cl_values]!r}\n"
            "with open(params['clfile'], 'w') as fh:\n"
            "    fh.write('# stub\\n')\n"
            "    for i, v in enumerate(cl):\n"
            "        fh.write(f'{i} {v}\\n')\n"
            "with open(params['corfile'], 'w') as fh:\n"
            "    fh.write('# stub\\n')\n"
            "    for i in range(201):\n"
            "        mu = -1.0 + i * 0.01\n"
            "        fh.write(f'{mu} {mu} 0.0\\n')\n"
        )
        exe.chmod(0o755)
        return exe

    def _synthetic_case(self, work: Path):
        """A cleaned synthetic map, binary mask, and the scalar C_l for it."""
        import healpy as hp

        nside, lmax = 64, 60
        cl = np.zeros(lmax + 1)
        cl[2:] = 1.0e3 / (np.arange(2, lmax + 1) *
                          (np.arange(2, lmax + 1) + 1.0))
        sky = hp.synfast(cl, nside=nside, lmax=lmax, mmax=lmax,
                         pol=False, pixwin=False, fwhm=0.0, new=True)
        mask = np.ones(12 * nside * nside)
        mask[:10] = 0.0
        mask = (mask >= 0.5).astype(np.float64)

        fit = sky.copy()
        fit[mask == 0] = hp.UNSEEN
        cleaned, _, _ = hp.remove_dipole(fit, fitval=True, copy=True)
        cleaned[mask == 0] = 0.0

        scalar = scalar_spice.estimate_scalar_cut_sky(
            cleaned, mask, lmax=100, internal_lmax=3 * nside - 1
        )
        stub_cl = np.zeros(101)
        stub_cl[2:101] = np.asarray(scalar["cut_sky_cl"])[2:101]
        return cleaned, mask, stub_cl, 3 * nside - 1

    def test_harness_reports_agreement_when_estimators_match(self):
        """A stub whose C_l match the scalar output must yield ~0 difference."""
        work = Path(tempfile.mkdtemp(prefix="hermes-verify-harness-"))
        try:
            cleaned, mask, stub_cl, internal_lmax = self._synthetic_case(work)
            exe = self._stub_executable(work, stub_cl)
            result = validation.compare_case(
                "stub", cleaned, mask, exe, work / "out", lmax=100,
                internal_lmax=internal_lmax,
            )
            self.assertAlmostEqual(
                result["s12_relative_difference"], 0.0, places=9,
                msg=f"scalar={result['scalar_s12_uK4']} "
                    f"polspice={result['official_polspice_s12_uK4']}",
            )
        finally:
            shutil.rmtree(work, ignore_errors=True)

    def test_harness_detects_a_full_sphere_integration(self):
        """If the harness integrates over [-1, 1], it must disagree loudly.

        This is the regression guard: the stub emits the scalar C_l, so a
        correct harness reports agreement, while a harness that
        integrates over the full sphere reports a large difference.
        """
        work = Path(tempfile.mkdtemp(prefix="hermes-verify-harness-"))
        try:
            cleaned, mask, stub_cl, internal_lmax = self._synthetic_case(work)
            exe = self._stub_executable(work, stub_cl)
            result = validation.compare_case(
                "stub", cleaned, mask, exe, work / "out", lmax=100,
                internal_lmax=internal_lmax,
            )

            nodes, weights = np.polynomial.legendre.leggauss(2048)
            narrow = float(
                0.75 * np.sum(weights * scalar_spice.cl_to_xi(
                    stub_cl, -1.0 + (nodes + 1.0) * 0.75) ** 2)
            )
            full_sphere = float(
                0.75 * np.sum(weights * scalar_spice.cl_to_xi(stub_cl, nodes) ** 2)
            )
            # The two intervals genuinely differ for this map.
            self.assertGreater(full_sphere, narrow * 1.5)
            # The harness must report the narrow-interval value. A harness
            # that integrated over the whole sphere would report full_sphere
            # instead, which this assertion rejects.
            reported = float(result["official_polspice_s12_uK4"])
            self.assertAlmostEqual(reported / narrow, 1.0, places=9)
            self.assertLess(reported / full_sphere, 0.9)
        finally:
            shutil.rmtree(work, ignore_errors=True)


class OfficialPolspiceTests(unittest.TestCase):
    """The official executable must reproduce the scalar estimator."""

    EXE = os.environ.get("POLSPICE_EXE")

    @unittest.skipUnless(
        os.environ.get("POLSPICE_EXE"), "POLSPICE_EXE not set; skipping executable test"
    )
    def test_official_polspice_matches_scalar_s12_on_synthetic_map(self):
        import healpy as hp

        work = Path(tempfile.mkdtemp(prefix="hermes-verify-official-"))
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

            scalar = scalar_spice.estimate_scalar_cut_sky(
                cleaned, mask, lmax=100, internal_lmax=3 * nside - 1
            )

            map_path = work / "map.fits"
            mask_path = work / "mask.fits"
            hp.write_map(str(map_path), cleaned, nest=False, dtype=np.float64)
            hp.write_map(str(mask_path), mask, nest=False, dtype=np.float64)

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
                [str(self.EXE), "-optinfile", str(opt)],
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

            nodes, weights = np.polynomial.legendre.leggauss(2048)
            mu = -1.0 + (nodes + 1.0) * 0.75
            xi = scalar_spice.cl_to_xi(pol_cl, mu)
            pol_s12 = float(0.75 * np.sum(weights * xi**2))
            scalar_s12 = float(scalar["s12_uK4"])
            self.assertAlmostEqual(
                pol_s12 / scalar_s12, 1.0, places=5,
                msg=f"PolSpice S12={pol_s12} scalar S12={scalar_s12}",
            )
        finally:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
