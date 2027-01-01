#!/usr/bin/env python3
"""Decompose the cut-sky S_1/2 deficit into power and cross-term contributions.

Why this exists
---------------
A low S_1/2 does not by itself mean that every low multipole has unusually
low power. The statistic is a quadratic form in the mask-corrected C_ell,

    S_1/2 = int_{-1}^{0.5} xi(mu)^2 dmu
           = sum_{ell,ell'} W_{ell,ell'} C_ell C_ell'

and it contains both diagonal terms (each C_ell's own square) and cross terms
between different multipoles. The cross terms can cancel, so a deficit could
in principle come from cancellation rather than from missing power. This
script separates the two.

The decomposition is exact: the diagonal and off-diagonal parts sum to S_1/2
to machine precision, and the quadratic form is checked against the
estimator's own number.

Method
------
The C_ell that enter the quadratic form are the mask-corrected ones, because
the estimator applies the mask correction before projecting to the output
multipole range. The script uses the repository's own WMAP preparation, which
converts the LAMBDA product from mK to uK and fits the residual monopole and
dipole on the retained pixels only.

For the null, Lambda-CDM skies are generated at the analysis Nside with modes
only up to lmax, given the same mask, and passed through exactly the same
estimator. The per-multipole comparison therefore uses the same estimator on
both sides.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
from numpy.polynomial.legendre import leggauss

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("scalar_spice", REPO / "research/cmb-anomaly/scalar_spice.py")
assert _spec is not None and _spec.loader is not None
ss = importlib.util.module_from_spec(_spec)
sys.modules["scalar_spice"] = ss
_spec.loader.exec_module(ss)

sys.path.insert(0, str(REPO / "research/cmb-anomaly"))
import run_lcdm_calibration as rlc  # noqa: E402

import healpy as hp  # noqa: E402


def s12_quadratic_matrix(lmax: int, order: int = 1024) -> np.ndarray:
    """Matrix W with S_1/2 = c^T W c for c = C_2..C_lmax.

    The statistic integrates xi(mu)^2 over mu in [-1, 0.5] with the
    Gauss-Legendre nodes mapped onto that interval, and xi is reconstructed
    from C_ell with xi(mu) = sum (2l+1) C_l P_l(mu) / (4 pi).
    """
    nodes, weights = leggauss(order)
    mu = -1.0 + (nodes + 1.0) * 0.75
    basis = ss.legendre_basis(mu, lmax)
    coeff = (2.0 * np.arange(lmax + 1) + 1.0) / (4.0 * np.pi)
    A = basis[:, 2:] * coeff[2:]
    W = 0.75 * (A.T @ (weights[:, None] * A))
    # The product is mathematically symmetric, but BLAS sums W[i, j] and
    # W[j, i] in different orders, so bit-level asymmetry can appear and the
    # exactness test (rtol=1e-12, atol=0) fails on some BLAS builds. The
    # antisymmetric noise is at the 1e-16 level; averaging it away makes the
    # symmetry hold by construction on every platform.
    return 0.5 * (W + W.T)


def corrected_cl(temp_masked_uK: np.ndarray, mask: np.ndarray,
                 lmax: int, internal_lmax: int, mask_cl: np.ndarray | None = None):
    """The mask-corrected C_ell the estimator itself uses.

    The mask's own C_ell is constant across a Monte Carlo ensemble, so it
    can be passed in to avoid recomputing it for every realization.
    """
    map_cl = hp.anafast(temp_masked_uK * mask, lmax=internal_lmax, iter=0, pol=False)
    if mask_cl is None:
        mask_cl = hp.anafast(mask, lmax=internal_lmax, iter=0, pol=False)
    order = max(2 * (internal_lmax + 1), 1024)
    mu, weights = ss._cached_leggauss(order)
    xi = ss.scalar_mask_corrected_xi(map_cl, mask_cl, mu)
    cut_cl = ss.xi_to_cl(xi, mu, weights, lmax)
    cut_cl[:min(2, len(cut_cl))] = 0.0
    return cut_cl, map_cl, mask_cl


def decompose(cl: np.ndarray, W: np.ndarray) -> dict:
    """Split the quadratic form into its diagonal and off-diagonal parts."""
    c = np.asarray(cl[2:2 + W.shape[0]], dtype=np.float64)
    full = float(c @ W @ c)
    diag_terms = np.diag(W) * c**2
    diagonal = float(diag_terms.sum())
    return {
        "s12_full": full,
        "s12_diagonal": diagonal,
        "s12_offdiagonal": full - diagonal,
        "diagonal_terms": diag_terms,
        "cl": c,
    }


def prepare_observed(nside: int, threshold: float):
    cleaned, mask, meta = ss.prepare_wmap_v_kq75(
        REPO / "data/cmb/wmap_dr5/wmap_band_imap_r9_9yr_V_v5.fits",
        REPO / "data/cmb/wmap_dr5/wmap_temperature_kq75_analysis_mask_r10_9yr_v5.fits",
        nside_out=nside, mask_threshold=threshold,
    )
    return cleaned, mask, meta


def lcdm_spectrum(lmax: int, nside: int) -> np.ndarray:
    import camb
    pars = camb.CAMBparams()
    pars.set_cosmology(H0=67.74, ombh2=0.02208, omch2=0.11829, mnu=0.06,
                       omk=0.0, tau=0.0603)
    pars.InitPower.set_params(As=2.243e-9, ns=0.9672)
    pars.set_for_lmax(3 * nside, lens_potential_accuracy=0)
    res = camb.get_results(pars)
    arr = res.get_cmb_power_spectra(pars, CMB_unit="muK", raw_cl=True)["total"]
    cl = np.asarray(arr[: lmax + 1, 0], dtype=float)
    cl[:2] = 0.0
    return cl


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nside", type=int, default=128)
    parser.add_argument("--lmax", type=int, default=100)
    parser.add_argument("--internal-lmax", type=int, default=383)
    parser.add_argument("--mask-threshold", type=float, default=0.8)
    parser.add_argument("--realizations", type=int, default=60)
    parser.add_argument("--seed", type=int, default=20261213)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    cleaned, mask, meta = prepare_observed(args.nside, args.mask_threshold)
    f_sky = float(mask.mean())

    cut_cl, map_cl, mask_cl = corrected_cl(cleaned, mask, args.lmax, args.internal_lmax)
    W = s12_quadratic_matrix(args.lmax)
    dec = decompose(cut_cl, W)
    est = rlc.estimate_s12(cleaned, mask, lmax=args.lmax, internal_lmax=args.internal_lmax)

    print("=" * 76)
    print("OBSERVED WMAP V-band + KQ75y9")
    print("=" * 76)
    print(f"  f_sky = {f_sky:.10f}")
    print(f"  estimator's S_1/2                    = {est:.6f} uK^4")
    print(f"  quadratic form from corrected C_l    = {dec['s12_full']:.6f} uK^4")
    print(f"  |difference|                         = {abs(est - dec['s12_full']):.3e}")
    print(f"  diagonal    sum_ell W_ell,ell C_ell^2 = {dec['s12_diagonal']:.6f}")
    print(f"  off-diagonal (cross terms)           = {dec['s12_offdiagonal']:.6f}")
    print(f"  off-diagonal / diagonal               = {dec['s12_offdiagonal']/dec['s12_diagonal']:.4f}")

    print()
    print("=" * 76)
    print("LAMBDA-CDM ENSEMBLE (same mask, same estimator)")
    print("=" * 76)
    cl_in = lcdm_spectrum(args.lmax, args.nside)
    np.random.seed(args.seed)
    ens_cut_cl, ens_s12 = [], []
    for _ in range(args.realizations):
        sky = hp.synfast(cl_in, nside=args.nside, lmax=args.lmax, mmax=args.lmax,
                         pol=False, pixwin=False, fwhm=0.0, new=True, verbose=False)
        cc = rlc.remove_retained_monopole_dipole(sky, mask)[0]
        ccl, _, _ = corrected_cl(cc, mask, args.lmax, args.internal_lmax)
        ens_cut_cl.append(ccl)
        ens_s12.append(rlc.estimate_s12(cc, mask, lmax=args.lmax,
                                         internal_lmax=args.internal_lmax))
    ens_cut_cl = np.asarray(ens_cut_cl)
    ens_s12 = np.asarray(ens_s12)
    mu_cl = ens_cut_cl.mean(axis=0)
    sd_cl = ens_cut_cl.std(axis=0, ddof=1)
    dec_ens = decompose(mu_cl, W)

    print(f"  realizations        = {args.realizations}")
    print(f"  S_1/2 mean          = {ens_s12.mean():.1f} uK^4   (sd {ens_s12.std(ddof=1):.1f})")
    print(f"  observed S_1/2      = {est:.1f} uK^4")
    print(f"  observed below      = {float(np.mean(ens_s12 <= est))*100:.2f} % of realizations")

    print()
    print("=" * 76)
    print("WHERE THE DEFICIT COMES FROM")
    print("=" * 76)
    print(f"  {'':24} {'full':>14} {'diagonal':>14} {'off-diagonal':>14}")
    for label, d in [("observed", dec), ("ensemble mean", dec_ens)]:
        print(f"  {label:24} {d['s12_full']:>14.2f} {d['s12_diagonal']:>14.2f} "
              f"{d['s12_offdiagonal']:>14.2f}")
    print()
    print(f"  deficit (full)      = {dec_ens['s12_full'] - dec['s12_full']:>12.2f} uK^4")
    print(f"  deficit (diagonal)  = {dec_ens['s12_diagonal'] - dec['s12_diagonal']:>12.2f} uK^4")
    print(f"  deficit (off-diag)  = {dec_ens['s12_offdiagonal'] - dec['s12_offdiagonal']:>12.2f} uK^4")
    frac_diag = (dec_ens['s12_diagonal'] - dec['s12_diagonal']) / (
        (dec_ens['s12_diagonal'] - dec['s12_diagonal']) - (dec_ens['s12_offdiagonal'] - dec['s12_offdiagonal']))
    print(f"  share of the deficit carried by the diagonal (power) part: {frac_diag:.3f}")

    print()
    print("=" * 76)
    print("PER-MULTIPOLE COMPARISON (observed vs ensemble, mask-corrected C_l)")
    print("=" * 76)
    print("   ell   observed C_l   ensemble mean   ensemble sd     z-score")
    zs = []
    ells = np.arange(2, args.lmax + 1)
    for l in range(2, args.lmax + 1):
        sd = sd_cl[l]
        z = (cut_cl[l] - mu_cl[l]) / sd if sd > 0 else 0.0
        zs.append(z)
        if l <= 20 or l % 10 == 0:
            print(f"   {l:>4}   {cut_cl[l]:>12.4f}   {mu_cl[l]:>12.4f}   {sd_cl[l]:>10.4f}   {z:>8.2f}")
    zs = np.asarray(zs)
    print(f"\n   mean z over ell=2..{args.lmax} = {zs.mean():+.3f}")
    print(f"   min  z                  = {zs.min():+.3f} at ell={ells[np.argmin(zs)]}")
    print(f"   max  z                  = {zs.max():+.3f} at ell={ells[np.argmax(zs)]}")
    print(f"   fraction with z < -1     = {float(np.mean(zs < -1.0)):.3f}  (0.159 expected if normal)")
    print(f"   fraction with z > +1     = {float(np.mean(zs > 1.0)):.3f}  (0.159 expected if normal)")

    payload = {
        "protocol": "S_1/2 diagonal / cross-term decomposition, WMAP V-band + KQ75y9",
        "f_sky": f_sky,
        "nside": args.nside,
        "lmax": args.lmax,
        "internal_lmax": args.internal_lmax,
        "mask_threshold": args.mask_threshold,
        # The seed and the ensemble size, so that every number derived
        # from the Monte Carlo can be re-derived by anyone. Without them
        # the ensemble below is a random draw that nobody can check.
        "seed": args.seed,
        "ensemble_realizations": args.realizations,
        "preparation": meta,
        "observed": {
            "s12_full": dec["s12_full"],
            "s12_diagonal": dec["s12_diagonal"],
            "s12_offdiagonal": dec["s12_offdiagonal"],
            "estimator_s12": est,
            "per_ell_diagonal_terms": dec["diagonal_terms"].tolist(),
            "ells": ells.tolist(),
            "corrected_cl": cut_cl[: args.lmax + 1].tolist(),
            "raw_map_cl": map_cl[: args.lmax + 1].tolist(),
        },
        "ensemble_mean": {
            "s12_full": dec_ens["s12_full"],
            "s12_diagonal": dec_ens["s12_diagonal"],
            "s12_offdiagonal": dec_ens["s12_offdiagonal"],
            "mean_cl": mu_cl.tolist(),
            "sd_cl": sd_cl.tolist(),
            "z_scores": zs.tolist(),
        },
        "ensemble_s12": ens_s12.tolist(),
        "ensemble_realizations": args.realizations,
        "deficit": {
            "full": dec_ens["s12_full"] - dec["s12_full"],
            "diagonal": dec_ens["s12_diagonal"] - dec["s12_diagonal"],
            "offdiagonal": dec_ens["s12_offdiagonal"] - dec["s12_offdiagonal"],
            "fraction_from_diagonal": frac_diag,
        },
    }
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, indent=2) + "\n")
        print(f"\nwrote {args.output}")


if __name__ == "__main__":
    main()
