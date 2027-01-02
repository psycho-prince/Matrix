"""Tests for merging sharded Lambda-CDM calibration artifacts.

Shards are independent draws from the same distribution, each with its own
seed. The combined result must be obtained by pooling raw counts, not by
averaging per-shard p-values. These tests pin that behaviour, and also pin
the guard that refuses to merge shards whose protocol fields disagree.
"""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
MODULE = REPO / "research/cmb-anomaly/merge_lcdm_calibration.py"

_spec = importlib.util.spec_from_file_location("merge_lcdm_calibration", MODULE)
assert _spec is not None and _spec.loader is not None
_mod = importlib.util.module_from_spec(_spec)
sys.modules["merge_lcdm_calibration"] = _mod
_spec.loader.exec_module(_mod)

merge = _mod.merge
GUARDED_FIELDS = _mod.GUARDED_FIELDS

#: A mutated value for each guarded field. Every one of them must make the
#: merger refuse the merge.
MUTATIONS = {
    "protocol": "other protocol",
    "nside": 64,
    "lmax": 200,
    "mask_threshold": 0.5,
    "f_sky": 0.5,
    "cosmology": "other cosmology",
    "cosmology_parameters": {"H0": 99.0},
    "tt_spectrum_validation": {"acoustic_peak_l": 2, "implied_rms_uK": 1.0},
    "estimator": "other estimator",
    "s12_definition": "other definition",
    "observed_s12_uK4": 9999.0,
}


def make_shard(tmp_path, name, *, realizations=100, count=0, mean=1000.0, std=100.0,
               shard_index=0, shard_count=2, **overrides):
    payload = {
        "protocol": "test protocol",
        "realizations": realizations,
        "nside": 128,
        "lmax": 100,
        "mask_threshold": 0.8,
        "f_sky": 0.6722462972005209,
        "seed": 20261213,
        "shard_seed": 20261213 + shard_index,
        "shard_index": shard_index,
        "shard_count": shard_count,
        "cosmology": "planck2015",
        "camb_version": "2.0.5",
        "tt_spectrum_validation": {"acoustic_peak_l": 220, "implied_rms_uK": 103.6},
        "cosmology_parameters": {"H0": 67.74},
        "estimator": "test estimator",
        "s12_definition": "test definition",
        "observed_s12_uK4": 1281.774266,
        "s12_statistics": {
            "mean_uK4": mean,
            "std_uK4": std,
            "min_uK4": 1.0,
            "max_uK4": 9.0,
            "percentiles_uK4": {"p1": 1.0, "p5": 2.0, "p25": 3.0, "p50": 4.0,
                                "p75": 5.0, "p95": 6.0, "p99": 7.0},
        },
        "p_value": {
            "definition": "x",
            "count_at_or_below_observed": count,
            "p": (1 + count) / (realizations + 1),
            "p_in_percent": 100.0 * (1 + count) / (realizations + 1),
            "binomial_sigma_p": 0.01,
            "binomial_sigma_p_in_percent": 1.0,
            "comparison": "paper 0.101 %",
        },
    }
    payload.update(overrides)
    path = tmp_path / name
    path.write_text(json.dumps(payload))
    return path


class TestMerge:
    def test_pooled_p_value_uses_raw_counts(self, tmp_path):
        a = make_shard(tmp_path, "a.json", realizations=100, count=5, shard_index=0)
        b = make_shard(tmp_path, "b.json", realizations=100, count=3, shard_index=1)
        merged = merge([a, b])
        # (1 + 5 + 3) / (100 + 100 + 1)
        assert merged["p_value"]["count_at_or_below_observed"] == 8
        assert merged["p_value"]["p"] == pytest.approx(9 / 201)
        assert merged["realizations"] == 200

    def test_pooling_is_not_averaging_p_values(self, tmp_path):
        a = make_shard(tmp_path, "a.json", realizations=100, count=5, shard_index=0)
        b = make_shard(tmp_path, "b.json", realizations=100, count=3, shard_index=1)
        merged = merge([a, b])
        mean_of_p = 0.5 * (6 / 101 + 4 / 101)
        assert merged["p_value"]["p"] != pytest.approx(mean_of_p)

    def test_pooled_mean_is_realization_weighted(self, tmp_path):
        a = make_shard(tmp_path, "a.json", realizations=100, count=0, mean=1000.0,
                       shard_index=0)
        b = make_shard(tmp_path, "b.json", realizations=300, count=0, mean=2000.0,
                       shard_index=1)
        merged = merge([a, b])
        assert merged["s12_statistics"]["mean_uK4"] == pytest.approx(
            (100 * 1000.0 + 300 * 2000.0) / 400
        )

    def test_single_shard_merges_to_its_own_p_value(self, tmp_path):
        a = make_shard(tmp_path, "a.json", realizations=100, count=5, shard_index=0)
        merged = merge([a])
        assert merged["realizations"] == 100
        assert merged["p_value"]["p"] == pytest.approx(6 / 101)

    def test_shard_metadata_is_preserved(self, tmp_path):
        a = make_shard(tmp_path, "a.json", shard_index=0, shard_count=2)
        b = make_shard(tmp_path, "b.json", shard_index=1, shard_count=2)
        merged = merge([a, b])
        assert merged["shard_count"] == 2
        assert [s["shard_index"] for s in merged["shards"]] == [0, 1]
        assert [s["shard_seed"] for s in merged["shards"]] == [20261213, 20261214]


class TestMergeGuards:
    @pytest.mark.parametrize("field", GUARDED_FIELDS)
    def test_disagreeing_field_is_rejected(self, tmp_path, field):
        a = make_shard(tmp_path, "a.json", shard_index=0)
        b = make_shard(tmp_path, "b.json", shard_index=1,
                       **{field: MUTATIONS[field]})
        with pytest.raises(ValueError, match="disagrees"):
            merge([a, b])

    def test_every_guarded_field_has_a_mutation(self):
        """The guard set and its coverage must not be able to drift apart."""
        assert set(GUARDED_FIELDS) == set(MUTATIONS)

    def test_no_artifacts_is_rejected(self):
        with pytest.raises(ValueError, match="no artifacts"):
            merge([])
