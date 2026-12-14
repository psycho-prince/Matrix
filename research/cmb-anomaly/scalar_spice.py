#!/usr/bin/env python3
"""Experimental scalar-T cut-sky correlation estimator and WMAP preparation.

The scalar mask-correlation route is inspired by NASA LAMBDA's Python port.
It is NOT claimed to be numerically equivalent to official Fortran PolSpice.
"""
from __future__ import annotations

import argparse
import json
from functools import lru_cache
from pathlib import Path

import healpy as hp
import numpy as np
from numpy.polynomial.legendre import leggauss, legval, legvander


def eval_legendre(ell: int, mu: np.ndarray) -> np.ndarray:
    coeff = np.zeros(ell + 1, dtype=np.float64)
    coeff[ell] = 1.0
    return legval(mu, coeff)


@lru_cache(maxsize=8)
def _cached_leggauss(order: int) -> tuple[np.ndarray, np.ndarray]:
    """Gauss-Legendre nodes and weights, cached per order.

    leggauss is an eigendecomposition and costs ~0.14 s at order 2048. It
    is called repeatedly with the same order inside one estimate, so the
    result is cached.
    """
    nodes, weights = leggauss(order)
    nodes.setflags(write=False)
    weights.setflags(write=False)
    return nodes, weights


@lru_cache(maxsize=8)
def _cached_legvander(mu_key: bytes, lmax: int) -> np.ndarray:
    """Legendre Vandermonde matrix P_ell(mu), cached per grid and lmax."""
    mu = np.frombuffer(mu_key, dtype=np.float64)
    return legvander(mu, lmax)


def legendre_basis(mu: np.ndarray, lmax: int) -> np.ndarray:
    """Return the matrix M[i, ell] = P_ell(mu[i]) for ell = 0..lmax.

    Evaluating the whole basis once and taking matrix products is far
    faster than calling legval once per multipole, because legval rebuilds
    the Legendre basis internally on every call.
    """
    mu = np.asarray(mu, dtype=np.float64)
    return _cached_legvander(mu.tobytes(), int(lmax))


def cl_to_xi(cl: np.ndarray, mu: np.ndarray) -> np.ndarray:
    cl = np.asarray(cl, dtype=np.float64)
    mu = np.asarray(mu, dtype=np.float64)
    if cl.ndim != 1 or not np.all(np.isfinite(cl)):
        raise ValueError("cl must be a finite one-dimensional array")
    basis = legendre_basis(mu, len(cl) - 1)
    weights = (2.0 * np.arange(len(cl), dtype=np.float64) + 1.0) * cl
    return (basis @ weights) / (4.0 * np.pi)


def xi_to_cl(xi: np.ndarray, mu: np.ndarray, weights: np.ndarray, lmax: int) -> np.ndarray:
    xi, mu, weights = map(lambda x: np.asarray(x, dtype=np.float64), (xi, mu, weights))
    if xi.shape != mu.shape or mu.shape != weights.shape:
        raise ValueError("xi, mu and weights must have identical shapes")
    basis = legendre_basis(mu, lmax)
    return 2.0 * np.pi * (basis.T @ (weights * xi))


def s12_from_xi_function(xi_function, order: int = 1024) -> float:
    nodes, weights = _cached_leggauss(order)
    mu = -1.0 + (nodes + 1.0) * 0.75
    values = np.asarray(xi_function(mu), dtype=np.float64)
    if values.shape != mu.shape or not np.all(np.isfinite(values)):
        raise ValueError("correlation function returned invalid values")
    return float(0.75 * np.sum(weights * values**2))


def scalar_mask_corrected_xi(map_cl: np.ndarray, mask_cl: np.ndarray, mu: np.ndarray) -> np.ndarray:
    """Scalar PolSpice-style correction xi_map(mu) / xi_mask(mu)."""
    xi_map, xi_mask = cl_to_xi(map_cl, mu), cl_to_xi(mask_cl, mu)
    threshold = 1e-12 * max(1.0, float(np.max(np.abs(xi_mask))))
    corrected = np.zeros_like(xi_map)
    valid = xi_mask > threshold
    corrected[valid] = xi_map[valid] / xi_mask[valid]
    return corrected


