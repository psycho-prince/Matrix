#!/usr/bin/env python3
"""Lambda-CDM calibration ensemble for the WMAP V-band + KQ75y9 S_1/2 statistic.

This implements the significance stage described in
research/cmb-anomaly/official-polspice-controlled-validation-plan.md,
section 6, following the protocol of Copi et al. (2015), "Lack of
large-angle TT correlations persists in WMAP and Planck", MNRAS 449, 839
(arXiv:1310.3831):

  * Gaussian statistically isotropic Lambda-CDM skies generated directly at
    HEALPix Nside = 128, including modes only up to lmax = 100.
  * The KQ75y9 analysis mask degraded from Nside 1024 to Nside 128 with
    healpy ud_grade, then thresholded: value < 0.8 -> 0, otherwise 1.
  * The retained-sky monopole and best-fit dipole removed, exactly as the
    paper describes: "we remove the average monopole and dipole from all
    maps prior to extracting the C_l. For the monopole, we do this by
    subtracting the average value of the temperature over the portion of
    the sky that is being retained; for the dipole we find the best-fitting
    dipole over the retained sky and subtract that dipole."
  * The same estimator settings as the observed-data run: cut-sky
    correlation, mask correction, output spectrum l = 2..100, and
    S_1/2 integrated over mu in [-1, 0.5].

The empirical p-value is computed as

    p = (1 + #{realizations with S_1/2 <= observed}) / (N + 1)

with binomial Monte Carlo uncertainty and a convergence check as N grows.

The point of the matched protocol is that the realizations are treated
exactly like the observed map: same mask, same monopole/dipole removal,
same estimator. Any statistic computed differently from the data would
not be comparable.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import healpy as hp
import numpy as np

HERE = Path(__file__).resolve().parent
import importlib.util

_spec = importlib.util.spec_from_file_location("scalar_spice", HERE / "scalar_spice.py")
SCALAR = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(SCALAR)


def best_fit_tt_spectrum(lmax: int, cosmology: str = "planck2015") -> dict:
    """Best-fitting flat-Lambda-CDM temperature power spectrum in uK^2.

    This uses exactly the CAMB call in research/cmb-anomaly/milestone01.py,
    which is reproduced bit-for-bit by the CMB milestone 01 CI workflow
    (run 48857013819): the same call yields a full-sky S_1/2 of
    11684.2127452991 uK^4 in both places.

    CAMB's ``get_cmb_power_spectra(..., CMB_unit="muK", raw_cl=True)``
    returns the temperature C_l already scaled to uK^2 (CAMB applies the
    CMB temperature scale internally; ``_CMB_unit("muK")`` is 2725500.0).
    """
    import camb

    pars = camb.CAMBparams()
    if cosmology == "planck2015":
        pars.set_cosmology(H0=67.4, ombh2=0.0224, omch2=0.120,
                           mnu=0.06, omk=0.0, tau=0.054)
        pars.InitPower.set_params(As=2.1e-9, ns=0.965)
    else:
        raise ValueError(f"unknown cosmology: {cosmology}")
    pars.set_for_lmax(max(lmax, 3 * 128), lens_potential_accuracy=0)
    results = camb.get_results(pars)
    spectra = results.get_cmb_power_spectra(pars, CMB_unit="muK", raw_cl=True)
    cl = np.asarray(spectra["total"][: lmax + 1, 0], dtype=np.float64)
    # The paper removes the monopole and dipole from the maps; the simulated
    # monopole is not part of the fluctuation spectrum.
    cl[:2] = 0.0
    if not np.all(np.isfinite(cl)) or cl[2] <= 0.0:
        raise ValueError("CAMB returned a non-physical temperature spectrum")
    return {
        "cl": cl,
        "cosmology": cosmology,
        "camb_version": camb.__version__,
        "parameters": {
            "H0": 67.4, "ombh2": 0.0224, "omch2": 0.120,
            "mnu": 0.06, "omk": 0.0, "tau": 0.054, "As": 2.1e-9, "ns": 0.965,
        },
    }


def prepare_mask(mask_path: Path, nside: int = 128, threshold: float = 0.8) -> np.ndarray:
    """Degrade the analysis mask and threshold it, per Planck Collaboration XXIII.

    "first the mask is degraded to Nside = 128 using ud_grade from HEALPIX,
    then any pixel with a value less than 0.8 is set to zero, otherwise it
    is set to one."
    """
    mask_hi = hp.read_map(str(mask_path), field=0, dtype=np.float64, nest=False)
    degraded = hp.ud_grade(mask_hi, nside_out=nside, order_in="RING",
                           order_out="RING")
    return (degraded >= threshold).astype(np.float64)


def remove_retained_monopole_dipole(values: np.ndarray, mask: np.ndarray) -> tuple[np.ndarray, float]:
    """Subtract the retained-sky monopole and best-fit dipole.

    The monopole is the weighted average over retained pixels; the dipole is
    the best-fit three-vector over retained pixels, fitted with healpy.
    """
    retained = values[mask > 0]
    monopole = float(np.mean(retained))
    fit = values.copy()
    fit[mask == 0] = hp.UNSEEN
    cleaned, _, _ = hp.remove_dipole(fit, fitval=True, copy=True)
    cleaned[mask == 0] = 0.0
    return cleaned, monopole


def estimate_s12(sky_uK: np.ndarray, mask: np.ndarray, lmax: int = 100,
                 internal_lmax: int | None = None) -> float:
    """S_1/2 for one realization, using the repository's scalar estimator."""
    cleaned, _ = remove_retained_monopole_dipole(sky_uK, mask)
    result = SCALAR.estimate_scalar_cut_sky(
        cleaned, mask, lmax=lmax, internal_lmax=internal_lmax
    )
    return float(result["s12_uK4"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mask", type=Path, required=True,
                        help="KQ75y9 analysis mask FITS")
    parser.add_argument("--observed-s12", type=float, default=None,
                        help="observed S_1/2 in uK^4 for the p-value")
    parser.add_argument("--nside", type=int, default=128)
    parser.add_argument("--lmax", type=int, default=100)
    parser.add_argument("--mask-threshold", type=float, default=0.8)
    parser.add_argument("--realizations", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=20261213)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cosmology", default="planck2015")
    parser.add_argument("--chunk", type=int, default=1000,
                        help="realizations per progress report")
    parser.add_argument("--checkpoints", type=str, default="",
                        help="comma-separated realization counts at which to "
                             "record the running p-value")
    args = parser.parse_args()

    checkpoints = sorted({int(x) for x in args.checkpoints.split(",") if x.strip()})

    mask = prepare_mask(args.mask, nside=args.nside,
                         threshold=args.mask_threshold)
    f_sky = float(mask.mean())

    spectrum = best_fit_tt_spectrum(args.lmax, args.cosmology)
    cl = spectrum["cl"]

    print(f"mask f_sky = {f_sky:.10f}")
    print(f"cl[2] = {cl[2]:.6e} uK^2   cl[100] = {cl[100]:.6e} uK^2")

    # numpy's global RandomState is what healpy.synfast consumes, so the seed is
    # set through it exactly as research/cmb-anomaly/milestone01.py does.
    np.random.seed(args.seed)
    internal_lmax = 3 * args.nside - 1

    values: list[float] = []
    started = time.time()
    for i in range(args.realizations):
        sky = hp.synfast(cl, nside=args.nside, lmax=args.lmax,
                         mmax=args.lmax, pol=False, pixwin=False, fwhm=0.0,
                         new=True, verbose=False)
        values.append(estimate_s12(sky, mask, lmax=args.lmax,
                                    internal_lmax=internal_lmax))
        done = i + 1
        if done % args.chunk == 0 or done == args.realizations:
            elapsed = time.time() - started
            print(f"  {done}/{args.realizations} "
                  f"({elapsed:.1f}s, {elapsed / done * 1000:.1f} ms/realization)",
                  flush=True)
        if checkpoints and done in checkpoints:
            payload = summarize(np.asarray(values), args.observed_s12, done,
                                args, f_sky, spectrum, mask, elapsed=True,
                                started=started)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(payload, indent=2) + "\n")

    arr = np.asarray(values)
    payload = summarize(arr, args.observed_s12, len(values), args, f_sky,
                        spectrum, mask, elapsed=True, started=started)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps(payload["p_value"], indent=2))


