#!/usr/bin/env python3
"""Metadata and mask validation only; deliberately does not measure CMB anomalies."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import healpy as hp
import numpy as np
from astropy.io import fits

ROOT = Path("data/cmb/wmap_dr5")
MAP = ROOT / "wmap_band_imap_r9_9yr_V_v5.fits"
MASK = ROOT / "wmap_temperature_kq75_analysis_mask_r10_9yr_v5.fits"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def fits_summary(path: Path) -> dict:
    with fits.open(path, memmap=True) as hdus:
        result = {"file": str(path), "bytes": path.stat().st_size, "sha256": sha256(path), "hdus": []}
        for index, hdu in enumerate(hdus):
            header = hdu.header
            item = {
                "index": index,
                "type": type(hdu).__name__,
                "data_shape": None if hdu.data is None else list(hdu.data.shape),
                "header": {
                    key: header[key]
                    for key in ("XTENSION", "NSIDE", "ORDERING", "INDXSCHM", "OBJECT", "BUNIT", "TUNIT1", "COORDSYS", "FREQ", "BEAM")
                    if key in header
                },
            }
            if isinstance(hdu, fits.BinTableHDU) and hdu.columns is not None:
                item["columns"] = [
                    {"name": column.name, "format": column.format, "unit": column.unit, "dim": column.dim}
                    for column in hdu.columns
                ]
            # Preserve provenance clues, including any explicit DQ-processing notes.
            item["history"] = [str(x) for x in header.get("HISTORY", [])]
            item["comment"] = [str(x) for x in header.get("COMMENT", [])]
            result["hdus"].append(item)
        return result


def main() -> None:
    for path in (MAP, MASK):
        if not path.is_file() or path.stat().st_size == 0:
            raise SystemExit(f"Missing or empty required file: {path}")

    map_info = fits_summary(MAP)
    mask_info = fits_summary(MASK)

    # Read HEALPix maps in their native ordering; report rather than assume metadata.
    temp = hp.read_map(str(MAP), field=0, dtype=np.float64, verbose=False)
    mask = hp.read_map(str(MASK), field=0, dtype=np.float64, verbose=False)

    map_nside = hp.get_nside(temp)
    mask_nside = hp.get_nside(mask)
    map_valid = np.isfinite(temp) & (temp != hp.UNSEEN)
    mask_finite = np.isfinite(mask)
    unique_mask = np.unique(mask[mask_finite])
    raw_keep = mask_finite & (mask > 0.5)

    # Reproduce the paper-described mask degradation and 0.8 threshold only.
    # This is mask QA, not an anomaly statistic.
    degraded_mask = hp.ud_grade(mask, nside_out=128, order_in="RING", order_out="RING", power=0)
    analysis_mask = np.isfinite(degraded_mask) & (degraded_mask >= 0.8)
    report = {
        "scope": "FITS metadata and mask QA only; no CMB anomaly measurement",
        "map": map_info,
        "mask": mask_info,
        "healpix": {
            "map_nside": int(map_nside),
            "map_npix": int(temp.size),
            "map_valid_pixels": int(map_valid.sum()),
            "map_valid_fraction": float(map_valid.mean()),
            "mask_nside": int(mask_nside),
            "mask_npix": int(mask.size),
            "mask_unique_values_sample": [float(x) for x in unique_mask[:32]],
            "mask_unique_value_count": int(unique_mask.size),
            "mask_raw_keep_fraction_gt_0_5": float(raw_keep.mean()),
            "mask_degraded_nside": 128,
            "mask_degraded_threshold": 0.8,
            "mask_degraded_keep_fraction": float(analysis_mask.mean()),
        },
        "warnings": [
            "Confirm map/mask coordinate frame and ordering from the FITS headers before analysis.",
            "The script reports the paper-described mask downgrade and threshold; it does not compute S_1/2.",
            "Map downgrade and residual monopole/dipole subtraction are intentionally deferred until the exact paper conventions are independently checked."
        ],
    }
    out = ROOT / "fits_mask_validation.json"
    out.write_text(json.dumps(report, indent=2, default=str) + "\n")
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