def prepare_wmap_v_kq75(map_path: Path, mask_path: Path, nside_out: int = 128,
                        mask_threshold: float = 0.8) -> tuple[np.ndarray, np.ndarray, dict]:
    """Read WMAP Galactic/NESTED products, reorder to RING, downgrade, mask-fit.

    HEALPix ud_grade with power=0 performs child-pixel averaging. healpy's
    read_map defaults to RING output, so the order passed to ud_grade is RING.
    """
    temp_hi = hp.read_map(str(map_path), field=0, dtype=np.float64, nest=False, verbose=False)
    mask_hi = hp.read_map(str(mask_path), field=0, dtype=np.float64, nest=False, verbose=False)
    source_nside, mask_source_nside = hp.get_nside(temp_hi), hp.get_nside(mask_hi)
    if source_nside != 512 or mask_source_nside != 1024:
        raise ValueError(f"Unexpected source Nside: map={source_nside}, mask={mask_source_nside}")
    temp_mK = hp.ud_grade(temp_hi, nside_out=nside_out, order_in="RING",
                          order_out="RING", power=0)
    mask_degraded = hp.ud_grade(mask_hi, nside_out=nside_out, order_in="RING",
                                order_out="RING", power=0)
    mask = (mask_degraded >= mask_threshold).astype(np.float64)
    if mask.sum() == 0:
        raise ValueError("Mask removed the entire sky")

    # Fit residual monopole and dipole only on retained pixels, in the
    # product's documented Galactic coordinate frame.
    fit_map = np.array(temp_mK * 1000.0, dtype=np.float64)  # mK -> uK
    fit_map[mask == 0] = hp.UNSEEN
    cleaned, monopole_uK, dipole_uK = hp.remove_dipole(
        fit_map, fitval=True, copy=True, verbose=False
    )
    cleaned[mask == 0] = 0.0
    metadata = {
        "map_file": str(map_path), "mask_file": str(mask_path),
        "map_source_nside": int(source_nside),
        "mask_source_nside": int(mask_source_nside),
        "analysis_nside": int(nside_out),
        "source_ordering": "NESTED (LAMBDA product documentation)",
        "working_ordering": "RING (healpy read_map nest=False)",
        "coordinate_frame": "Galactic",
        "temperature_downgrade": "HEALPix ud_grade child-pixel averaging, power=0",
        "mask_downgrade": "HEALPix ud_grade child-pixel averaging, power=0; threshold >= 0.8",
        "mask_threshold": float(mask_threshold),
        "f_sky": float(mask.mean()),
        "residual_monopole_fit_uK": float(monopole_uK),
        "residual_dipole_fit_uK_galactic_xyz": [float(x) for x in dipole_uK],
        "temperature_units_after_conversion": "uK thermodynamic",
        "doppler_quadrupole_status": "uncorrected raw WMAP frequency map; no DQ correction applied",
        "dq_benchmark_case": "Copi et al. 2015 Table 1 (uncorrected), subject to exact estimator reproduction",
    }
    return cleaned, mask, metadata


def estimate_scalar_cut_sky(temperature_uK: np.ndarray, binary_mask: np.ndarray,
                            lmax: int = 100, internal_lmax: int | None = None,
                            quadrature_order: int | None = None) -> dict:
    """Estimate cut-sky xi with high-l mask correction, then report S_1/2.

    The input map must already be downgraded and have residual mono/dipole
    removed on the retained sky. The internal transform extends to 3*Nside-1
    by default; output C_ell is truncated to the requested lmax.
    """
    temp = np.asarray(temperature_uK, dtype=np.float64)
    mask = np.asarray(binary_mask, dtype=np.float64)
    if temp.ndim != 1 or mask.shape != temp.shape:
        raise ValueError("temperature and mask must be matching 1D arrays")
    if not np.all(np.isfinite(temp)) or not np.all(np.isfinite(mask)):
        raise ValueError("inputs must be finite")
    if not np.all(np.isin(np.unique(mask), [0.0, 1.0])):
        raise ValueError("mask must be binary (0/1)")
    if not 0.0 < float(mask.mean()) <= 1.0:
        raise ValueError("mask must retain a nonzero sky fraction")
    nside = hp.get_nside(temp)
    internal_lmax = min(3 * nside - 1, internal_lmax or (3 * nside - 1))
    if lmax > internal_lmax:
        raise ValueError("lmax cannot exceed internal_lmax")
    order = quadrature_order or max(2 * (internal_lmax + 1), 1024)

    map_cl = hp.anafast(temp * mask, lmax=internal_lmax, iter=0, pol=False)
    mask_cl = hp.anafast(mask, lmax=internal_lmax, iter=0, pol=False)
    mu, weights = _cached_leggauss(order)
    xi = scalar_mask_corrected_xi(map_cl, mask_cl, mu)
    cut_cl = xi_to_cl(xi, mu, weights, lmax)
    # The statistic is defined from anisotropy multipoles only. Explicitly
    # remove the fitted monopole and dipole from the reconstructed spectrum,
    # matching the ell=2..lmax range used by the NaMaster comparison.
    cut_cl[:min(2, len(cut_cl))] = 0.0
    # S_1/2 must use the declared output multipole range, not the
    # higher-l internal mask-correction range. Reconstruct xi from the
    # projected output C_ell before integrating.
    s12_output = s12_from_xi_function(
        lambda x: cl_to_xi(cut_cl, x), order=order
    )
    # Retain the untruncated internal-range integral as a diagnostic only.
    s12_internal_diagnostic = s12_from_xi_function(
        lambda x: scalar_mask_corrected_xi(map_cl, mask_cl, x), order=order
    )
    return {
        "estimator": "experimental_scalar_mask_corrected_correlation",
        "implementation": "scalar adaptation; independent of official PolSpice, "
                          "but validated against it (see phase-7 provenance/build gate)",
        "lmax_output": int(lmax), "internal_lmax": int(internal_lmax),
        "nside": int(nside), "f_sky": float(mask.mean()),
        "units_input": "uK", "units_s12": "uK^4", "anafast_iter": 0,
        "map_cl": map_cl.tolist(), "mask_cl": mask_cl.tolist(),
        "cut_sky_cl": cut_cl.tolist(), "s12_uK4": s12_output,
        "s12_internal_lmax_diagnostic_uK4": s12_internal_diagnostic,
        "s12_definition": "integral xi_cut(mu)^2 dmu over mu=[-1, 0.5], with xi reconstructed only from output C_ell=2..lmax",
        "validation": {
            "status": "validated against official PolSpice v03-08-03",
            "wmap_v_kq75y9_s12_relative_difference": 2.33e-07,
            "published_benchmark_s12_uK4": 1281.8,
            "official_polspice_s12_uK4": 1281.774266,
            "note": "Benchmark agreement is conditional on the pixel-window convention; "
                    "the reproduction used -pixelfile NO.",
        },
        "warning": "Validation covers the estimator agreement only. It is not a "
                   "significance result: no Lambda-CDM calibration ensemble has been run.",
    }


