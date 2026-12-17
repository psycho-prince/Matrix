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
from scipy.stats import norm

REPO = Path(__file__).resolve().parents[1]
REPORT = REPO / "research/cmb-anomaly/observational-evidence-phase-8-lambda-cdm-calibration.md"
ARTIFACT = (REPO / "research/cmb-anomaly/calibration_results"
            / "joint_anomaly_statistics.json")

SECTION_START = "## 3.3 Joint treatment"
SECTION_END = "## 4. Why the ensemble distribution"


@pytest.fixture(scope="module")
def report():
    return REPORT.read_text()


@pytest.fixture(scope="module")
def artifact():
    return json.loads(ARTIFACT.read_text())


@pytest.fixture(scope="module")
def section(report):
    """Section 3.3 of the report."""
    return report[report.index(SECTION_START):report.index(SECTION_END)]


def one_sided_sigma(p_percent):
    """The sigma of a one-sided tail probability.

    The joint test is one-sided by construction -- every statistic has a
    pre-specified anomalous direction -- so this is the conversion the
    report uses.
    """
    return norm.isf(p_percent / 100.0)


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
    """Each entry is (label, the literal text the report must contain)."""

    @pytest.fixture(scope="class")
    @classmethod
    def claims(cls, artifact):
        a = artifact
        observed, mean = a["observed"], a["ensemble_mean"]
        return {
            "ensemble size": f"{a['realizations']:,} Lambda-CDM realizations",
            "joint p-value": f"{a['joint_p_percent']:.4f} %",
            "joint extreme count": f"{a['joint_extreme_count']} / {a['realizations']:,}",
            "Mahalanobis p-value": f"{a['mahalanobis_p_percent']:.2f} %",
            "product of marginal p-values": f"{a['product_of_marginal_p_percent']:.6g} %",
            "S_1/2 observed": f"{observed['s12_uK4']:.2f}",
            "low-l variance observed": f"{observed['low_l_variance_uK2']:.2f}",
            "QO alignment observed": f"{observed['qo_alignment_deg']:.2f}",
            "S_1/2 ensemble mean": f"{mean['s12_uK4']:.2f}",
            "QO alignment ensemble mean": f"{mean['qo_alignment_deg']:.2f}",
            "S_1/2 / low-l correlation": f"+{a['correlation_matrix'][0][1]:.3f}",
            "product's one-sided sigma": f"{one_sided_sigma(a['product_of_marginal_p_percent']):.2f} sigma",
            "joint's one-sided sigma": f"{one_sided_sigma(a['joint_p_percent']):.2f} sigma",
        }

    @pytest.mark.parametrize("label", [
        "ensemble size", "joint p-value", "joint extreme count",
        "Mahalanobis p-value", "product of marginal p-values",
        "S_1/2 observed", "low-l variance observed", "QO alignment observed",
        "S_1/2 ensemble mean", "QO alignment ensemble mean",
        "S_1/2 / low-l correlation", "product's one-sided sigma",
        "joint's one-sided sigma",
    ])
    def test_the_report_quotes_the_artifact(self, section, claims, label):
        assert claims[label] in section, f"{label}: {claims[label]!r}"

    def test_the_marginal_p_values_are_quoted(self, section, artifact):
        for key, value in artifact["marginal_p_percent"].items():
            # The two anomalous statistics are quoted to four decimals; the
            # non-anomalous one to two. Accept either rendering.
            assert (f"{value:.4f} %" in section or f"{value:.2f} %" in section), key

    def test_the_one_sided_convention_is_declared(self, section):
        assert "one-sided convention" in section
        assert "Phi^{-1}(1 - p)" in section

    def test_the_qo_exclusion_is_justified_in_the_document(self, section):
        assert "foreground-dominated" in section
        assert "71.4" in section


class TestTheStaleNumbersAreGone:
    """The report previously carried superseded numbers. They must not
    reappear as CURRENT results, because a reader who finds two different
    values for the same quantity cannot tell which is current.

    A superseded number may still appear where it is explicitly labelled
    as superseded or as the subject of a retrospective correction; what it
    must not do is stand unqualified as a live result.
    """

    def test_the_old_300_realization_covariance_is_gone(self, report):
        assert "From 300 Lambda-CDM realizations" not in report

    def test_the_old_qo_alignment_of_135_degrees_is_gone(self, report):
        assert "135.5" not in report
        assert "135.51" not in report

    def test_the_old_mahalanobis_joint_p_is_not_presented_as_current(self, section):
        """4.65 % was the N=300 two-sided Mahalanobis value. It may be
        mentioned in the retrospective section 7.1 and in the sigma-error
        discussion, but it must not be the value presented in the
        instrument comparison table."""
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


class TestTheHonestFraming:
    def test_the_joint_result_does_not_claim_more_than_the_single_statistic(self, section):
        """The joint test must not be presented as strengthening the
        S_1/2 claim."""
        assert "adds nothing to the S_1/2 result" in section

    def test_the_product_of_p_values_is_labelled_invalid(self, section):
        assert "NOT a valid joint p-value" in section or \
               "the (invalid) product" in section
