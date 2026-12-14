#!/usr/bin/env python3
"""Run paired scalar-adapter / official-PolSpice validation on synthetic and WMAP maps.

Both estimators receive the exact same preprocessed RING map and binary mask.
The map is cleaned once upstream; PolSpice subav/subdipole are therefore NO.
This script compares raw Cl, xi(theta), and S_1/2 (Cl restricted to ell=2..100).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import healpy as hp
import numpy as np
from numpy.polynomial.legendre import leggauss

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("scalar_spice", HERE / "scalar_spice.py")
SCALAR = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(SCALAR)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_inputs(map_values: np.ndarray, mask: np.ndarray, folder: Path) -> tuple[Path, Path]:
    folder.mkdir(parents=True, exist_ok=True)
    map_path, mask_path = folder / "temperature_ring.fits", folder / "binary_mask_ring.fits"
    hp.write_map(str(map_path), np.asarray(map_values, dtype=np.float64),
                 dtype=np.float64, nest=False, overwrite=True)
    hp.write_map(str(mask_path), np.asarray(mask, dtype=np.float64),
                 dtype=np.float64, nest=False, overwrite=True)
    return map_path, mask_path


def clean_once(map_values: np.ndarray, mask: np.ndarray) -> tuple[np.ndarray, dict]:
    values = np.asarray(map_values, dtype=np.float64).copy()
    fit = values.copy()
    fit[mask == 0] = hp.UNSEEN
    cleaned, mono, dipole = hp.remove_dipole(fit, fitval=True, copy=True, verbose=False)
    cleaned[mask == 0] = 0.0
    return cleaned, {
        "operation": "healpy.remove_dipole once on retained pixels; output reused by both estimators",
        "monopole_removed": float(mono),
        "dipole_removed_xyz": [float(x) for x in dipole],
    }


def load_numeric_table(path: Path, min_columns: int) -> np.ndarray:
    data = np.loadtxt(path, comments="#", ndmin=2)
    if data.ndim != 2 or data.shape[1] < min_columns or not np.all(np.isfinite(data)):
        raise ValueError(f"Unexpected numeric output format in {path}: shape={data.shape}")
    return data


def compare_case(name: str, map_values: np.ndarray, mask: np.ndarray,
                 spice: Path, output_root: Path, lmax: int = 100,
                 internal_lmax: int = 383) -> dict:
    nside = hp.get_nside(map_values)
    if hp.get_nside(mask) != nside:
        raise ValueError("Map and mask Nside differ")
    mask = (np.asarray(mask) >= 0.5).astype(np.float64)
    cleaned, cleaning = clean_once(map_values, mask)
    case_dir = output_root / name
    map_path, mask_path = write_inputs(cleaned, mask, case_dir)
    scalar = SCALAR.estimate_scalar_cut_sky(cleaned, mask, lmax=lmax,
                                             internal_lmax=internal_lmax)
    spice_dir = case_dir / "official_polspice"
    # Keep the runner's stdout/stderr attached to the Actions log so a
    # PolSpice runtime failure exposes its actual diagnostic.
    subprocess.run([
        sys.executable, str(HERE / "polspice_runner.py"),
        "--executable", str(spice), "--map", str(map_path),
        "--mask", str(mask_path), "--output-dir", str(spice_dir),
        "--nlmax", str(internal_lmax),
    ], check=True, text=True)

    cl_table = load_numeric_table(spice_dir / "polspice_cl.txt", 2)
    cor_table = load_numeric_table(spice_dir / "polspice_correlation.txt", 3)
    pol_ell = cl_table[:, 0].astype(int)
    pol_cl = cl_table[:, 1]
    valid = (pol_ell >= 2) & (pol_ell <= lmax)
    if valid.sum() < lmax - 1:
        raise ValueError(f"PolSpice Cl output does not cover ell=2..{lmax}")
    pol_cl_science = np.zeros(lmax + 1, dtype=np.float64)
    pol_cl_science[pol_ell[valid]] = pol_cl[valid]

    # S_1/2 is the integral of xi(mu)^2 over mu in [-1, 0.5], i.e. angular
    # separations above ~60 degrees. The Gauss-Legendre nodes must therefore
    # be mapped onto that interval, exactly as scalar_spice.s12_from_xi_function
    # does. Using the raw nodes over [-1, 1] with a 0.75 prefactor integrates
    # over the full sphere and inflates the result.
    mu_nodes, mu_weights = leggauss(2048)
    mu_s12 = -1.0 + (mu_nodes + 1.0) * 0.75
    xi_pol_from_cl = SCALAR.cl_to_xi(pol_cl_science, mu_s12)
    xi_scalar_from_cl = SCALAR.cl_to_xi(np.asarray(scalar["cut_sky_cl"]), mu_s12)
    s12_pol = float(0.75 * np.sum(mu_weights * xi_pol_from_cl**2))
    s12_scalar = float(scalar["s12_uK4"])

    # Compare the direct PolSpice correlation output against the scalar
    # mask-corrected correlation evaluated on the same angular grid.
    pol_mu = cor_table[:, 1]
    pol_xi = cor_table[:, 2]
    order = np.argsort(pol_mu)
    pol_mu, pol_xi = pol_mu[order], pol_xi[order]
    unique = np.concatenate(([True], np.diff(pol_mu) > 1e-12))
    pol_mu, pol_xi = pol_mu[unique], pol_xi[unique]
    mu_grid = np.linspace(-1.0, 1.0, 2001)
    xi_pol_direct = np.interp(mu_grid, pol_mu, pol_xi)
    scalar_map_cl = np.asarray(scalar["map_cl"])
    scalar_mask_cl = np.asarray(scalar["mask_cl"])
    xi_scalar_direct = SCALAR.scalar_mask_corrected_xi(
        scalar_map_cl, scalar_mask_cl, mu_grid
    )
    xi_valid = (mu_grid >= pol_mu.min()) & (mu_grid <= pol_mu.max())
    xi_delta = xi_pol_direct[xi_valid] - xi_scalar_direct[xi_valid]
    xi_scale = max(float(np.max(np.abs(xi_scalar_direct[xi_valid]))), 1e-30)

    cl_scalar = np.asarray(scalar["cut_sky_cl"])
    common_ell = np.arange(2, lmax + 1)
    cl_delta = pol_cl_science[common_ell] - cl_scalar[common_ell]
    cl_scale = max(float(np.max(np.abs(cl_scalar[common_ell]))), 1e-30)
    relative_s12 = (s12_pol - s12_scalar) / max(abs(s12_scalar), 1e-30)

    return {
        "case": name,
        "inputs": {
            "map": {"path": str(map_path), "sha256": sha256(map_path)},
            "mask": {"path": str(mask_path), "sha256": sha256(mask_path)},
            "nside": int(nside), "ordering": "RING",
            "f_sky": float(mask.mean()),
        },
        "preprocessing": cleaning,
        "settings": {
            "polspice_version": "must be confirmed from run manifest",
            "polspice_subav": "NO (preprocessed once identically upstream)",
            "polspice_subdipole": "NO (preprocessed once identically upstream)",
            "polarization": "NO", "apodizesigma": "NO", "thetamax": "NO",
            "beam_and_pixel_window_correction": "disabled",
            "polspice_nlmax": int(internal_lmax),
            "reported_s12_ell_range": [2, int(lmax)],
        },
        "scalar_s12_uK4": s12_scalar,
        "official_polspice_s12_uK4": s12_pol,
        "s12_absolute_difference_uK4": float(s12_pol - s12_scalar),
        "s12_relative_difference": float(relative_s12),
        "cl_comparison_ell_2_to_lmax": {
            "max_absolute_difference_uK2": float(np.max(np.abs(cl_delta))),
            "max_relative_to_scalar_peak": float(np.max(np.abs(cl_delta)) / cl_scale),
            "rmse_uK2": float(np.sqrt(np.mean(cl_delta**2))),
            "rows": [{"ell": int(ell), "scalar": float(cl_scalar[ell]),
                      "official_polspice": float(pol_cl_science[ell])}
                     for ell in common_ell],
        },
        "correlation_comparison": {
            "source": "direct PolSpice corfile vs scalar raw mask-corrected xi(mu)",
            "mu_range_compared": [float(mu_grid[xi_valid][0]), float(mu_grid[xi_valid][-1])],
            "max_absolute_difference_uK2": float(np.max(np.abs(xi_delta))),
            "max_relative_to_scalar_peak": float(np.max(np.abs(xi_delta)) / xi_scale),
            "rmse_uK2": float(np.sqrt(np.mean(xi_delta**2))),
            "note": "S_1/2 is independently recomputed from each estimator's Cl restricted to ell=2..100.",
        },
        "provenance": json.loads((spice_dir / "polspice_run_manifest.json").read_text()),
        "scientific_validation": "comparison produced; no equivalence threshold is imposed automatically",
    }


def make_synthetic(mask: np.ndarray, seed: int, lmax: int) -> tuple[np.ndarray, dict]:
    nside = hp.get_nside(mask)
    ell = np.arange(lmax + 1, dtype=np.float64)
    cl = np.zeros(lmax + 1, dtype=np.float64)
    cl[2:] = 1.0e3 / (ell[2:] * (ell[2:] + 1.0))
    np.random.seed(seed)
    sky = hp.synfast(cl, nside=nside, lmax=lmax, mmax=lmax, pol=False,
                     pixwin=False, fwhm=0.0, new=True, verbose=False)
    return sky, {
        "generator": "healpy.synfast",
        "seed": int(seed),
        "input_cl_definition": "C_ell=1000/[ell(ell+1)] for ell>=2; C_0=C_1=0",
        "lmax": int(lmax), "nside": int(nside),
        "map_sha256_array": hashlib.sha256(np.asarray(sky, dtype="<f8").tobytes()).hexdigest(),
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--executable", type=Path, required=True)
    p.add_argument("--wmap-map", type=Path, required=True)
    p.add_argument("--wmap-mask", type=Path, required=True)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--seed", type=int, default=20261213)
    p.add_argument("--lmax", type=int, default=100)
    p.add_argument("--internal-lmax", type=int, default=383)
    args = p.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    wmap_temp, wmap_mask, wmap_meta = SCALAR.prepare_wmap_v_kq75(
        args.wmap_map, args.wmap_mask, nside_out=128, mask_threshold=0.8
    )
    synth_mask = wmap_mask.copy()
    synth_map, synth_meta = make_synthetic(synth_mask, args.seed, args.internal_lmax)
    results = {
        "protocol": "paired estimators; same preprocessed RING map and binary mask per case",
        "release_target": "official PolSpice v03-08-03",
        "synthetic_generation": synth_meta,
        "wmap_preprocessing": wmap_meta,
        "published_benchmark": {
            "source": "Copi et al. (2015), Table 1, WMAP V 9yr + KQ75y9",
            "s12_uK4": 1281.8,
            "case": "uncorrected Doppler quadrupole",
        },
        "results": [
            compare_case("synthetic", synth_map, synth_mask, args.executable,
                         args.output_dir, args.lmax, args.internal_lmax),
            compare_case("wmap_v_kq75y9", wmap_temp, wmap_mask, args.executable,
                         args.output_dir, args.lmax, args.internal_lmax),
        ],
    }
    wmap_result = results["results"][1]
    results["wmap_benchmark_comparison"] = {
        "official_polspice_s12_uK4": wmap_result["official_polspice_s12_uK4"],
        "published_s12_uK4": 1281.8,
        "absolute_difference_uK4": wmap_result["official_polspice_s12_uK4"] - 1281.8,
        "relative_difference": (wmap_result["official_polspice_s12_uK4"] - 1281.8) / 1281.8,
        "warning": "Benchmark comparison is descriptive; it is not a tuning target or validation pass by itself.",
    }
    out = args.output_dir / "official_polspice_validation_report.json"
    out.write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps({
        "report": str(out),
        "synthetic": {k: results["results"][0][k] for k in
                      ("scalar_s12_uK4", "official_polspice_s12_uK4", "s12_relative_difference")},
        "wmap": {k: wmap_result[k] for k in
                 ("scalar_s12_uK4", "official_polspice_s12_uK4", "s12_relative_difference")},
        "benchmark": results["wmap_benchmark_comparison"],
    }, indent=2))


if __name__ == "__main__":
    main()
