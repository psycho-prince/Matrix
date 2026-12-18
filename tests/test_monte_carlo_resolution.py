"""Tests that no p-value is presented as more precise than it is.

The Monte Carlo estimator used in this repository is
(1 + count) / (N + 1). Its floor is 1 / (N + 1). When the extreme count
is zero, the reported p-value IS the floor, and the number is a BOUND
(p <= floor), not a measurement.

Reporting it as "p = 0.0033 %" invites the reader to take it for a
measured value with the precision its digits imply. These tests pin the
distinction in both the artifact and the report.
"""
import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
ARTIFACT = (REPO / "research/cmb-anomaly/calibration_results"
            / "joint_anomaly_statistics.json")
REPORT = (REPO / "research/cmb-anomaly/observational-evidence-phase-8-lambda-cdm-calibration.md")


@pytest.fixture(scope="module")
def artifact():
    return json.loads(ARTIFACT.read_text())


@pytest.fixture(scope="module")
def report():
    return REPORT.read_text()


@pytest.fixture(scope="module")
def section(report):
    return report[report.index("## 3.3 Joint treatment"):
                  report.index("## 4. Why the ensemble distribution")]


class TestTheArtifactRecordsTheResolution:
    def test_the_resolution_block_exists(self, artifact):
        assert "monte_carlo_resolution" in artifact

    def test_the_floor_is_the_one_over_n_plus_one(self, artifact):
        res = artifact["monte_carlo_resolution"]
        expected = 100.0 / (artifact["realizations"] + 1.0)
        assert res["resolution_floor_percent"] == pytest.approx(expected, rel=1e-12)

    def test_the_estimator_is_named(self, artifact):
        assert artifact["monte_carlo_resolution"]["estimator"] == "(1 + count) / (N + 1)"

    def test_a_zero_count_is_flagged_as_at_the_floor(self, artifact):
        res = artifact["monte_carlo_resolution"]
        for name, at_floor in res["marginal_at_floor"].items():
            count = artifact["marginal_extreme_counts"][name]
            assert at_floor == (count == 0), name
        assert res["joint_p_is_at_floor"] == (artifact["joint_extreme_count"] == 0)

    def test_the_joint_bound_is_the_floor_when_at_the_floor(self, artifact):
        res = artifact["monte_carlo_resolution"]
        if res["joint_p_is_at_floor"]:
            assert res["joint_p_bound_percent"] == \
                pytest.approx(res["resolution_floor_percent"], rel=1e-12)

    def test_every_p_value_has_a_confidence_limit(self, artifact):
        res = artifact["monte_carlo_resolution"]
        for name in artifact["statistic_names"]:
            assert name in res["marginal_95pct_upper_percent"], name
            assert res["marginal_95pct_upper_percent"][name] > 0.0, name
        assert res["joint_p_95pct_upper_percent"] > 0.0

    def test_the_confidence_limit_exceeds_the_point_estimate(self, artifact):
        res = artifact["monte_carlo_resolution"]
        for name, upper in res["marginal_95pct_upper_percent"].items():
            assert upper >= artifact["marginal_p_percent"][name] - 1e-9, name


class TestTheReportStatesTheFloor:
    def test_the_floor_is_named(self, section):
        assert "resolution floor" in section.lower()
        assert "floor" in section

    def test_a_bound_is_written_as_an_inequality(self, section):
        """A p-value at the floor must be written as '<= ...', not as an
        equality."""
        artifact = json.loads(ARTIFACT.read_text())
        floor = artifact["monte_carlo_resolution"]["resolution_floor_percent"]
        # The bound must appear with the inequality somewhere.
        assert f"<= {floor:.4f} %" in section, floor
        # And the bare equality form must NOT be used for it.
        assert f"| {floor:.4f} % |" not in section

    def test_the_word_bound_is_used(self, section):
        assert "bound" in section.lower()

    def test_the_report_says_the_joint_p_is_not_a_measurement(self, section):
        assert "not a measurement" in section.lower()

    def test_the_s12_value_to_quote_is_the_measured_one(self, section):
        """The S_1/2 value that rests on 989 realizations is the one to
        quote, and it must be distinguished from the joint bound."""
        assert "0.0990 %" in section
        assert "989" in section

    def test_the_number_of_realizations_behind_s12_is_stated(self, section, artifact):
        count = artifact["marginal_extreme_counts"]["s12_uK4"]
        assert str(count) in section or f"{count:,}" in section


class TestNoUnqualifiedFloorValue:
    """The joint p-value must not appear as a bare measured value
    anywhere in the report."""

    def test_the_joint_p_is_never_bare(self, report, artifact):
        floor = artifact["monte_carlo_resolution"]["resolution_floor_percent"]
        bare = f"**{floor:.4f} %**"
        # Every occurrence must be part of a '<= ...' bound.
        for m in re.finditer(re.escape(bare), report):
            start = max(0, m.start() - 12)
            context = report[start:m.start()]
            assert "<=" in context, f"unqualified {bare} in: ...{report[m.start()-60:m.end()+20]}..."
