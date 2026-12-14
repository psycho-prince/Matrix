#!/usr/bin/env python3
"""Reproducible driver for an installed official PolSpice v03-08-03 binary.

Inputs must already be preprocessed identically for both estimators. In
particular, residual monopole/dipole subtraction is performed upstream once;
PolSpice is told not to repeat it. Outputs are documented plain-text Cl/cor
files so the validation script can inspect the actual numerical products.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_parameters(map_path: Path, mask_path: Path, output_dir: Path,
                     nlmax: int = 383) -> dict[str, str]:
    return {
        "mapfile": str(map_path.resolve()),
        "maskfile": str(mask_path.resolve()),
        "polarization": "NO",
        "subav": "NO",
        "subdipole": "NO",
        "nlmax": str(nlmax),
        "apodizesigma": "NO",
        "thetamax": "NO",
        "clfile": str((output_dir / "polspice_cl.txt").resolve()),
        "corfile": str((output_dir / "polspice_correlation.txt").resolve()),
        "fits_out": "NO",
        "dry": "NO",
        "overwrite": "YES",
    }


def run_polspice(executable: Path, map_path: Path, mask_path: Path,
                 output_dir: Path, nlmax: int = 383) -> dict:
    executable = executable.resolve()
    map_path, mask_path = map_path.resolve(), mask_path.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise ValueError(f"PolSpice executable is missing or not executable: {executable}")
    for path in (map_path, mask_path):
        if not path.is_file():
            raise ValueError(f"Input file does not exist: {path}")

    params = build_parameters(map_path, mask_path, output_dir, nlmax)
    option_file = output_dir / "polspice_options.txt"
    option_file.write_text("".join(f"{key} = {value}\n" for key, value in sorted(params.items())))
    # The official v03-08-03 release documents -about (not -version)
    # as its release-identification flag.
    version_result = subprocess.run([str(executable), "-about"],
                                    text=True, capture_output=True)
    if version_result.returncode != 0:
        raise RuntimeError(
            "PolSpice -about failed "
            f"(exit {version_result.returncode}): "
            f"{version_result.stdout}\n{version_result.stderr}"
        )
    version = (version_result.stdout + "\n" + version_result.stderr).strip()
    command = [str(executable), "-optinfile", str(option_file.resolve())]
    completed = subprocess.run(command, cwd=output_dir,
                               text=True, capture_output=True)
    if completed.returncode != 0:
        raise RuntimeError(
            "PolSpice execution failed "
            f"(exit {completed.returncode}).\n"
            f"stdout:\n{completed.stdout}\n"
            f"stderr:\n{completed.stderr}\n"
            f"parameter file: {option_file}"
        )
    # PolSpice reports a missing HEALPIX data directory with a bare Fortran
    # STOP, which exits with status 0 while writing no output files. Detect
    # that silent abort explicitly instead of failing later on a missing file.
    combined_output = completed.stdout + completed.stderr
    if "Failed to find Healpix directory" in combined_output:
        raise RuntimeError(
            "PolSpice aborted before analysis: HEALPIXDATA is not set or does "
            "not exist. Set HEALPIXDATA to a readable directory.\n"
            f"stdout:\n{completed.stdout}\n"
            f"stderr:\n{completed.stderr}"
        )
    cl_file = output_dir / "polspice_cl.txt"
    cor_file = output_dir / "polspice_correlation.txt"
    if not cl_file.is_file() or not cor_file.is_file():
        raise RuntimeError("PolSpice completed without both documented Cl/correlation outputs")
    manifest = {
        "software": "official PolSpice executable (external)",
        "version_output": version,
        "executable": str(executable),
        "executable_sha256": sha256(executable),
        "inputs": {
            "map": {"path": str(map_path), "sha256": sha256(map_path)},
            "mask": {"path": str(mask_path), "sha256": sha256(mask_path)},
        },
        "parameters": params,
        "command": command,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "outputs": {
            "cl": {"path": str(cl_file), "sha256": sha256(cl_file)},
            "correlation": {"path": str(cor_file), "sha256": sha256(cor_file)},
        },
        "status": "completed; compare numerical products separately",
    }
    (output_dir / "polspice_run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--map", type=Path, required=True)
    parser.add_argument("--mask", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--nlmax", type=int, default=383)
    args = parser.parse_args()
    print(json.dumps(run_polspice(args.executable, args.map, args.mask,
                                  args.output_dir, args.nlmax), indent=2))


if __name__ == "__main__":
    main()
