"""Tests that section 3.3 of the Phase 8 report matches the checked-in artifact.

Every numerical claim in the report's joint-statistics section must be
traceable to the machine-readable result JSON and re-derivable from it.
A report whose numbers drift from its artifact is worse than no report,
because it looks like evidence.

These tests parse the document and compare each quoted number against
`research/cmb-anomaly/calibration_results/joint_anomaly_statistics.json`.
"""
import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
REPORT = REPO / "research/cmb-anomaly/observational-evidence-phase-8-lambda-cdm-calibration.md"
ARTIFACT = (REPO / "research/cmb-anomaly/calibration_results"
            / "joint_anomaly_statistics.json")


@pytest.fixture(scope="module")
def report():
    return REPORT.read_text()


@pytest.fixture(scope="module")
def artifact():
    return json.loads(ARTIFACT.read_text())


def _numbers_in(text):
    """All the decimal numbers in a block of text."""
    return re.findall(r"-?\d+\.?\d*(?:[eE][-+]?\d+)?", text)


class TestArtifactIsPresent:
    def test_the_artifact_exists(self):
        assert ARTIFACT.exists()

    def test_the_artifact_has_the_required_fields(self, artifact):
        for field in ("observed", "ensemble_mean", "ensemble_sd",
                      "marginal_p_percent", "correlation_matrix",
                      "statistic_names", "all_measured_statistic_names",
                      "joint_p_percent", "joint_extreme_count",
                      "product_of_marginal_p_percent",
                      "mahalanobis_p_percent", "realizations", "seed",
                      "qo_alignment_excluded_reason"):
            assert field in artifact, field

    def test_the_qo_alignment_is_excluded_with_a_recorded_reason(self, artifact):
        assert "qo_alignment_deg" not in artifact["statistic_names"]
        assert "qo_alignment_deg" in artifact["all_measured_statistic_names"]
        assert len(artifact["qo_alignment_excluded_reason"]) > 100


class TestSection33MatchesTheArtifact:
    def _section(self, report):
        start = report.index("## 3.3 Joint treatment")
        end = report.index("## 4. Why the ensemble distribution")
        return report[start:end]

    def test_the_ensemble_size_is_quoted(self, report, artifact):
        section = self._section(report)
        assert f"{artifact['realizations']:,} Lambda-CDM realizations" in section

    def test_the_joint_p_value_is_quoted(self, report, artifact):
        section = self._section(report)
        assert f"{artifact['joint_p_percent']:.4f} %" in section

    def test_the_joint_extreme_count_is_quoted(self, report, artifact):
        section = self._section(report)
        assert f"{artifact['joint_extreme_count']} / {artifact['realizations']:,}" in section

    def test_the_mahalanobis_p_value_is_quoted(self, report, artifact):
        section = self._section(report)
        assert f"{artifact['mahalanobis_p_percent']:.2f} %" in section

    def test_the_product_of_marginals_is_quoted(self, report, artifact):
        section = self._section(report)
        assert f"{artifact['product_of_marginal_p_percent']:.6g} %" in section

    def test_the_correlation_matrix_is_quoted(self, report, artifact):
        section = self._section(report)
        names = artifact["statistic_names"]
        corr = artifact["correlation_matrix"]
        # The S_1/2 / low-l variance correlation is the one the text quotes.
        assert f"+{corr[0][1]:.3f}" in section, corr[0][1]
        assert names[0].startswith("s12")

    def test_the_observed_statistics_are_quoted(self, report, artifact):
        section = self._section(report)
        assert f"{artifact['observed']['s12_uK4']:.2f}" in section
        assert f"{artifact['observed']['low_l_variance_uK2']:.2f}" in section
        assert f"{artifact['observed']['qo_alignment_deg']:.2f}" in section

    def test_the_ensemble_means_are_quoted(self, report, artifact):
        section = self._section(report)
        for key in ("s12_uK4", "low_l_variance_uK2", "hemi_asymmetry",
                    "qo_alignment_deg"):
            assert f"{artifact['ensemble_mean'][key]:.2f}" in section, key

    def test_the_marginal_p_values_are_quoted(self, report, artifact):
        section = self._section(report)
        for key in artifact["statistic_names"]:
            value = artifact["marginal_p_percent"][key]
            # The two anomalous statistics are quoted to four decimals; the
            # non-anomalous one to two. Accept either rendering.
            assert (f"{value:.4f} %" in section or f"{value:.2f} %" in section), key


