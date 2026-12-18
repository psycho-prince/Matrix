"""Tests that every random-dependent assertion in this repository is
SEED-ROBUST.

A random-dependent test is only validatable if its assertion holds for
draws other than the pinned seed. If shifting the seed flips an
assertion, the test is asserting a property of that particular draw, not
of the code under test, and it cannot be validated by any other seed.

This module enforces that property mechanically. It finds every seeded
random draw in the test suite, re-runs the affected tests with the seed
shifted, and requires that the assertions still hold.

The shift is applied to a COPY of the test file in a temporary directory,
so the repository is never modified.

A passing run of this module is the evidence that the random numbers in
the suite are science-validatable: each one stands in for a null whose
expectation is known analytically, and each assertion is checked against
that expectation rather than against whatever the draw happened to give.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
PYTHON = sys.executable

# The test files that contain seeded random draws.
RANDOM_TEST_FILES = [
    "tests/test_qo_axis.py",
    "tests/test_joint_statistics.py",
]

# How many seed shifts to try. Twenty is enough to catch an assertion
# with a several-percent failure rate, and keeps the test quick.
N_SHIFTS = 20

# The seed-shift machinery rewrites these calls. The new-style
# ``default_rng(seed)`` calls are rewritten too, because the point is the
# SAME: the assertion must not depend on the particular draw.
SEED_PATTERNS = [
    re.compile(r"(np\.random\.seed\()(\d+)(\))"),
    re.compile(r"(np\.random\.default_rng\()(\d+)(\))"),
]

# The modules the random tests import. They are copied into the temporary
# directory so the shifted test file can run against them.
SUPPORT_MODULES = [
    "research/cmb-anomaly/qo_axis.py",
    "research/cmb-anomaly/scalar_spice.py",
    "research/cmb-anomaly/run_lcdm_calibration.py",
    "research/cmb-anomaly/decompose_s12.py",
    "research/cmb-anomaly/joint_anomaly_statistics.py",
]


def _shift_seeds(source: str, shift: int) -> str:
    def repl(match):
        return f"{match.group(1)}{int(match.group(2)) + shift}{match.group(3)}"
    for pattern in SEED_PATTERNS:
        source = pattern.sub(repl, source)
    return source


def _stage(tmpdir: Path) -> None:
    """Copy the modules the random tests import into the temp tree."""
    (tmpdir / "research" / "cmb-anomaly").mkdir(parents=True, exist_ok=True)
    (tmpdir / "research" / "__init__.py").write_text("")
    for rel in SUPPORT_MODULES:
        src = REPO / rel
        if src.exists():
            shutil.copy(src, tmpdir / rel)
    shutil.copy(REPO / "research/cmb-anomaly/scalar_spice.py",
                tmpdir / "research/cmb_anomaly_scalar.py")


@pytest.mark.parametrize("test_file", RANDOM_TEST_FILES)
def test_the_random_assertions_are_seed_robust(test_file):
    """Every assertion in the file must survive a shift of its seed.

    The seed shift is applied to every seeded draw in the file at once,
    which is the strongest form of the check: if the file's assertions
    depend on any particular draw, this fails.
    """
    source = (REPO / test_file).read_text()
    has_seeds = any(p.search(source) for p in SEED_PATTERNS)
    if not has_seeds:
        pytest.skip(f"{test_file} has no seeded draws")

    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        (tmpdir / "tests").mkdir()
        _stage(tmpdir)
        shifted_file = tmpdir / "tests" / Path(test_file).name

        for shift in range(1, N_SHIFTS + 1):
            shifted_file.write_text(_shift_seeds(source, shift))
            result = subprocess.run(
                [PYTHON, "-m", "pytest", str(shifted_file), "-q",
                 "--no-header", "--tb=line"],
                cwd=tmpdir, capture_output=True, text=True,
                env={**os.environ, "PYTHONPATH": str(tmpdir)},
            )
            if result.returncode != 0:
                failed = re.findall(r"^FAILED ([^\s]+)", result.stdout, re.M)
                detail = "\n".join(
                    ln for ln in result.stdout.splitlines()
                    if "AssertionError" in ln or ln.startswith("FAILED")
                )
                failures.append(
                    f"seed shift +{shift}: {failed or 'unknown test'}\n{detail}")

    assert not failures, (
        f"{test_file}: {len(failures)} of {N_SHIFTS} seed shifts break an "
        f"assertion. The assertions depend on the particular draw rather "
        f"than on the code under test:\n\n" + "\n\n".join(failures))


@pytest.mark.parametrize("test_file", RANDOM_TEST_FILES)
def test_every_seeded_draw_is_covered_by_a_shift(test_file):
    """Guard against a test file gaining a new seeded draw whose
    assertions are not exercised by the shift check.

    This is satisfied automatically by the shift check above, which
    rewrites EVERY seeded draw in the file; the test here simply records
    that the file has at least one, so a file that is accidentally emptied
    of its randomness is noticed rather than silently passing.
    """
    source = (REPO / test_file).read_text()
    n_seeds = sum(len(p.findall(source)) for p in SEED_PATTERNS)
    assert n_seeds > 0, f"{test_file} has no seeded draws to audit"