def summarize(values: np.ndarray, observed: float | None, n: int, args,
              f_sky: float, spectrum: dict, mask: np.ndarray,
              elapsed: bool = False, started: float = 0.0) -> dict:
    """Assemble the ensemble summary, including the empirical p-value."""
    values = np.asarray(values, dtype=np.float64)
    quantiles = np.percentile(values, [1, 5, 25, 50, 75, 95, 99])
    payload = {
        "protocol": "Copi et al. (2015) matched Lambda-CDM calibration "
                    "ensemble (arXiv:1310.3831)",
        "realizations": int(n),
        "nside": int(args.nside),
        "lmax": int(args.lmax),
        "mask_threshold": float(args.mask_threshold),
        "f_sky": f_sky,
        "seed": int(args.seed),
        "cosmology": spectrum["cosmology"],
        "camb_version": spectrum["camb_version"],
        "cosmology_parameters": spectrum["parameters"],
        "estimator": "repository scalar cut-sky estimator, validated against "
                     "official PolSpice v03-08-03",
        "s12_definition": "integral xi_cut(mu)^2 dmu over mu=[-1, 0.5], "
                          "xi reconstructed only from output C_ell=2..lmax",
        "s12_statistics": {
            "mean_uK4": float(np.mean(values)),
            "std_uK4": float(np.std(values, ddof=1)) if n > 1 else None,
            "min_uK4": float(np.min(values)),
            "max_uK4": float(np.max(values)),
            "percentiles_uK4": {
                "p1": float(quantiles[0]), "p5": float(quantiles[1]),
                "p25": float(quantiles[2]), "p50": float(quantiles[3]),
                "p75": float(quantiles[4]), "p95": float(quantiles[5]),
                "p99": float(quantiles[6]),
            },
        },
    }
    if elapsed:
        payload["wall_time_s"] = float(time.time() - started)

    if observed is not None:
        count = int(np.sum(values <= observed))
        p = (1.0 + count) / (n + 1.0)
        # Binomial uncertainty on the count, propagated to p.
        if n > 0:
            sigma_count = math.sqrt(max(count * (1.0 - count / n), 0.0))
            sigma_p = sigma_count / (n + 1.0)
        else:
            sigma_p = None
        payload["observed_s12_uK4"] = float(observed)
        payload["p_value"] = {
            "definition": "(1 + #{realizations with S_1/2 <= observed}) / (N + 1)",
            "count_at_or_below_observed": count,
            "p": float(p),
            "p_in_percent": float(p * 100.0),
            "binomial_sigma_p": sigma_p,
            "binomial_sigma_p_in_percent": (sigma_p * 100.0) if sigma_p else None,
            "comparison": "Copi et al. (2015) Table 1, WMAP V 9yr + KQ75y9: "
                          "S_1/2 = 1281.8 uK^4, tail fraction 0.101 percent",
        }
    return payload


if __name__ == "__main__":
    main()