class TestTheStaleNumbersAreGone:
    """The report previously carried superseded numbers. They must not
    reappear as CURRENT results, because a reader who finds two different
    values for the same quantity cannot tell which is current.

    A superseded number may still appear where it is explicitly labelled
    as superseded or as the subject of a retrospective correction; what it
    must not do is stand unqualified as a live result.
    """

    def _section(self, report):
        start = report.index("## 3.3 Joint treatment")
        end = report.index("## 4. Why the ensemble distribution")
        return report[start:end]

    def test_the_old_300_realization_covariance_is_gone(self, report):
        assert "From 300 Lambda-CDM realizations" not in report

    def test_the_old_qo_alignment_of_135_degrees_is_gone(self, report):
        assert "135.5" not in report
        assert "135.51" not in report

    def test_the_old_mahalanobis_joint_p_is_not_presented_as_current(self, report):
        """4.65 % was the N=300 two-sided Mahalanobis value. It may be
        mentioned in the retrospective section 7.1 and in the sigma-error
        discussion, but it must not be the value presented in the
        instrument comparison table."""
        section = self._section(report)
        table = section[section.index("| Instrument | Joint p-value |"):
                        section.index("The two-sided joint p-value came out")]
        assert "4.65" not in table
        assert "3.20" in table

    def test_the_stale_0175_percent_status_is_labelled_superseded(self, report):
        """The old N=20000 result may appear only where it is explicitly
        marked as superseded."""
        assert "p = 0.175 %" in report        # it is in section 1
        line = next(l for l in report.splitlines() if "p = 0.175 %" in l)
        assert "superseded" in line.lower(), line

    def test_the_stale_017_percent_in_section_6_is_gone(self, report):
        assert "0.17 percent of the Lambda-CDM" not in report

    def test_the_header_carries_the_final_p_value(self, report):
        header = report[: report.index("## 1. Why this stage exists")]
        assert "0.0990 %" in header
        assert "10^6 realizations" in header


class TestTheSigmaConversions:
    """The sigma conversions quoted in the report must be the one-sided
    ones, which is the convention the one-sided joint test uses."""

    def test_the_sigma_values_match_the_artifact(self, report, artifact):
        from scipy.stats import norm

        section = report[
            report.index("## 3.3 Joint treatment"):
            report.index("## 4. Why the ensemble distribution")]

        prod_sigma = norm.isf(artifact["product_of_marginal_p_percent"] / 100.0)
        joint_sigma = norm.isf(artifact["joint_p_percent"] / 100.0)

        assert f"{prod_sigma:.2f} sigma" in section, prod_sigma
        assert f"{joint_sigma:.2f} sigma" in section, joint_sigma

    def test_the_one_sided_convention_is_declared(self, report):
        section = report[
            report.index("## 3.3 Joint treatment"):
            report.index("## 4. Why the ensemble distribution")]
        assert "one-sided convention" in section
        assert "Phi^{-1}(1 - p)" in section


class TestTheHonestFraming:
    def test_the_joint_result_does_not_claim_more_than_the_single_statistic(self, report):
        """The joint test must not be presented as strengthening the
        S_1/2 claim."""
        section = report[
            report.index("## 3.3 Joint treatment"):
            report.index("## 4. Why the ensemble distribution")]
        assert "adds nothing to the S_1/2 result" in section

    def test_the_product_of_p_values_is_labelled_invalid(self, report):
        section = report[
            report.index("## 3.3 Joint treatment"):
            report.index("## 4. Why the ensemble distribution")]
        assert "NOT a valid joint p-value" in section or \
               "the (invalid) product" in section

    def test_the_qo_exclusion_is_justified_in_the_document(self, report):
        section = report[
            report.index("## 3.3 Joint treatment"):
            report.index("## 4. Why the ensemble distribution")]
        assert "foreground-dominated" in section
        assert "71.4" in section
