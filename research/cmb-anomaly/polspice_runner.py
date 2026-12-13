#!/usr/bin/env python3
"""Reproducible, temperature-only driver for an installed official PolSpice binary.

This driver deliberately avoids the legacy zonca/python_spice wrapper. It writes
an explicit PolSpice option file, runs the external executable in an isolated
output directory, and records input/output hashes and the exact configuration.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_parameters(map_path: Path, mask_path: Path, output_dir: Path,
                     nlmax: int = 383) -> dict[str, str]:
    """Return explicit matched scalar-T settings; no wrapper defaults."""
    return {
        "mapfile": str(map_path.resolve()),
        "maskfile": str(mask_path.resolve()),
        "maskfile2": "NO",
        "mapfile2": "NO",
        "polarization": "NO",
        "subav": "YES",
        "subdipole": "YES",
        "nlmax": str(nlmax),
        "apodizesigma": "NO",
        "apodizetype": "NO",
        "thetamax": "NO",
        "beam": "NO",
        "beam2": "NO",
        "pixelfile": "NO",
        "dry": "NO",
        "fits_out": "YES",
        "clfile": str((output_dir / "polspice_cl.fits").resolve()),
        "corfile": str((output_dir / "polspice_correlation.fits").resolve()),
        "overwrite": "YES",
        "verbosity": "1",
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
    version = subprocess.run([str(executable), "-version"], check=True,
                              text=True, capture_output=True).stdout
    command = [str(executable), "-optinfile", str(option_file)]
    completed = subprocess.run(command, cwd=output_dir, check=True,
                                text=True, capture_output=True)
    cl_file = output_dir / "polspice_cl.fits"
    cor_file = output_dir / "polspice_correlation.fits"
    if not cl_file.is_file() or not cor_file.is_file():
        raise RuntimeError("PolSpice exited successfully but expected Cl/correlation outputs are missing")
    manifest = {
        "software": "official PolSpice executable (external)",
        "executable": str(executable),
        "version_stdout": version.strip(),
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
        "status": "completed; scientific comparison not performed by this driver",
    }
    (output_dir / "polspice_run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path, default=Path(shutil.which("spice") or "spice"))
    parser.add_argument("--map", type=Path, required=True)
    parser.add_argument("--mask", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--nlmax", type=int, default=383)
    args = parser.parse_args()
    result = run_polspice(args.executable, args.map, args.mask, args.output_dir, args.nlmax)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
