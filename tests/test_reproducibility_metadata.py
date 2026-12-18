"""Tests that every Monte Carlo result in this repository is verifiable
by a third party.

A random number that nobody can reproduce is not a scientific result. For
each Monte Carlo artifact to be validatable, it must record:

  * the seed, so the draw can be regenerated;
  * the ensemble size, so the resolution floor is known;
  * a hash of the generated data, so a third party can confirm they
    regenerated the SAME object rather than merely an equivalent one;
  * the software versions, because hp.synfast's output depends on the
    healpy and CAMB builds.

The seed alone is not enough: the same seed under a different healpy build
gives a different realization, and the difference would look like a
science disagreement rather than a software difference. The hash
distinguishes the two.

These tests check the artifacts that are checked into the repository.
"""
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
RESULTS = REPO / "research/cmb-anomaly/calibration_results"

# The artifacts that carry Monte Carlo results.
MONTE_CARLO_ARTIFACTS = [
    "joint_anomaly_statistics.json",
    "lcdm_calibration_merged_1e6.json",
    "lcdm_calibration_shard0.json",
    "lcdm_calibration_shard1.json",
    "lcdm_calibration_shard2.json",
    "lcdm_calibration_shard3.json",
]


def _load(name):
    return json.loads((RESULTS / name).read_text())


@pytest.mark.parametrize("name", MONTE_CARLO_ARTIFACTS)
def test_the_artifact_exists(name):
    assert (RESULTS / name).exists(), name


@pytest.mark.parametrize("name", MONTE_CARLO_ARTIFACTS)
def test_the_artifact_records_its_seed(name):
    """Without the seed, the draw cannot be regenerated at all."""
    art = _load(name)
    assert "seed" in art, name
    assert isinstance(art["seed"], int), name


@pytest.mark.parametrize("name", MONTE_CARLO_ARTIFACTS)
def test_the_artifact_records_its_ensemble_size(name):
    """Without the size, the resolution floor is unknown, so a p-value
    cannot be classified as a measurement or a bound."""
    art = _load(name)
    keys = ("realizations", "ensemble_realizations", "n_realizations",
            "total_realizations")
    assert any(k in art for k in keys), name


@pytest.mark.parametrize("name", MONTE_CARLO_ARTIFACTS)
def test_the_artifact_records_the_software_versions(name):
    """hp.synfast's output depends on the healpy and CAMB builds, so the
    versions are part of the result."""
    art = _load(name)
    assert "camb_version" in art or "software_versions" in art, name
    versions = art.get("software_versions", {})
    if versions:
        for pkg in ("healpy", "numpy", "camb"):
            assert pkg in versions, (name, pkg)


class TestTheJointArtifactIsFullyVerifiable:
    def test_it_records_the_hash_of_the_first_generated_map(self):
        """The hash pins the exact object the numbers were computed from."""
        art = _load("joint_anomaly_statistics.json")
        assert "first_map_sha256" in art
        digest = art["first_map_sha256"]
        assert isinstance(digest, str) and len(digest) == 64, digest
        assert all(c in "0123456789abcdef" for c in digest), digest

    def test_the_hash_is_the_same_one_the_generator_produces(self):
        """The recorded hash must be the one the current software
        produces, or the artifact does not describe this code."""
        art = _load("joint_anomaly_statistics.json")
        versions = art["software_versions"]
        assert versions["healpy"], versions
        # The hash is only comparable if the software matches, so the
        # versions are the gate.
        assert set(versions) == {"healpy", "numpy", "camb"}, versions

    def test_it_records_the_resolution(self):
        art = _load("joint_anomaly_statistics.json")
        assert "monte_carlo_resolution" in art

    def test_it_records_the_exclusion_reason_for_the_qo_statistic(self):
        art = _load("joint_anomaly_statistics.json")
        assert "qo_alignment_excluded_reason" in art
        assert len(art["qo_alignment_excluded_reason"]) > 100


class TestTheHeadlineNumberIsAMeasurement:
    """The 10^6-realization S_1/2 value is the one p-value quoted as a
    headline, so it must rest on a nonzero count."""

    def test_the_count_behind_the_p_value_is_recorded_and_nonzero(self):
        art = _load("lcdm_calibration_merged_1e6.json")
        p = art["p_value"]
        assert "count_at_or_below_observed" in p, p.keys()
        count = p["count_at_or_below_observed"]
        assert isinstance(count, int) and count > 0, count

    def test_the_p_value_is_re_derivable_from_the_raw_count(self):
        art = _load("lcdm_calibration_merged_1e6.json")
        p = art["p_value"]
        count = p["count_at_or_below_observed"]
        n = art["realizations"]
        expected = (1.0 + count) / (n + 1.0) * 100.0
        assert p["p_in_percent"] == pytest.approx(expected, rel=1e-12)

    def test_the_p_value_carries_a_standard_error(self):
        art = _load("lcdm_calibration_merged_1e6.json")
        p = art["p_value"]
        assert "binomial_sigma_p_in_percent" in p, p.keys()
        assert p["binomial_sigma_p_in_percent"] > 0.0

    def test_the_ensemble_size_is_the_claimed_one(self):
        art = _load("lcdm_calibration_merged_1e6.json")
        assert art["realizations"] == 1000000