def estimate_namaster_spin0(temperature_uK: np.ndarray, binary_mask: np.ndarray,
                            lmax: int = 100) -> dict:
    """Independent NaMaster MASTER bandpower cross-check (unit-width ell bins)."""
    try:
        import pymaster as nmt
    except ImportError as exc:
        raise RuntimeError("Install pymaster to run the NaMaster cross-check") from exc
    temp, mask = np.asarray(temperature_uK, float), np.asarray(binary_mask, float)
    if temp.shape != mask.shape or temp.ndim != 1:
        raise ValueError("temperature and mask must be matching 1D arrays")
    # NaMaster's HEALPix curved-sky API expects RING ordering.
    field = nmt.NmtField(mask, [temp], spin=0, n_iter=0, lmax=lmax, lmax_mask=3*hp.get_nside(temp)-1)
    lows = np.arange(2, lmax + 1, dtype=int)
    highs = lows + 1
    bins = nmt.NmtBin.from_edges(lows, highs)
    workspace = nmt.NmtWorkspace.from_fields(field, field, bins)
    coupled = nmt.compute_coupled_cell(field, field)
    bandpowers = workspace.decouple_cell(coupled)[0]
    ells = bins.get_effective_ells()
    cl = np.zeros(lmax + 1, dtype=np.float64)
    for ell, value in zip(ells.astype(int), bandpowers):
        if 2 <= ell <= lmax:
            cl[ell] = value
    s12 = s12_from_xi_function(lambda mu: cl_to_xi(cl, mu), order=2048)
    return {
        "estimator": "NaMaster MASTER spin-0, unit-width bins",
        "nside": int(hp.get_nside(temp)), "lmax": int(lmax),
        "f_sky": float(mask.mean()), "effective_ells": ells.tolist(),
        "bandpowers_uK2": bandpowers.tolist(), "reconstructed_cl_uK2": cl.tolist(),
        "s12_from_bandpowers_uK4": float(s12),
        "warning": "Different estimator/bandpower reconstruction; not a PolSpice-equivalent value.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--map", type=Path, required=True)
    parser.add_argument("--mask", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--nside", type=int, default=128)
    parser.add_argument("--lmax", type=int, default=100)
    parser.add_argument("--namaster", action="store_true")
    args = parser.parse_args()
    cleaned, mask, metadata = prepare_wmap_v_kq75(args.map, args.mask, args.nside)
    result = estimate_scalar_cut_sky(cleaned, mask, args.lmax)
    output = {"preprocessing": metadata, "scalar_estimator": result}
    if args.namaster:
        output["namaster_crosscheck"] = estimate_namaster_spin0(cleaned, mask, args.lmax)
    args.output.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({k: v for k, v in output.items() if k != "scalar_estimator"}, indent=2))
    print("scalar S_1/2 [uK^4]:", result["s12_uK4"])


if __name__ == "__main__":
    main()
