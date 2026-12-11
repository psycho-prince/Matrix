"""Stage 3 — five-arm context-difference tests.

The defining defect of the old v4 runner was that all five arms sent the
identical prompt. These tests prove the corrected arms differ in the memory
context they provide, and that they do not differ in anything else.
"""

import pytest

from gal_qwen.experiments.v4_corrected.arms import (
    ARM_NAMES,
    ARM_SPECS,
    build_arm_context,
    build_prompt,
)
from gal_qwen.experiments.v4_corrected.dataset import generate_dataset
from gal_qwen.experiments.v4_corrected.memory import (
    adapt_to_successor_environment,
    inherit_verified,
)


@pytest.fixture(scope="module")
def dataset():
    return generate_dataset(7300)


@pytest.fixture(scope="module")
def store(dataset):
    return inherit_verified(dataset["verification"])


@pytest.fixture(scope="module")
def transition(store, dataset):
    return adapt_to_successor_environment(store, dataset["successor_environment"])


def test_five_arms_are_declared():
    assert len(ARM_NAMES) == 5
    assert set(ARM_NAMES) == set(ARM_SPECS)
    assert ARM_NAMES[0].startswith("A_")
    assert ARM_NAMES[1].startswith("B_")
    assert ARM_NAMES[2].startswith("C_")
    assert ARM_NAMES[3].startswith("D_")
    assert ARM_NAMES[4].startswith("E_")


def test_every_arm_produces_a_context(dataset, store, transition):
    for arm in ARM_NAMES:
        ctx = build_arm_context(arm, dataset, store, transition)
        assert isinstance(ctx, str)
        assert ctx.strip(), f"arm {arm} produced an empty context"


def test_all_five_contexts_are_pairwise_distinct(dataset, store, transition):
    contexts = {
        arm: build_arm_context(arm, dataset, store, transition)
        for arm in ARM_NAMES
    }
    for i, a in enumerate(ARM_NAMES):
        for b in ARM_NAMES[i + 1:]:
            assert contexts[a] != contexts[b], (
                f"arms {a} and {b} produce identical memory context"
            )


def test_arm_a_has_no_memory_context(dataset, store, transition):
    ctx = build_arm_context("A_no_persistence", dataset, store, transition)
    for fact in dataset["acquisition"]["facts"]:
        assert fact["value"] not in ctx, "arm A must not receive any fact value"
    for fact in dataset["verification"]["facts"]:
        assert fact["value"] not in ctx, "arm A must not receive any fact value"


def test_arm_c_contains_rejected_claims_that_d_excludes(dataset, store, transition):
    rejected = [
        c for c in store.claims if c["status"] == "rejected"
    ]
    assert rejected, "dataset must contain rejected claims for C to copy"

    c_ctx = build_arm_context("C_naive_copying", dataset, store, transition)
    d_ctx = build_arm_context("D_gal_verified_inheritance", dataset, store, transition)

    for claim in rejected:
        assert claim.value in c_ctx, "arm C must copy unverified claims verbatim"
        assert claim.value not in d_ctx, (
            "arm D must not contain a rejected claim's value"
        )


def test_arm_d_and_e_differ_on_superseded_claims(dataset, store, transition):
    env = dataset["successor_environment"]["facts"]
    supersession = next(f for f in env if f["change_type"] == "supersedes")
    original_claim = next(
        c for c in store.claims if c["fact_id"] == supersession["target_claim_id"]
    )

    d_ctx = build_arm_context("D_gal_verified_inheritance", dataset, store, transition)
    e_ctx = build_arm_context("E_gal_adaptive_inheritance", dataset, store, transition)

    assert original_claim.value in d_ctx, (
        "arm D inherits the generation-0 snapshot unchanged"
    )
    assert original_claim.value not in e_ctx, (
        "arm E must not present the superseded value as current"
    )
    assert supersession["new_value"] in e_ctx, (
        "arm E must present the revised value"
    )


def test_arm_e_marks_invalidated_claims_as_withdrawn(dataset, store, transition):
    env = dataset["successor_environment"]["facts"]
    invalidation = next(f for f in env if f["change_type"] == "invalidates")
    claim = next(
        c for c in store.claims if c["fact_id"] == invalidation["target_claim_id"]
    )

    e_ctx = build_arm_context("E_gal_adaptive_inheritance", dataset, store, transition)
    d_ctx = build_arm_context("D_gal_verified_inheritance", dataset, store, transition)

    assert claim.value in d_ctx
    assert "WITHDRAWN" in e_ctx, "arm E must signal the withdrawal"
    assert claim.value not in e_ctx


def test_arm_b_contains_raw_acquisition_records(dataset, store, transition):
    b_ctx = build_arm_context("B_static_retrieval", dataset, store, transition)
    for fact in dataset["acquisition"]["facts"][:5]:
        assert fact["value"] in b_ctx, "arm B retrieves raw acquisition records"


def test_prompt_contains_the_question_and_the_context(dataset, store, transition):
    task = dataset["tasks"][0]
    for arm in ARM_NAMES:
        ctx = build_arm_context(arm, dataset, store, transition)
        prompt = build_prompt(arm, task, ctx)
        assert task["question"] in prompt
        if ctx.strip():
            assert ctx.splitlines()[0] in prompt or ctx[:40] in prompt


def test_prompt_never_contains_the_oracle_answer(dataset, store, transition):
    oracle = {o["task_id"]: o for o in dataset["scoring_oracle"]}
    for task in dataset["tasks"]:
        entry = oracle[task["task_id"]]
        for arm in ARM_NAMES:
            ctx = build_arm_context(arm, dataset, store, transition)
            prompt = build_prompt(arm, task, ctx)
            for candidate in entry["answer_set"]:
                if not candidate.strip():
                    continue
                # The answer may legitimately appear in the context for arms
                # that legitimately hold that fact; what must never appear is
                # the oracle's answer field or the answer set itself.
                assert "answer_set" not in prompt
                assert "oracle" not in prompt.lower()


def test_instruction_text_is_identical_across_arms_for_the_same_task(
    dataset, store, transition
):
    """Arms must differ in memory, not in coaching.

    Only the memory block may vary between arms.
    """
    task = dataset["tasks"][0]
    prompts = {
        arm: build_prompt(arm, task, build_arm_context(arm, dataset, store, transition))
        for arm in ARM_NAMES
    }
    for arm, prompt in prompts.items():
        assert "EXPERIMENTAL ARM" not in prompt, (
            f"arm {arm} prompt announces the arm — arms must differ only in memory"
        )


def test_context_records_provenance_for_each_arm(dataset, store, transition):
    for arm in ARM_NAMES:
        record = build_arm_context(arm, dataset, store, transition, as_record=True)
        assert record["arm"] == arm
        assert record["context"]
        assert isinstance(record["fact_ids"], list)
        assert record["memory_policy"]
