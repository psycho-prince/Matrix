"""Tests for the consolidated study report module.

The consolidated report merges the pilot and confirmatory analyses into
one document. It is the artefact a reader is most likely to see, so its
numbers must be checked against the source aggregates rather than trusted.

These tests use the real on-disk aggregates when present and skip the
content assertions when they are not (the module must remain importable
and its rendering must never crash on missing inputs).
"""

import re

import pytest

from gal_qwen.experiments.v4_corrected.report_consolidated import (
    ARM_LABELS,
    _load,
    render,
)

REPORTS = "gal_qwen/experiments/v4_corrected/reports"


def _aggregates_present() -> bool:
    try:
        _load("pilot_10_seed_aggregate.json")
        _load("confirmatory_30_seed_aggregate.json")
    except SystemExit:
        return False
    return True


needs_aggregates = pytest.mark.skipif(
    not _aggregates_present(),
    reason="pilot/confirmatory aggregates not present on disk",
)


@pytest.fixture(scope="module")
def report() -> str:
    return render()


# ------------------------------------------------------------------ shape

def test_render_returns_non_empty_markdown(report):
    assert len(report) > 10_000
    assert report.startswith("# GAL Protocol 2.2 Corrected")


def test_render_is_deterministic_apart_from_the_timestamp(report):
    """Only the generation timestamp may differ between two renders."""
    a = render().splitlines()
    b = render().splitlines()
    assert len(a) == len(b)
    differing = [
        (x, y)
        for x, y in zip(a, b)
        if x != y and not x.startswith("**Generated:**")
    ]
    assert not differing, differing[:3]


def test_report_has_every_required_section(report):
    for heading in (
        "## 1. Executive summary",
        "## 2. What was and was not tested",
        "## 3. Protocol and design",
        "## 4. Execution",
        "## 5. Results",
        "## 6. Robustness and consistency",
        "## 7. Limitations",
        "## 8. Conclusion",
        "## 9. Reproducibility",
    ):
        assert heading in report, heading


def test_report_states_the_total_scope(report):
    assert "1,200" in report
    assert "40 independent seeds" in report


# ------------------------------------------------------------------ numbers

@needs_aggregates
def test_reported_means_match_the_source_aggregates(report):
    """Every pooled mean printed must come from the aggregate JSON."""
    pooled = _load("confirmatory_30_seed_aggregate.json")["pooled"]
    for arm, stats in pooled["descriptives"].items():
        mean = stats["answerable_only"]["mean_exact_match_accuracy"]
        assert f"{mean:.3f}" in report, f"{arm} mean {mean:.3f} absent"


@needs_aggregates
def test_rank_column_is_correct(report):
    """E must rank 1 and A must rank 6; the column once used dict order."""
    assert "| E — adaptive inheritance | 0.956 | 0.096 | 1 |" in report
    assert "| A — no persistence | 0.000 | 0.000 | 6 |" in report


@needs_aggregates
def test_hypothesis_verdicts_match_the_aggregates(report):
    conf = _load("confirmatory_30_seed_aggregate.json")["primary"]
    verdicts = {h["key"]: h["verdict"] for h in conf["primary_hypotheses"]}
    assert verdicts == {
        "H1": "Supported",
        "H2": "Supported",
        "H3": "Supported",
        "H4": "Supported",
        "H5": "Inconclusive",
    }
    for key, verdict in verdicts.items():
        row = next(
            line for line in report.splitlines()
            if line.startswith(f"| {key} |")
        )
        assert verdict in row, row


@needs_aggregates
def test_h5_replication_table_reports_all_three_stages(report):
    assert "| Pilot (as S2) | 10 | +0.100 | 0.1259 |" in report
    assert "| Confirmatory (as H5) | 30 | +0.025 | 0.5071 |" in report
    assert "| Pooled | 40 | +0.044 | 0.0923 |" in report


# --------------------------------------------------------------- disclosure

def test_report_discloses_the_negative_h5_conclusion(report):
    assert "does not establish that governance beats raw information" in report


def test_report_discloses_the_amendment_and_its_selection_criterion(report):
    assert "Amendment A1" in report
    assert "criterion fixed in advance" in report
    assert "pre-ordered list" in report


def test_report_discloses_the_pilot_variance_correction(report):
    assert "standard deviation of exactly 0.000" in report
    assert "seed variation, not an amendment artifact" in report


def test_report_states_the_scope_limits(report):
    assert "No neural weights change" in report or "no weights change" in report.lower()
    assert "Qwen3-4B Q4_K_M" in report


def test_report_makes_no_breakthrough_claim(report):
    body = report.lower().replace("no claim of a breakthrough is made", "")
    assert "breakthrough" not in body


def test_report_lists_the_verification_suites(report):
    for suite in ("174 passed", "18/18", "29/29", "31/31", "37/37", "45/45"):
        assert suite in report, suite


# ------------------------------------------------------------------- misc

def test_arm_labels_cover_every_arm_in_the_aggregates():
    if not _aggregates_present():
        pytest.skip("aggregates not present")
    pooled = _load("confirmatory_30_seed_aggregate.json")["pooled"]
    for arm in pooled["arms"]:
        assert arm in ARM_LABELS, arm


def test_report_does_not_leak_oracle_material(report):
    for forbidden in ("answer_set", "scoring_oracle", "expects_abstention"):
        assert forbidden not in report


def test_no_double_rendered_sections(report):
    """A patch once left a duplicate add() behind, doubling every row."""
    headings = re.findall(r"^## .+$", report, re.MULTILINE)
    assert len(headings) == len(set(headings)), "duplicate section heading"
