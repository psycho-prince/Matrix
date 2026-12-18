"""Tests that the report contains no unrendered template placeholders.

An f-string written into a non-f-string literal leaves the placeholder
text itself in the document. It looks like a formatting bug rather than
a scientific one, but it destroys the reader's ability to check the
number, and it can hide a wrong value behind what looks like a
placeholder.

This happened once: a patch inserted an f-string expression into a plain
string literal and the report was committed with
``({r['product_of_marginal_p_percent']:.3g} %)`` in it. These tests make
that impossible to miss.

The tests are themselves checked against a deliberately injected leak, so
they are known to fail when a leak is present rather than merely being
believed to.
"""
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
REPORT = (REPO / "research/cmb-anomaly/observational-evidence-phase-8-lambda-cdm-calibration.md")
PROGRESS = REPO / "research/cmb-anomaly/REPOSITORY_PROGRESS_REPORT.md"

DOCUMENTS = [REPORT, PROGRESS]

# The widest balanced brace span on a line, so that a nested subscript
# such as {r['key']} is extracted whole.
BRACE_SPAN = re.compile(r"\{(?:[^{}]|\{[^{}]*\})*\}")

# The shapes an unrendered Python expression takes. Each must match the
# WHOLE brace span.
#
# The report does use braces legitimately -- LaTeX set notation such as
# ``#{realizations ...}``, ``int_{-1}^{0.5}`` and
# ``sum_{ell,ell'} W_{ell,ell'}`` -- so the rules require an unmistakable
# Python marker: a quoted dict key, a format specifier with a numeric
# type, a subscript on an identifier, or dotted attribute access.
PYTHON_SHAPES = [
    re.compile(r"\{[^{}]*['\"][^{}]*['\"][^{}]*\}"),        # {'key'} {"k"}
    re.compile(r"\{[^{}]*\w+:\s*[.\d][^{}]*\}"),             # {value:.3f}
    re.compile(r"\{[A-Za-z_]\w*\[[^{}]*\][^{}]*\}"),          # {x[k]}
    re.compile(r"\{[A-Za-z_]\w*\.[A-Za-z_]\w*[^{}]*\}"),      # {obj.attr}
    re.compile(r"\{[^{}]*\w+\([^{}]*\)[^{}]*\}"),              # {f(x)}
]


def _leaks(text):
    """Every brace span in the text that looks like a Python expression."""
    hits = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            continue
        for m in BRACE_SPAN.finditer(line):
            span = m.group(0)
            if any(p.fullmatch(span) for p in PYTHON_SHAPES):
                hits.append(f"line {lineno}: {span}  |  {stripped[:100]}")
    return hits


@pytest.mark.parametrize("path", DOCUMENTS, ids=lambda p: p.name)
def test_the_document_has_no_unrendered_placeholders(path):
    hits = _leaks(path.read_text())
    assert not hits, (
        f"{path.name} contains unrendered template placeholders:\n  "
        + "\n  ".join(hits))


@pytest.mark.parametrize("path", DOCUMENTS, ids=lambda p: p.name)
def test_the_document_has_no_python_variable_names_in_prose(path):
    """A bare ``r['...']`` or ``args.`` in the prose means a template
    leaked through."""
    text = path.read_text()
    leaks = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            continue
        for pattern in (r"\br\[['\"]", r"\bargs\.", r"\bself\.", r"\{[a-z_]+\["):
            if re.search(pattern, stripped):
                leaks.append(f"line {lineno}: {stripped[:110]}")
    assert not leaks, (
        f"{path.name} contains what look like unrendered expressions:\n  "
        + "\n  ".join(leaks))


class TestTheDetectorItself:
    """The detector must actually detect.

    A guard that cannot fail is worse than no guard, because it is
    believed to be working. These tests inject the exact kinds of leak
    that have occurred, and require the detector to find them.
    """

    @pytest.mark.parametrize("leak", [
        "{r['product_of_marginal_p_percent']:.3g} %",
        "({r['joint_p_percent']:.4f} %)",
        "{artifact['joint_p_percent']:.4f}",
        "{obs['s12_uK4']:.2f}",
        "{payload['seed']}",
        "{args.realizations}",
        "{chi2.ppf(0.95, 2)}",
    ])
    def test_the_detector_finds_an_injected_leak(self, leak):
        assert _leaks(f"some prose with {leak} in it"), leak

    @pytest.mark.parametrize("legitimate", [
        "= sum_{ell,ell'} W_{ell,ell'} C_ell C_ell'",
        "S_1/2 = int_{-1}^{0.5} xi(mu)^2 dmu",
        "- **p-value.** (1 + #{realizations with S_1/2 <= observed}) / (N + 1)",
        "`sigma = Phi^{-1}(1 - p)`",
        "the set {1, 2, 3} of realizations",
    ])
    def test_the_detector_leaves_legitimate_braces_alone(self, legitimate):
        assert not _leaks(legitimate), legitimate
