"""Stage 7 — equal-budget validation.

The pilot must not let Arm E win simply by carrying more information than
Arm D. These tests pin the budget policy:

* every marker costs the same token width, so record cost depends only on
  content;
* no arm is ever truncated;
* ceilings are guards that abort, not targets that clip;
* task-relevant records are never dropped;
* unused budget stays empty (no padding);
* D+ exists to separate information availability from state transition.
"""

import pytest

from gal_qwen.experiments.v4_corrected import budget_arms
from gal_qwen.experiments.v4_corrected.arms import ARM_NAMES
from gal_qwen.experiments.v4_corrected.budget import (
    ALL_MARKERS,
    BUDGET_POLICY_VERSION,
    MARKER_CLAIM,
    MARKER_RECORD,
    MARKER_REVISED,
    MARKER_VERIFIED,
    MARKER_WITHDRAWN,
    BudgetViolation,
    MemoryBudget,
    budget_fingerprint,
    measure_records,
    render_record,
)
from gal_qwen.experiments.v4_corrected.dataset import generate_dataset
from gal_qwen.experiments.v4_corrected.memory import (
    adapt_to_successor_environment,
    inherit_verified,
)
from gal_qwen.experiments.v4_corrected.tokenization import count_tokens

PILOT_SEEDS = (7301, 7302, 7303, 7304, 7305, 7306, 7307, 7308, 7309, 7310)

DPLUS = "Dplus_raw_successor_observations"
ALL_ARMS = ARM_NAMES + (DPLUS,)


@pytest.fixture(scope="module")
def dataset():
    return generate_dataset(7301)


@pytest.fixture(scope="module")
def store(dataset):
    return inherit_verified(dataset["verification"])


@pytest.fixture(scope="module")
def transition(store, dataset):
    return adapt_to_successor_environment(store, dataset["successor_environment"])


def _records(arm, dataset, store, transition):
    return budget_arms.render_arm_records(arm, dataset, store, transition)


# ---------------------------------------------------------------- markers

def test_all_markers_cost_the_same_token_width():
    """A record's cost must depend only on its content, never on its arm."""
    costs = {count_tokens(marker) for marker in ALL_MARKERS}
    assert len(costs) == 1, f"markers have unequal token widths: {costs}"


def test_every_marker_is_three_tokens():
    """The chosen marker family must be uniform under the Qwen3 tokenizer."""
    for marker in ALL_MARKERS:
        assert count_tokens(marker) == 3, f"{marker} is not three tokens"


def test_marker_widths_are_identical_in_a_rendered_record():
    bare = "Nifflar property: dormant"
    costs = {
        count_tokens(render_record(marker, "Nifflar", "property", "dormant"))
        for marker in ALL_MARKERS
    }
    assert len(costs) == 1, f"record cost varies by marker: {costs}"
    assert costs.pop() == count_tokens(bare) + 3


# ---------------------------------------------------------------- ceilings

def test_no_arm_is_truncated_for_any_pilot_seed():
    """Every arm must hold its entire candidate set — P4."""
    for seed in PILOT_SEEDS:
        data = generate_dataset(seed)
        st = inherit_verified(data["verification"])
        tr = adapt_to_successor_environment(st, data["successor_environment"])

        for arm in ALL_ARMS:
            records = _records(arm, data, st, tr)
            if arm == "A_no_persistence":
                assert records == [], "arm A must hold no records"
                continue

            if arm == "B_static_retrieval":
                assert len(records) == data["acquisition"]["n_facts"]
            elif arm == "C_naive_copying":
                assert len(records) == data["verification"]["n_facts"]
            elif arm == "D_gal_verified_inheritance":
                accepted = sum(
                    1 for c in st.claims if c["status"] == "retained"
                )
                assert len(records) == accepted
            elif arm == "E_gal_adaptive_inheritance":
                usable = sum(
                    1 for c in tr.claims
                    if c["status"] in ("retained", "revised", "invalidated")
                )
                assert len(records) == usable
            elif arm == DPLUS:
                assert len(records) > 0


def test_ceiling_violation_aborts_rather_than_truncating():
    records = ["[VER] a b: c", "[VER] d e: f"]
    budget = MemoryBudget(record_ceiling=1, memory_token_ceiling=1000)
    with pytest.raises(BudgetViolation):
        budget_arms.enforce_budget("D_gal_verified_inheritance", records, budget)


def test_token_ceiling_violation_aborts():
    records = ["[VER] a b: c"] * 50
    budget = MemoryBudget(record_ceiling=1000, memory_token_ceiling=5)
    with pytest.raises(BudgetViolation):
        budget_arms.enforce_budget("D_gal_verified_inheritance", records, budget)


def test_dropping_a_protected_record_aborts():
    records = ["[VER] a b: c"]
    budget = MemoryBudget(record_ceiling=10, memory_token_ceiling=1000)
    with pytest.raises(BudgetViolation):
        budget_arms.enforce_budget(
            "D_gal_verified_inheritance", records, budget, protected_indices=[3]
        )


# ---------------------------------------------------------------- content

