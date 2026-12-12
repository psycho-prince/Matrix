#!/usr/bin/env python3
"""Scalar-temperature PolSpice-style cut-sky correlation estimator.

This is an explicitly experimental scalar-T adaptation of the correlation /
mask-correction steps in NASA LAMBDA's Python PolSpice port. It is NOT the
official Fortran PolSpice executable and has not been shown numerically
equivalent to it. No observed WMAP result should be accepted until the
map-downgrade and DQ-product gates in the accompanying protocol are resolved.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import healpy as hp
import numpy as np
from numpy.polynomial.legendre import leggauss, legval


def cl_to_xi(cl: np.ndarray, mu: np.ndarray) -> np.ndarray:
    """Isotropic scalar correlation xi(mu) from C_ell, including ell=0,1."""
    cl = np.asarray(cl, dtype=np.float64)
    mu = np.asarray(mu, dtype=np.float64)
    if cl.ndim != 1 or not np.all(np.isfinite(cl)):
        raise ValueError("cl must be a finite one-dimensional array")
    ell = np.arange(cl.size, dtype=np.float64)
    out = np.zeros_like(mu)
    for l, value in enumerate(cl):
        out += (2.0 * l + 1.0) * value * eval_legendre(l, mu)
    return out / (4.0 * np.pi)


def eval_legendre(ell: int, mu: np.ndarray) -> np.ndarray:
    coeff = np.zeros(ell + 1, dtype=np.float64)
    coeff[ell] = 1.0
    return legval(mu, coeff)


def xi_to_cl(xi: np.ndarray, mu: np.ndarray, weights: np.ndarray,
             lmax: int) -> np.ndarray:
    """Recover C_ell = 2 pi integral xi(mu) P_ell(mu) dmu."""
    xi = np.asarray(xi, dtype=np.float64)
    mu = np.asarray(mu, dtype=np.float64)
    weights = np.asarray(weights, dtype=np.float64)
    if xi.shape != mu.shape or mu.shape != weights.shape:
        raise ValueError("xi, mu and weights must have identical shapes")
    result = np.empty(lmax + 1, dtype=np.float64)
    for ell in range(lmax + 1):
        result[ell] = 2.0 * np.pi * np.sum(
            weights * xi * eval_legendre(ell, mu)
        )
    return result


def s12_from_xi_function(xi_function, order: int = 512) -> float:
    """Integrate xi(mu)^2 over mu in [-1, 0.5] using Gauss-Legendre."""
    nodes, weights = leggauss(order)
    mu = -1.0 + (nodes + 1.0) * 0.75
    scaled_weights = weights * 0.75
    values = np.asarray(xi_function(mu), dtype=np.float64)
    if values.shape != mu.shape or not np.all(np.isfinite(values)):
        raise ValueError("correlation function returned invalid values")
    return float(np.sum(scaled_weights * values**2))


def scalar_mask_corrected_xi(map_cl: np.ndarray, mask_cl: np.ndarray,
                             mu: np.ndarray) -> np.ndarray:
    """Apply scalar PolSpice-style xi_map / xi_mask correction."""
    xi_map = cl_to_xi(map_cl, mu)
    xi_mask = cl_to_xi(mask_cl, mu)
    threshold = 1e-12 * max(1.0, float(np.max(np.abs(xi_mask))))
    corrected = np.zeros_like(xi_map)
    valid = np.abs(xi_mask) > threshold
    corrected[valid] = xi_map[valid] / xi_mask[valid]
    return corrected


def estimate_scalar_cut_sky(temperature_uK: np.ndarray, binary_mask: np.ndarray,
                            lmax: int = 100, quadrature_order: int = 512) -> dict:
    """Estimate scalar cut-sky xi and S_1/2 from a masked HEALPix map.

    Inputs must already share RING ordering and Nside. The temperature map
    must have residual monopole/dipole removed on retained pixels. Pixels
    outside the mask are zeroed here. Healpy anafast is run with iter=0.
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

    masked_temp = temp * mask
    map_cl = hp.anafast(masked_temp, lmax=lmax, iter=0, pol=False)
    mask_cl = hp.anafast(mask, lmax=lmax, iter=0, pol=False)

    # Full [-1,1] Gauss-Legendre grid for stable xi -> C_ell projection.
    mu, weights = leggauss(max(quadrature_order, 2 * (lmax + 1)))
    xi = scalar_mask_corrected_xi(map_cl, mask_cl, mu)
    cut_cl = xi_to_cl(xi, mu, weights, lmax)

    # Directly integrate the corrected correlation over the requested interval.
    s12 = s12_from_xi_function(
        lambda x: scalar_mask_corrected_xi(map_cl, mask_cl, x),
        order=quadrature_order,
    )
    return {
        "estimator": "experimental_scalar_mask_corrected_correlation",
        "implementation": "scalar adaptation; not official PolSpice",
        "lmax": int(lmax),
        "nside": int(hp.get_nside(temp)),
        "f_sky": float(mask.mean()),
        "units_input": "uK",
        "units_s12": "uK^4",
        "anafast_iter": 0,
        "map_cl": map_cl.tolist(),
        "mask_cl": mask_cl.tolist(),
        "cut_sky_cl": cut_cl.tolist(),
        "s12_uK4": s12,
        "s12_definition": "integral xi_cut(mu)^2 dmu over mu=[-1, 0.5]",
        "warning": "Not validated against official PolSpice or the published WMAP benchmark.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--map", type=Path, required=True)
    parser.add_argument("--mask", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--nside", type=int, default=128)
    parser.add_argument("--lmax", type=int, default=100)
    args = parser.parse_args()

    # This runner intentionally does not silently choose the map degradation
    # convention or DQ benchmark row. Those are separate scientific gates.
    raise SystemExit(
        "Observed-map execution is deliberately disabled until the exact "
        "WMAP downgrade convention and DQ-correction lineage are documented. "
        "Use the unit tests to validate the scalar mathematics first."
    )


if __name__ == "__main__":
    main()
