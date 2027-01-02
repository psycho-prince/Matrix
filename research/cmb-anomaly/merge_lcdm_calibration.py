#!/usr/bin/env python3
"""Merge sharded Lambda-CDM calibration artifacts into one pooled result.

Each shard is an independent draw from the same distribution, produced with
its own seed. The correct way to combine them is to pool the raw counts of
realizations at or below the observed statistic, not to average the per-shard
p-values: averaging p-values weights every shard equally regardless of how
many realizations it contains and is biased when the tail counts are small.

The pooled standard deviation is combined in quadrature, which is valid for
independent samples.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


#: Fields that must be identical across shards for a merge to be meaningful.
#: Exported so the test module can be parametrized over exactly this set and
#: the guard and its coverage cannot drift apart.
GUARDED_FIELDS = (
    "protocol",
    "nside",
    "lmax",
    "mask_threshold",
    "f_sky",
    "cosmology",
    "cosmology_parameters",
    "tt_spectrum_validation",
    "estimator",
    "s12_definition",
    "observed_s12_uK4",
)


def _percentile(sorted_values: list[float], q: float) -> float:
    """Linear-interpolation percentile, matching numpy's default method."""
    if not sorted_values:
        raise ValueError("no values")
    if len(sorted_values) == 1:
        return sorted_values[0]
    pos = (len(sorted_values) - 1) * q / 100.0
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return sorted_values[int(pos)]
    frac = pos - lo
    return sorted_values[lo] * (1.0 - frac) + sorted_values[hi] * frac


def merge(artifacts: list[Path], observed: float | None = None) -> dict:
    shards = []
    for path in artifacts:
        payload = json.loads(path.read_text())
        shards.append((path, payload))

    if not shards:
        raise ValueError("no artifacts given")

    # Protocol fields must agree across shards, otherwise pooling is meaningless.
    reference_path, reference = shards[0]
    for path, payload in shards[1:]:
        for key in GUARDED_FIELDS:
            if payload.get(key) != reference.get(key):
                raise ValueError(
                    f"shard {path.name} disagrees with {reference_path.name} on "
                    f"{key!r}: {payload.get(key)!r} != {reference.get(key)!r}"
                )

    if observed is None:
        observed = reference["observed_s12_uK4"]

    total_n = sum(p["realizations"] for _, p in shards)
    total_count = sum(p["p_value"]["count_at_or_below_observed"] for _, p in shards)

    # Pooled mean and variance from the per-shard moments.
    mean = sum(p["s12_statistics"]["mean_uK4"] * p["realizations"] for _, p in shards) / total_n
    var_num = 0.0
    for _, p in shards:
        n = p["realizations"]
        m = p["s12_statistics"]["mean_uK4"]
        var_num += (n - 1) * p["s12_statistics"]["std_uK4"] ** 2 + n * (m - mean) ** 2
    std = math.sqrt(var_num / (total_n - 1)) if total_n > 1 else 0.0

    p_value = (1 + total_count) / (total_n + 1)
    sigma_p = math.sqrt(p_value * (1.0 - p_value) / (total_n + 1))

    return {
        "protocol": reference["protocol"],
        "realizations": total_n,
        "nside": reference["nside"],
        "lmax": reference["lmax"],
        "mask_threshold": reference["mask_threshold"],
        "f_sky": reference["f_sky"],
        "seed": reference["seed"],
        "shard_count": len(shards),
        "shards": [
            {
                "file": path.name,
                "shard_index": p.get("shard_index", 0),
                "shard_seed": p.get("shard_seed", p.get("seed")),
                "realizations": p["realizations"],
                "count_at_or_below_observed": p["p_value"]["count_at_or_below_observed"],
                "p": p["p_value"]["p"],
                "mean_uK4": p["s12_statistics"]["mean_uK4"],
                "median_uK4": p["s12_statistics"]["percentiles_uK4"]["p50"],
            }
            for path, p in shards
        ],
        "cosmology": reference["cosmology"],
        "camb_version": reference["camb_version"],
        "tt_spectrum_validation": reference["tt_spectrum_validation"],
        "cosmology_parameters": reference["cosmology_parameters"],
        "estimator": reference["estimator"],
        "s12_definition": reference["s12_definition"],
        "observed_s12_uK4": observed,
        "s12_statistics": {
            "mean_uK4": mean,
            "std_uK4": std,
            "min_uK4": min(p["s12_statistics"]["min_uK4"] for _, p in shards),
            "max_uK4": max(p["s12_statistics"]["max_uK4"] for _, p in shards),
            "note": "min/max and percentiles are over shard extrema and shard "
                    "medians; per-realization values are not retained in the "
                    "artifacts, so exact pooled percentiles are unavailable",
            "shard_medians_uK4": [p["s12_statistics"]["percentiles_uK4"]["p50"] for _, p in shards],
        },
        "p_value": {
            "definition": "(1 + #{realizations with S_1/2 <= observed}) / (N + 1), "
                          "pooled over shards by summing raw counts",
            "count_at_or_below_observed": total_count,
            "p": p_value,
            "p_in_percent": p_value * 100.0,
            "binomial_sigma_p": sigma_p,
            "binomial_sigma_p_in_percent": sigma_p * 100.0,
            "comparison": reference["p_value"]["comparison"],
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", nargs="+", type=Path,
                        help="shard calibration JSON files to merge")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--observed-s12", type=float, default=None)
    args = parser.parse_args()

    merged = merge(args.artifacts, args.observed_s12)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(merged, indent=2) + "\n")

    p = merged["p_value"]
    stats = merged["s12_statistics"]
    print(f"shards merged     : {merged['shard_count']}")
    print(f"total realizations: {merged['realizations']}")
    print(f"count <= observed : {p['count_at_or_below_observed']}")
    print(f"p                 : {p['p']:.6g}  ({p['p_in_percent']:.4f} %)")
    print(f"binomial sigma(p) : {p['binomial_sigma_p']:.3g}")
    print(f"pooled mean S_1/2 : {stats['mean_uK4']:.1f} uK^4")
    print(f"pooled std        : {stats['std_uK4']:.1f} uK^4")
    print(f"paper (Table 1)   : 0.101 %")


if __name__ == "__main__":
    main()
