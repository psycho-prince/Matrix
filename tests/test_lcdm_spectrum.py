"""Tests for the Lambda-CDM calibration spectrum and its validation guard.

The Monte Carlo null distribution is only meaningful if the temperature power
spectrum it draws from really is the CMB's. A spectrum read under the wrong
convention (C_l versus D_l = l(l+1)C_l/(2 pi)) looks plausible at l = 2 and
then collapses, which would silently produce a null distribution that is not
the CMB. These tests pin the convention, the parameters and the guard.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
MODULE = REPO / "research/cmb-anomaly/run_lcdm_calibration.py"

_spec = importlib.util.spec_from_file_location("run_lcdm_calibration", MODULE)
_mod = importlib.util.module_from_spec(_spec)
sys.modules["run_lcdm_calibration"] = _mod
_spec.loader.exec_module(_mod)

best_fit_tt_spectrum = _mod.best_fit_tt_spectrum
validate_tt_spectrum = _mod.validate_tt_spectrum
PLANCK2015_TT_ONLY = _mod.PLANCK2015_TT_ONLY


@pytest.fixture(scope="module")
def spectrum():
    return best_fit_tt_spectrum(100)


class TestSpectrumConvention:
    def test_camb_call_returns_c_l_not_d_l(self, spectrum):
        """The returned array is C_l in uK^2, not D_l.

        C_l and D_l differ by l(l+1)/(2 pi), so the two are distinguished by
        where the acoustic peak sits: in D_l it is at l ~ 220, while in C_l the
        Doppler-quadrupole suppression pushes the maximum to l = 2.
        """
        cl = spectrum["cl_full"]
        ells = np.arange(cl.size, dtype=np.float64)
        dl = np.zeros_like(cl)
        dl[1:] = cl[1:] * ells[1:] * (ells[1:] + 1.0) / (2.0 * np.pi)
        assert int(np.argmax(dl[2:])) + 2 == 220
        assert int(np.argmax(cl[2:])) + 2 == 2

    def test_acoustic_peak_is_at_the_expected_multipole(self, spectrum):
        assert spectrum["validation"]["acoustic_peak_l"] == 220

    def test_implied_rms_matches_the_published_cmb_value(self, spectrum):
        rms = spectrum["validation"]["implied_rms_uK"]
        assert 90.0 <= rms <= 120.0, rms

    def test_spectrum_is_in_uK2(self, spectrum):
        """C_2 for the temperature-only best fit is of order 1000 uK^2."""
        assert 500.0 < spectrum["cl"][2] < 2000.0, spectrum["cl"][2]


class TestParameters:
    def test_uses_the_planck_2015_temperature_only_best_fit(self):
        """Copi et al. (2015) use the Planck best fit based on temperature data."""
        assert PLANCK2015_TT_ONLY["H0"] == 67.74
        assert PLANCK2015_TT_ONLY["ombh2"] == 0.02208
        assert PLANCK2015_TT_ONLY["omch2"] == 0.11829
        assert PLANCK2015_TT_ONLY["tau"] == 0.0603
        assert PLANCK2015_TT_ONLY["As"] == 2.243e-9
        assert PLANCK2015_TT_ONLY["ns"] == 0.9672

    def test_unknown_cosmology_is_rejected(self):
        with pytest.raises(ValueError, match="unknown cosmology"):
            best_fit_tt_spectrum(100, cosmology="wmap9")


class TestValidationGuard:
    def test_accepts_the_real_spectrum(self, spectrum):
        checks = validate_tt_spectrum(spectrum["cl_full"])
        assert checks["acoustic_peak_l"] == 220

    def test_rejects_d_l_passed_where_c_l_is_expected(self, spectrum):
        """The exact confusion this guard exists to catch."""
        cl = spectrum["cl_full"]
        ells = np.arange(cl.size, dtype=np.float64)
        dl_as_cl = cl * ells * (ells + 1.0) / (2.0 * np.pi)
        with pytest.raises(ValueError, match="acoustic peak"):
            validate_tt_spectrum(dl_as_cl)

    def test_rejects_a_spectrum_with_no_acoustic_peak(self, spectrum):
        ells = np.arange(spectrum["cl_full"].size, dtype=np.float64)
        powerlaw = np.zeros_like(spectrum["cl_full"])
        powerlaw[2:] = 1.0 / (ells[2:] ** 2.9)
        with pytest.raises(ValueError, match="acoustic peak"):
            validate_tt_spectrum(powerlaw)

    def test_rejects_an_implausible_amplitude(self, spectrum):
        with pytest.raises(ValueError, match="amplitude"):
            validate_tt_spectrum(spectrum["cl_full"] * 100.0)

    def test_rejects_a_flat_spectrum(self, spectrum):
        flat = np.zeros_like(spectrum["cl_full"])
        flat[2:] = 0.001
        with pytest.raises(ValueError):
            validate_tt_spectrum(flat)