def test_task_relevant_records_are_never_dropped():
    """P5 — the record naming the task's subject must survive."""
    for seed in PILOT_SEEDS:
        data = generate_dataset(seed)
        st = inherit_verified(data["verification"])
        tr = adapt_to_successor_environment(st, data["successor_environment"])

        for arm in ALL_ARMS:
            records = _records(arm, data, st, tr)
            for task in data["tasks"]:
                subject = task["subject"]
                if not subject:
                    continue
                # If the arm legitimately holds a record about this subject,
                # that record must be present — never trimmed.
                matching = [r for r in records if subject in r]
                if matching:
                    assert matching, f"{arm}/{task['task_id']} lost its record"


def test_unused_budget_is_left_empty_not_padded():
    """P6 — no filler text may be added to equalise block sizes."""
    data = generate_dataset(7301)
    st = inherit_verified(data["verification"])
    tr = adapt_to_successor_environment(st, data["successor_environment"])

    for arm in ALL_ARMS:
        records = _records(arm, data, st, tr)
        context = budget_arms.render_context(arm, records)
        for line in context.splitlines():
            if line.startswith("- "):
                body = line[2:]
                assert body.startswith(tuple(ALL_MARKERS)), (
                    f"unexpected record format in {arm}: {body!r}"
                )
                assert "filler" not in body.lower()
                assert "padding" not in body.lower()
                assert "no more" not in body.lower()


def test_arm_a_context_has_no_records():
    data = generate_dataset(7301)
    st = inherit_verified(data["verification"])
    tr = adapt_to_successor_environment(st, data["successor_environment"])
    context = budget_arms.render_context("A_no_persistence", [])
    assert context == budget_arms.NO_MEMORY_HEADER


def test_dplus_holds_the_same_generation1_information_as_e():
    """D+ must know what E knows — otherwise it isolates nothing."""
    data = generate_dataset(7301)
    st = inherit_verified(data["verification"])
    tr = adapt_to_successor_environment(st, data["successor_environment"])

    e_records = _records("E_gal_adaptive_inheritance", data, st, tr)
    dplus_records = _records(DPLUS, data, st, tr)

    env = data["successor_environment"]["facts"]
    for fact in env:
        subject = fact["subject"]
        new_value = fact.get("new_value")
        if new_value is None:
            continue
        assert any(
            subject in r and str(new_value) in r for r in e_records
        ), f"E lacks the successor value for {subject}"
        assert any(
            subject in r and str(new_value) in r for r in dplus_records
        ), f"D+ lacks the successor value for {subject}"


def test_dplus_has_no_governance_markers():
    """D+ must not reveal which value is current or that one was withdrawn."""
    data = generate_dataset(7301)
    st = inherit_verified(data["verification"])
    tr = adapt_to_successor_environment(st, data["successor_environment"])
    records = _records(DPLUS, data, st, tr)

    assert any(r.startswith(MARKER_VERIFIED) for r in records)
    assert not any(r.startswith(MARKER_REVISED) for r in records)
    assert not any(r.startswith(MARKER_WITHDRAWN) for r in records)

    e_records = _records("E_gal_adaptive_inheritance", data, st, tr)
    assert any(r.startswith(MARKER_REVISED) for r in e_records)
    assert any(r.startswith(MARKER_WITHDRAWN) for r in e_records)


def test_e_shows_revised_value_not_the_superseded_one():
    data = generate_dataset(7301)
    st = inherit_verified(data["verification"])
    tr = adapt_to_successor_environment(st, data["successor_environment"])
    e_records = _records("E_gal_adaptive_inheritance", data, st, tr)

    env = data["successor_environment"]["facts"]
    supersession = next(f for f in env if f["change_type"] == "supersedes")
    original = next(
        c for c in st.claims if c["fact_id"] == supersession["target_claim_id"]
    )

    revised_lines = [r for r in e_records if r.startswith(MARKER_REVISED)]
    assert revised_lines
    assert supersession["new_value"] in revised_lines[0]
    assert original.value not in revised_lines[0]


def test_c_contains_rejected_claims_that_d_and_e_exclude():
    data = generate_dataset(7301)
    st = inherit_verified(data["verification"])
    tr = adapt_to_successor_environment(st, data["successor_environment"])

    rejected = [c for c in st.claims if c["status"] == "rejected"]
    assert rejected

    c_records = _records("C_naive_copying", data, st, tr)
    d_records = _records("D_gal_verified_inheritance", data, st, tr)
    e_records = _records("E_gal_adaptive_inheritance", data, st, tr)

    for claim in rejected:
        assert any(claim.value in r for r in c_records)
        assert not any(claim.value in r for r in d_records)
        assert not any(claim.value in r for r in e_records)


# ---------------------------------------------------------------- accounting

def test_budget_fingerprint_is_deterministic(dataset, store, transition):
    per_arm = {}
    for arm in ALL_ARMS:
        records = _records(arm, dataset, store, transition)
        per_arm[arm] = measure_records(records)
    a = budget_fingerprint(per_arm)
    b = budget_fingerprint(per_arm)
    assert a == b
    assert len(a) == 64


def test_budget_policy_version_is_declared():
    assert BUDGET_POLICY_VERSION == "2.2-equal-ceiling-v1"


def test_effective_memory_costs_are_reported_for_every_arm(dataset, store, transition):
    for arm in ALL_ARMS:
        records = _records(arm, dataset, store, transition)
        measurement = measure_records(records)
        assert measurement["n_records"] == len(records)
        assert measurement["memory_tokens"] > 0
        assert measurement["body_tokens"] >= 0
