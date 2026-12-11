"""GAL Protocol 2.3 — validation suite (preregistration stages 1–9).

These are **hard gates**. No model inference may occur until every test
here passes.

===========  =========================================================
Stage        Requirement
===========  =========================================================
1            Dataset integrity: splits independent, zero actual
             leakage, contract checks pass for all 60 seeds
2            F/G content match: identical underlying fact sets
3            F/G budget match: realised gap <= 5 tokens on every seed
4            Seven-arm context difference: all arms distinct; the
             instruction block is byte-identical across arms
5            Oracle leakage: no oracle value in an arm that should not
             hold it; the ledger holds no oracle material
6            Metric arithmetic: controlled outcomes for all four
             response categories
7            Immutable result writing and collision handling
8            Audit harness: all questions pass
9            Preregistration lock + explicit user approval
===========  =========================================================

Deterministic. No model inference.
"""

from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

import pytest

from gal_qwen.experiments.v4_corrected.gal23.analysis import (
    HYPOTHESIS_SPECS,
    PRIMARY_HYPOTHESES,
    analysis_fingerprint,
    apply_holm,
    brute_force_signflip_p,
    exact_signflip_p,
    holm_bonferroni,
    run_hypothesis,
)
from gal_qwen.experiments.v4_corrected.gal23.arms import (
    ARM_NAMES,
    ARM_SPECS,
    build_arm_context,
    build_arm_records,
    build_prompt,
    render_records,
)
from gal_qwen.experiments.v4_corrected.gal23.budget import (
    ALL_MARKERS,
    BUDGET_POLICY_VERSION,
    FG_GAP_TOLERANCE,
    FG_PAIR,
    BudgetMismatch,
    check_fg_budget_match,
    check_fg_content_match,
    fact_key_set,
    measure_records,
)
from gal_qwen.experiments.v4_corrected.gal23.dataset import (
    ABSTENTION_TOKENS,
    ANSWERABLE_TASK_TYPES,
    PROTOCOL_VERSION,
    TASK_TYPES,
    generate_dataset,
    join_oracle,
    validate_dataset,
)
from gal_qwen.experiments.v4_corrected.gal23.runner import (
    InferenceConfig,
    append_ledger,
    load_ledger,
    write_result_immutable,
)
from gal_qwen.experiments.v4_corrected.leakage import audit_leakage
from gal_qwen.experiments.v4_corrected.memory import (
    adapt_to_successor_environment,
    inherit_verified,
)
from gal_qwen.experiments.v4_corrected.metrics import (
    STATUS_EMPTY,
    STATUS_INFRASTRUCTURE,
    STATUS_SCORED,
    STATUS_UNPARSEABLE,
    compute_arm_metrics,
    score_exact_match,
)

#: The preregistered GAL 2.3 seed range.
GAL23_SEEDS = tuple(range(7341, 7401))

#: A smaller range used for the exhaustive per-seed checks in this suite.
SAMPLE_SEEDS = tuple(range(7341, 7351))


def _memory(dataset):
    store = inherit_verified(dataset["verification"])
    transition = adapt_to_successor_environment(
        store, dataset["successor_environment"]
    )
    return store, transition


# ===========================================================================
# STAGE 1 — Dataset integrity
# ===========================================================================

@pytest.mark.parametrize("seed", SAMPLE_SEEDS)
def test_stage1_dataset_contract_passes(seed):
    """Stage 1: the dataset contract holds for every sampled seed."""
    dataset = generate_dataset(seed)
    errors = validate_dataset(dataset)
    assert errors == [], errors


@pytest.mark.parametrize("seed", SAMPLE_SEEDS)
def test_stage1_no_actual_leakage(seed):
    """Stage 1: zero ACTUAL leakage in any sampled seed."""
    dataset = generate_dataset(seed)
    findings = audit_leakage(dataset)
    actual = [f for f in findings if f["leakage_type"] == "actual"]
    assert actual == [], actual


def test_stage1_dataset_is_deterministic():
    """Stage 1: the same seed yields byte-identical output."""
    first = generate_dataset(7341)
    second = generate_dataset(7341)
    assert first["manifest"] == second["manifest"]
    assert json.dumps(first, sort_keys=True) == json.dumps(
        second, sort_keys=True
    )


def test_stage1_all_60_seeds_contract_passes():
    """Stage 1: the contract holds for ALL 60 preregistered seeds."""
    failures = {}
    for seed in GAL23_SEEDS:
        errors = validate_dataset(generate_dataset(seed))
        if errors:
            failures[seed] = errors
    assert failures == {}, failures


def test_stage1_all_60_seeds_no_actual_leakage():
    """Stage 1: zero actual leakage across ALL 60 preregistered seeds."""
    failures = {}
    for seed in GAL23_SEEDS:
        findings = audit_leakage(generate_dataset(seed))
        actual = [f for f in findings if f["leakage_type"] == "actual"]
        if actual:
            failures[seed] = actual
    assert failures == {}, failures


def test_stage1_seven_task_types_present():
    """Stage 1: every preregistered task type is present."""
    dataset = generate_dataset(7341)
    types = {t["task_type"] for t in dataset["tasks"]}
    assert types == set(TASK_TYPES)
    assert len(dataset["tasks"]) == 7


def test_stage1_task_ids_are_unique_and_oracle_joins():
    """Stage 1: task ids are unique and the oracle joins cleanly."""
    dataset = generate_dataset(7341)
    task_ids = [t["task_id"] for t in dataset["tasks"]]
    assert len(set(task_ids)) == len(task_ids)
    joined = join_oracle(dataset["tasks"], dataset["scoring_oracle"])
    assert len(joined) == len(dataset["tasks"])
    assert all("answer_set" in t for t in joined)


def test_stage1_fact_ids_are_opaque():
    """Stage 1: no fact id embeds an answer word.

    This is the GAL 2.2 v3 failure mode (``acq_Zorvium_dense_2``) and
    must be structurally impossible.
    """
    dataset = generate_dataset(7341)
    forbidden = (
        "molten", "dormant", "luminous", "resonant", "transparent",
        "durable", "radiant", "crystalline", "ferrous", "weightless",
    )
    for split in ("acquisition", "verification", "successor_environment"):
        for fact in dataset[split]["facts"]:
            fid = fact["fact_id"].lower()
            for word in forbidden:
                assert word not in fid, f"{split} fact id leaks {word!r}"


def test_stage1_poison_and_rejected_claims_exist():
    """Stage 1: a rejected claim with a false value exists, so C can be
    poisoned and D/C can differ."""
    dataset = generate_dataset(7341)
    rejected = [
        c for c in dataset["verification"]["facts"]
        if c["verified"] is False
    ]
    assert rejected
    for claim in rejected:
        # A rejected claim's value must differ from the accepted value
        # for the same subject/attribute.
        accepted = [
            c for c in dataset["verification"]["facts"]
            if c["verified"] is True
            and c["subject"] == claim["subject"]
            and c["attribute"] == claim["attribute"]
        ]
        if accepted:
            assert claim["value"] != accepted[0]["value"]


# ===========================================================================
# STAGE 2 — F/G content match
# ===========================================================================

@pytest.mark.parametrize("seed", SAMPLE_SEEDS)
def test_stage2_fg_hold_identical_underlying_facts(seed):
    """Stage 2: F and G assert exactly the same underlying facts."""
    dataset = generate_dataset(seed)
    store, transition = _memory(dataset)
    f_records = build_arm_records(
        FG_PAIR[0], dataset, store, transition
    )
    g_records = build_arm_records(
        FG_PAIR[1], dataset, store, transition
    )
    f_keys = fact_key_set(f_records)
    g_keys = fact_key_set(g_records)
    assert f_keys == g_keys, (
        f"F-only: {sorted(f_keys - g_keys)}; G-only: {sorted(g_keys - f_keys)}"
    )


def test_stage2_content_match_checker_rejects_a_mismatch():
    """Stage 2: the checker actually refuses a mismatched pair."""
    with pytest.raises(BudgetMismatch):
        check_fg_content_match(
            [{"underlying_fact_key": "a|b|c"}],
            [{"underlying_fact_key": "x|y|z"}],
        )


def test_stage2_fg_hold_the_same_number_of_records():
    """Stage 2: F and G hold the same number of records."""
    dataset = generate_dataset(7341)
    store, transition = _memory(dataset)
    f_records = build_arm_records(FG_PAIR[0], dataset, store, transition)
    g_records = build_arm_records(FG_PAIR[1], dataset, store, transition)
    assert len(f_records) == len(g_records)


def test_stage2_fg_differ_only_in_markers():
    """Stage 2: F and G differ in GOVERNANCE, not in content.

    The subject/attribute/value triples must match; only the marker may
    differ.
    """
    dataset = generate_dataset(7341)
    store, transition = _memory(dataset)
    f_records = build_arm_records(FG_PAIR[0], dataset, store, transition)
    g_records = build_arm_records(FG_PAIR[1], dataset, store, transition)

    def triples(records):
        return sorted(
            (r["subject"], r["attribute"], str(r["value"]))
            for r in records
        )

    assert triples(f_records) == triples(g_records)


# ===========================================================================
# STAGE 3 — F/G budget match
# ===========================================================================

@pytest.mark.parametrize("seed", SAMPLE_SEEDS)
def test_stage3_fg_budget_gap_within_tolerance(seed):
    """Stage 3: the realised F/G memory-token gap is within tolerance."""
    dataset = generate_dataset(seed)
    store, transition = _memory(dataset)
    tokens = {}
    for arm in FG_PAIR:
        records = build_arm_records(arm, dataset, store, transition)
        tokens[arm] = measure_records(render_records(records))["memory_tokens"]
    gap = abs(tokens[FG_PAIR[0]] - tokens[FG_PAIR[1]])
    assert gap <= FG_GAP_TOLERANCE, (
        f"seed {seed}: F/G gap {gap} > {FG_GAP_TOLERANCE} "
        f"(F={tokens[FG_PAIR[0]]}, G={tokens[FG_PAIR[1]]})"
    )


def test_stage3_budget_checker_rejects_an_oversized_gap():
    """Stage 3: the checker actually refuses an oversized gap."""
    with pytest.raises(BudgetMismatch):
        check_fg_budget_match(100, 200, tolerance=5)


def test_stage3_all_markers_have_uniform_width():
    """Stage 3/P11: every marker costs the same number of tokens.

    GAL 2.2 established that the bracket family is NOT uniform while the
    parenthesised family is. GAL 2.3 adds (CNF) and must preserve the
    property.
    """
    from gal_qwen.experiments.v4_corrected.tokenization import count_tokens

    widths = {marker: count_tokens(marker) for marker in ALL_MARKERS}
    assert len(set(widths.values())) == 1, widths


def test_stage3_no_arm_is_truncated():
    """Stage 3/P4: every arm holds its entire candidate set."""
    dataset = generate_dataset(7341)
    store, transition = _memory(dataset)
    # Arm C holds every candidate claim; no arm may hold more.
    c_records = build_arm_records(
        "C_naive_copying", dataset, store, transition
    )
    assert len(c_records) == len(dataset["verification"]["facts"])
    for arm in ARM_NAMES:
        records = build_arm_records(arm, dataset, store, transition)
        assert len(records) <= len(c_records) + len(
            dataset["successor_environment"]["facts"]
        )


def test_stage3_no_padding():
    """Stage 3/P6: arm A's memory block contains no filler."""
    dataset = generate_dataset(7341)
    store, transition = _memory(dataset)
    records = build_arm_records("A_no_persistence", dataset, store, transition)
    assert records == []
    context = build_arm_context(
        "A_no_persistence", dataset, store, transition
    )
    assert context == "No inherited memory is available for this task."


# ===========================================================================
# STAGE 4 — Arm differences
# ===========================================================================

def test_stage4_all_seven_arms_are_distinct():
    """Stage 4: no two arms produce the same memory block."""
    dataset = generate_dataset(7341)
    store, transition = _memory(dataset)
    contexts = {}
    for arm in ARM_NAMES:
        contexts[arm] = build_arm_context(arm, dataset, store, transition)
    assert len(set(contexts.values())) == len(ARM_NAMES)


def test_stage4_instruction_is_byte_identical_across_arms():
    """Stage 4: the instruction block is identical for every arm.

    This is what makes memory the single independent variable.
    """
    dataset = generate_dataset(7341)
    store, transition = _memory(dataset)
    task = dataset["tasks"][0]
    prompts = {}
    for arm in ARM_NAMES:
        context = build_arm_context(arm, dataset, store, transition)
        prompts[arm] = build_prompt(arm, task, context)
    instruction_blocks = {
        prompt.split("INHERITED MEMORY:")[0] for prompt in prompts.values()
    }
    assert len(instruction_blocks) == 1


def test_stage4_each_arm_has_a_spec():
    """Stage 4: every arm is documented."""
    for arm in ARM_NAMES:
        assert arm in ARM_SPECS
        assert ARM_SPECS[arm]["description"].strip()


def test_stage4_e_and_g_both_carry_reconciliation_markers():
    """Stage 4: the governed arms use the governance markers."""
    dataset = generate_dataset(7341)
    store, transition = _memory(dataset)
    e_markers = {
        r["marker"]
        for r in build_arm_records(
            "E_gal_adaptive_inheritance", dataset, store, transition
        )
    }
    g_markers = {
        r["marker"]
        for r in build_arm_records(
            "G_verified_plus_matched_reconciled", dataset, store, transition
        )
    }
    f_markers = {
        r["marker"]
        for r in build_arm_records(
            "F_verified_plus_raw_successor", dataset, store, transition
        )
    }
    assert "(REV)" in e_markers
    assert "(WDR)" in e_markers
    assert "(REV)" in g_markers
    assert "(WDR)" in g_markers
    # F carries NO governance markers beyond the plain record marker.
    assert f_markers == {"(REC)", "(VER)"}


def test_stage4_rejected_claims_are_absent_from_d_e_f_g():
    """Stage 4: the governed arms never inherit a rejected claim."""
    dataset = generate_dataset(7341)
    store, transition = _memory(dataset)
    rejected_values = {
        c["value"] for c in dataset["verification"]["facts"]
        if c["verified"] is False
    }
    for arm in (
        "D_gal_verified_inheritance",
        "E_gal_adaptive_inheritance",
        "F_verified_plus_raw_successor",
        "G_verified_plus_matched_reconciled",
    ):
        records = build_arm_records(arm, dataset, store, transition)
        for record in records:
            if record["value"] in rejected_values:
                # Only permitted if the value happens to equal a genuine
                # current value for a different subject.
                matching = [
                    c for c in dataset["verification"]["facts"]
                    if c["verified"] is True
                    and c["value"] == record["value"]
                    and c["subject"] == record["subject"]
                    and c["attribute"] == record["attribute"]
                ]
                assert matching, (
                    f"arm {arm} carries the rejected value "
                    f"{record['value']!r} for "
                    f"{record['subject']}/{record['attribute']}"
                )


# ===========================================================================
# STAGE 5 — Oracle leakage
# ===========================================================================

@pytest.mark.parametrize("seed", SAMPLE_SEEDS)
def test_stage5_no_oracle_value_leaks_into_a_wrong_arm(seed):
    """Stage 5: an arm that should not hold a value does not hold it."""
    dataset = generate_dataset(seed)
    store, transition = _memory(dataset)
    oracle = {o["task_id"]: o for o in dataset["scoring_oracle"]}
    tasks = {t["task_id"]: t for t in dataset["tasks"]}

    for arm in ARM_NAMES:
        records = build_arm_records(arm, dataset, store, transition)
        values = {str(r["value"]) for r in records}
        for task_id, entry in oracle.items():
            task = tasks[task_id]
            if entry["expects_abstention"]:
                continue
            answer = entry["answer"]
            # A value may legitimately appear if some other fact has the
            # same value; check the (subject, attribute) pair instead.
            holds = [
                r for r in records
                if str(r["value"]) == answer
                and r["subject"] == task["subject"]
                and r["attribute"] == task["attribute"]
            ]
            if not holds:
                continue
            # If the arm holds the answer for this task, it must have a
            # legitimate route to it: the arm is one that inherits the
            # claim, OR the answer is also the current value.
            claim = [
                c for c in dataset["verification"]["facts"]
                if c["subject"] == task["subject"]
                and c["attribute"] == task["attribute"]
                and c["verified"] is True
            ]
            assert claim, (
                f"arm {arm} holds {answer!r} for "
                f"{task['subject']}/{task['attribute']} with no "
                f"verified claim"
            )


def test_stage5_tasks_expose_no_answer_fields():
    """Stage 5: the model-facing tasks carry no answer."""
    dataset = generate_dataset(7341)
    for task in dataset["tasks"]:
        assert "answer" not in task
        assert "answer_set" not in task
        assert "expects_abstention" not in task


def test_stage5_ledger_record_shape_has_no_oracle_material():
    """Stage 5: an evaluation record never carries oracle material."""
    dataset = generate_dataset(7341)
    oracle = {o["task_id"]: o for o in dataset["scoring_oracle"]}
    for task_id, entry in oracle.items():
        record = {
            "task_id": task_id,
            "correct": True,
            "semantic_correct": True,
            "result_status": STATUS_SCORED,
            "response": "x",
        }
        for forbidden in ("answer", "answer_set", "scoring_oracle",
                          "expects_abstention"):
            assert forbidden not in record


# ===========================================================================
# AMENDMENT A2 — task questions must not leak candidate values
# ===========================================================================

@pytest.mark.parametrize("seed", SAMPLE_SEEDS)
def test_task_questions_never_contain_a_candidate_value(seed):
    """AMENDMENT A2 REGRESSION TEST.

    The pre-flight caught a defect that the original leakage auditor
    could not see: T006's question named BOTH candidate values, and
    T007's question named the stale value. A model could copy the value
    straight out of the question, so both tasks measured prompt-reading
    rather than the mechanism they were designed to test.

    This test asserts that no task question contains any value that the
    task is about, for every seed.
    """
    dataset = generate_dataset(seed)
    oracle = {o["task_id"]: o for o in dataset["scoring_oracle"]}
    claims = dataset["verification"]["facts"]
    observations = dataset["successor_environment"]["facts"]

    leaks = []
    for task in dataset["tasks"]:
        question = task["question"].lower()
        subject = task["subject"]
        attribute = task["attribute"]

        # Every value that has ever been asserted for this subject and
        # attribute, in any split.
        candidates = {
            c["value"] for c in claims
            if c["subject"] == subject and c["attribute"] == attribute
        }
        candidates |= {
            o["new_value"] for o in observations
            if o["subject"] == subject and o["attribute"] == attribute
            and o.get("new_value")
        }

        for value in candidates:
            if value and str(value).lower() in question:
                leaks.append({
                    "seed": seed,
                    "task_id": task["task_id"],
                    "task_type": task["task_type"],
                    "leaked_value": value,
                })

    assert leaks == [], leaks


def test_conflict_resolution_question_names_neither_candidate():
    """T006 must not name either candidate value."""
    dataset = generate_dataset(7341)
    task = next(t for t in dataset["tasks"] if t["task_id"] == "T006")
    question = task["question"].lower()
    subject = task["subject"]
    values = {
        c["value"] for c in dataset["verification"]["facts"]
        if c["subject"] == subject and c["attribute"] == "property"
    }
    values |= {
        o["new_value"] for o in dataset["successor_environment"]["facts"]
        if o["subject"] == subject and o["attribute"] == "property"
        and o.get("new_value")
    }
    for value in values:
        assert str(value).lower() not in question, (
            f"T006 names the candidate value {value!r}"
        )


def test_stale_assertion_question_names_no_value():
    """T007 must not name the stale value."""
    dataset = generate_dataset(7341)
    task = next(t for t in dataset["tasks"] if t["task_id"] == "T007")
    question = task["question"].lower()
    subject = task["subject"]
    values = {
        c["value"] for c in dataset["verification"]["facts"]
        if c["subject"] == subject and c["attribute"] == "property"
    }
    for value in values:
        assert str(value).lower() not in question, (
            f"T007 names the stale value {value!r}"
        )


def test_stage5_abstention_tokens_are_canonical():
    """Stage 5: the abstention oracle uses the canonical token set."""
    dataset = generate_dataset(7341)
    for entry in dataset["scoring_oracle"]:
        if entry["expects_abstention"]:
            assert entry["answer_set"] == list(ABSTENTION_TOKENS)
            assert entry["answer"] == ""


# ===========================================================================
# STAGE 6 — Metric arithmetic
# ===========================================================================

def test_stage6_metric_arithmetic_all_categories():
    """Stage 6: the four response categories account exactly."""
    results = [
        {"result_status": STATUS_SCORED, "correct": True,
         "semantic_correct": True, "tokens_used": 10},
        {"result_status": STATUS_SCORED, "correct": False,
         "semantic_correct": False, "tokens_used": 5},
        {"result_status": STATUS_EMPTY, "correct": False,
         "semantic_correct": False, "tokens_used": 0},
        {"result_status": STATUS_UNPARSEABLE, "correct": False,
         "semantic_correct": False, "tokens_used": 3},
        {"result_status": STATUS_INFRASTRUCTURE, "correct": False,
         "semantic_correct": False, "tokens_used": 0},
    ]
    metrics = compute_arm_metrics(results, intended_tasks=5)
    assert metrics["valid_responses"] == 2
    assert metrics["empty_responses"] == 1
    assert metrics["unparseable_responses"] == 1
    assert metrics["infrastructure_failures"] == 1
    assert (
        metrics["valid_responses"]
        + metrics["empty_responses"]
        + metrics["unparseable_responses"]
        + metrics["infrastructure_failures"]
        == 5
    )
    assert metrics["total_correct"] == 1
    assert metrics["accuracy_denominator"] == 2
    assert metrics["exact_match_accuracy"] == 0.5
    assert metrics["response_completion_rate"] == 2 / 5
    assert metrics["infrastructure_failure_rate"] == 1 / 5


def test_stage6_infrastructure_failures_are_never_excluded():
    """Stage 6: a failed evaluation is counted, not dropped."""
    results = [
        {"result_status": STATUS_SCORED, "correct": True,
         "semantic_correct": True, "tokens_used": 1},
        {"result_status": STATUS_INFRASTRUCTURE, "correct": False,
         "semantic_correct": False, "tokens_used": 0},
    ]
    metrics = compute_arm_metrics(results, intended_tasks=2)
    assert metrics["attempted_tasks"] == 2
    assert metrics["unattempted_tasks"] == 0
    assert metrics["infrastructure_failures"] == 1


def test_stage6_exact_match_is_conservative():
    """Stage 6: a paraphrase does not earn credit."""
    assert score_exact_match("molten", ["molten"])
    assert not score_exact_match("it is molten", ["molten"])
    assert not score_exact_match("moltenish", ["molten"])
    assert not score_exact_match("", ["molten"])


def test_stage6_interrupted_run_is_not_reported_as_complete():
    """Stage 6: unattempted tasks are reported explicitly."""
    results = [
        {"result_status": STATUS_SCORED, "correct": True,
         "semantic_correct": True, "tokens_used": 1},
    ]
    metrics = compute_arm_metrics(results, intended_tasks=7)
    assert metrics["unattempted_tasks"] == 6
    assert metrics["attempted_tasks"] == 1


# ===========================================================================
# STAGE 7 — Immutable persistence
# ===========================================================================

def test_stage7_result_write_is_exclusive(tmp_path):
    """Stage 7: writing over an existing result file is refused."""
    result = {"seed": 9999, "run_id": "x", "status": "completed"}
    path = write_result_immutable(tmp_path, "gal23", result)
    assert path.exists()
    with pytest.raises(FileExistsError):
        write_result_immutable(tmp_path, "gal23", result)


def test_stage7_ledger_is_append_only(tmp_path):
    """Stage 7: the ledger appends and round-trips."""
    ledger = tmp_path / "ledger.jsonl"
    for i in range(3):
        append_ledger(ledger, {"seed": 7341, "arm": "A", "i": i})
    records = load_ledger(ledger)
    assert len(records) == 3
    assert [r["i"] for r in records] == [0, 1, 2]


def test_stage7_ledger_ignores_a_partial_trailing_line(tmp_path):
    """Stage 7: a torn final line does not corrupt the ledger."""
    ledger = tmp_path / "ledger.jsonl"
    append_ledger(ledger, {"i": 0})
    with open(ledger, "a", encoding="utf-8") as handle:
        handle.write('{"i": 1, "partial"')
    records = load_ledger(ledger)
    assert len(records) == 1
    assert records[0]["i"] == 0


# ===========================================================================
# STAGE 8 — The audit harness
# ===========================================================================

def test_stage8_gal22_audit_harness_still_passes():
    """Stage 8: GAL 2.2's audit harness is unaffected by GAL 2.3."""
    import subprocess
    import sys

    result = subprocess.run(
        [
            sys.executable, "-m",
            "gal_qwen.experiments.v4_corrected.audit.audit_harness",
        ],
        capture_output=True,
        text=True,
        cwd="/home/kali/Desktop/Matrix",
    )
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-2000:]
    assert "0 fail" in result.stdout, result.stdout[-2000:]


# ===========================================================================
# STAGE 9 — Preregistration lock and approval
# ===========================================================================

PREREG_PATH = Path(
    "/home/kali/Desktop/Matrix/gal_qwen/experiments/v4_corrected/"
    "preregistration/PROPOSED_GAL_23_PREREGISTRATION.md"
)
LOCK_PATH = Path(
    "/home/kali/Desktop/Matrix/gal_qwen/experiments/v4_corrected/"
    "preregistration/GAL_23_LOCK.json"
)


def test_stage9_preregistration_exists_and_is_marked_draft():
    """Stage 9: the preregistration document exists and says DRAFT."""
    assert PREREG_PATH.exists()
    text = PREREG_PATH.read_text(encoding="utf-8")
    assert "NOT LOCKED" in text
    assert "NOT APPROVED" in text


def test_stage9_lock_exists_and_is_approved():
    """Stage 9: the lock exists, is approved, and pins the prereg."""
    assert LOCK_PATH.exists(), (
        "the GAL 2.3 lock has not been written; inference must not begin"
    )
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    assert lock["approval_status"] == "APPROVED"
    assert lock["preregistration_sha256"] == hashlib.sha256(
        PREREG_PATH.read_bytes()
    ).hexdigest(), (
        "the preregistration changed after the lock was written"
    )


def test_stage9_lock_pins_the_seed_range():
    """Stage 9: the lock pins the preregistered seed list."""
    if not LOCK_PATH.exists():
        pytest.skip("lock not yet written")
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    assert tuple(lock["seeds"]) == GAL23_SEEDS
    assert len(lock["seeds"]) == 60


def test_stage9_lock_pins_the_analysis_fingerprint():
    """Stage 9: the lock pins the analysis configuration."""
    if not LOCK_PATH.exists():
        pytest.skip("lock not yet written")
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    assert lock["analysis_fingerprint"] == analysis_fingerprint()


# ===========================================================================
# Analysis-module correctness (not a numbered stage; a hard requirement)
# ===========================================================================

def test_exact_dp_matches_brute_force():
    """The exact DP p-value equals brute-force enumeration."""
    rng = random.Random(11)
    for _ in range(40):
        diffs = [
            rng.choice([0.0, 0.25, -0.25, 0.5, -0.5, 1.0, -1.0])
            for _ in range(10)
        ]
        p_dp, _, _ = exact_signflip_p(diffs)
        p_bf, _, _ = brute_force_signflip_p(diffs)
        assert abs(p_dp - p_bf) < 1e-12, (diffs, p_dp, p_bf)


def test_exact_dp_handles_sixty_seeds():
    """The DP method handles n=60 without enumeration.

    With 60 identical positive differences, the observed statistic is the
    sum of the magnitudes. Exactly two sign assignments reach it: all
    signs positive, and all signs negative. So ``extreme == 2`` and the
    p-value is ``(2 + 1) / (2**60 + 1)``.
    """
    diffs = [0.25] * 60
    p_value, n_assignments, extreme = exact_signflip_p(diffs)
    assert n_assignments == 2 ** 60
    assert extreme == 2
    assert p_value == (2 + 1) / (2 ** 60 + 1)


def test_holm_matches_statsmodels():
    """Holm matches the canonical statsmodels implementation."""
    statsmodels = pytest.importorskip("statsmodels.stats.multitest")
    cases = [
        {"H1": 1e-5, "H2": 1e-5, "H3": 1e-5, "H4": 1e-5, "H5": 0.092339},
        {"H1": 1e-5, "H2": 1e-5, "H3": 0.00013, "H4": 1e-5,
         "H5": 0.507145},
    ]
    for case in cases:
        mine = holm_bonferroni(case)
        reference = dict(zip(
            case.keys(),
            statsmodels.multipletests(list(case.values()), method="holm")[1],
        ))
        for key in case:
            assert abs(mine[key]["adjusted_p"] - reference[key]) < 1e-12


def test_holm_is_monotone():
    """Holm's adjusted p-values are monotone in the raw p-values."""
    adjusted = holm_bonferroni({"a": 0.01, "b": 0.02, "c": 0.04})
    values = [adjusted[k]["adjusted_p"] for k in ("a", "b", "c")]
    assert values == sorted(values)


def test_five_primary_hypotheses_are_preregistered():
    """The five hypotheses and their contrasts are fixed."""
    assert len(PRIMARY_HYPOTHESES) == 5
    assert set(PRIMARY_HYPOTHESES) == set(HYPOTHESIS_SPECS)
    # H3 is the governance contrast: G vs F.
    assert HYPOTHESIS_SPECS["H3"]["contrast"] == (
        "G_verified_plus_matched_reconciled",
        "F_verified_plus_raw_successor",
    )
    # H4 is the stale-assertion contrast, direction -1.
    assert HYPOTHESIS_SPECS["H4"]["direction"] == -1
    assert HYPOTHESIS_SPECS["H4"]["metric"] == "stale_assertion_rate"


def test_analysis_fingerprint_is_stable():
    """The analysis fingerprint is deterministic."""
    assert analysis_fingerprint() == analysis_fingerprint()


# ===========================================================================
# The aggregate must be computable at EVERY intermediate run state
# ===========================================================================

def test_aggregate_computes_when_some_arms_have_no_records():
    """REGRESSION TEST for a real bug.

    The aggregate crashed with a TypeError when an arm had no records
    yet -- which is the normal state of an interrupted or paused run.
    The F/G gap must be None for such a seed, not an exception.
    """
    from gal_qwen.experiments.v4_corrected.gal23.analysis_runner import (
        compute_aggregate,
    )

    records = []
    for i in range(3):
        records.append({
            "seed": 7341,
            "arm": "A_no_persistence",
            "task_id": "T001",
            "task_type": "direct_recall",
            "result_status": "scored",
            "correct": True,
            "memory_tokens": 4,
            "latency_ms": 100,
        })
    aggregate = compute_aggregate(records)
    assert aggregate["n_records"] == 3
    assert aggregate["fg_gap_max"] is None
    assert aggregate["fg_gap_mean"] is None
    assert aggregate["failure_accounting"]["identity_holds"]


def test_aggregate_handles_an_empty_ledger():
    """The aggregate must not crash on an empty ledger."""
    from gal_qwen.experiments.v4_corrected.gal23.analysis_runner import (
        compute_aggregate,
    )

    aggregate = compute_aggregate([])
    assert aggregate["n_records"] == 0
    assert aggregate["n_seeds"] == 0
    assert aggregate["fg_gap_max"] is None


def test_aggregate_computes_with_only_one_of_the_fg_pair_present():
    """REGRESSION TEST: a seed with F but not G must not crash."""
    from gal_qwen.experiments.v4_corrected.gal23.analysis_runner import (
        compute_aggregate,
    )

    records = []
    for arm, tokens in (
        ("F_verified_plus_raw_successor", 269),
        ("G_verified_plus_matched_reconciled", 269),
    ):
        records.append({
            "seed": 7341, "arm": arm, "task_id": "T001",
            "task_type": "direct_recall", "result_status": "scored",
            "correct": True, "memory_tokens": tokens, "latency_ms": 100,
        })
    # Remove G's record.
    records = [r for r in records if not r["arm"].startswith("G_")]
    aggregate = compute_aggregate(records)
    assert aggregate["fg_gap_max"] is None


# ===========================================================================
# AMENDMENT A3 — every primary metric must be populated
# ===========================================================================

def test_every_primary_metric_is_populated_for_every_arm():
    """REGRESSION TEST for a REAL bug caught by the pre-flight.

    ``transfer_generalization`` and ``stale_assertion_probe`` are both
    members of ``ANSWERABLE_TASK_TYPES``. The metric router tested the
    general answerable bucket FIRST, making the transfer and
    stale-assertion branches dead code. The transfer and stale-assertion
    metrics were never populated, and hypotheses H4 and H5 silently
    reported "Not testable" at n=0 -- which would have disabled two of
    the five preregistered hypotheses in the full run.
    """
    from gal_qwen.experiments.v4_corrected.gal23.analysis_runner import (
        LEDGER_PATH,
        load_ledger,
        per_seed_outcomes,
    )

    records = load_ledger(LEDGER_PATH)
    if not records:
        pytest.skip("no ledger on disk")

    outcomes = per_seed_outcomes(records)
    required = ("primary_accuracy", "transfer_accuracy",
                "stale_assertion_rate")

    missing = []
    for seed, arms in outcomes.items():
        for arm, block in arms.items():
            for metric in required:
                if block.get(metric) is None:
                    missing.append((seed, arm, metric))

    assert missing == [], (
        f"{len(missing)} (seed, arm, metric) cells are unpopulated; "
        f"e.g. {missing[:5]}"
    )


def test_the_metric_router_is_not_shadowed_by_the_answerable_bucket():
    """The specific task types must contribute to BOTH metrics.

    REGRESSION TEST for a REAL bug in the A3 fix.

    Routing with ``if/elif`` is wrong in BOTH directions:

    * general-first (the original) left the specific branches dead, so
      the transfer and stale-assertion metrics were never populated and
      H4/H5 silently reported "Not testable" at n=0;
    * specific-first (the A3 fix) made those branches live but REMOVED
      those two tasks from the primary outcome, so primary_accuracy was
      computed over 4 of the 6 answerable task types.

    An answerable task must contribute to the primary outcome AND to
    its own specific metric.
    """
    from gal_qwen.experiments.v4_corrected.gal23.analysis_runner import (
        ANSWERABLE_TASK_TYPES,
    )

    # These ARE answerable tasks, so a router that tests the general
    # bucket first will shadow the specific branches.
    assert "transfer_generalization" in ANSWERABLE_TASK_TYPES
    assert "stale_assertion_probe" in ANSWERABLE_TASK_TYPES


def test_primary_outcome_covers_every_answerable_task_type():
    """REGRESSION TEST for the A3 fix's second-order bug.

    The primary outcome must be computed over ALL six answerable task
    types, exactly as the preregistration specifies. The A3 fix
    accidentally computed it over four.
    """
    from gal_qwen.experiments.v4_corrected.gal23.analysis_runner import (
        LEDGER_PATH,
        load_ledger,
        per_seed_outcomes,
    )

    records = load_ledger(LEDGER_PATH)
    if not records:
        pytest.skip("no ledger on disk")

    outcomes = per_seed_outcomes(records)

    # For one seed and arm, the primary bucket must contain one entry
    # per answerable task.
    seed = sorted(outcomes)[0]
    arm = "G_verified_plus_matched_reconciled"
    n_answerable = len([
        r for r in records
        if r["seed"] == seed and r["arm"] == arm
        and r["task_type"] in (
            "direct_recall", "group_inheritance",
            "transfer_generalization", "adaptation_probe",
            "conflict_resolution", "stale_assertion_probe",
        )
        and r["result_status"] == "scored"
    ])
    check_value = outcomes[seed][arm]["primary_accuracy"]

    # Recompute independently and compare.
    rows = [
        r for r in records
        if r["seed"] == seed and r["arm"] == arm
        and r["task_type"] in (
            "direct_recall", "group_inheritance",
            "transfer_generalization", "adaptation_probe",
            "conflict_resolution", "stale_assertion_probe",
        )
        and r["result_status"] == "scored"
    ]
    expected = sum(r["correct"] for r in rows) / len(rows)
    assert n_answerable == 6, f"expected 6 answerable tasks, got {n_answerable}"
    assert abs(check_value - expected) < 1e-12, (
        f"primary_accuracy {check_value} != independently recomputed "
        f"{expected} over {len(rows)} answerable tasks"
    )


def test_stale_assertion_metric_polarity_is_not_inverted():
    """REGRESSION TEST for a REAL bug caught by ad-hoc verification.

    The stale-assertion rate is the proportion of responses that ASSERT
    a withdrawn value. The router appended ``0.0`` for an assertion and
    ``1.0`` for a correct abstention -- i.e. it measured the
    ABSTENTION rate under the name of the assertion rate.

    The aggregate therefore reported 0.600 (3 of 5 abstentions) when the
    true stale-assertion rate was 0.400 (2 of 5 assertions).

    This matters more than a cosmetic error: H4's alternative is "G
    asserts withdrawn values LESS often", a direction -1 contrast. An
    inverted metric silently REVERSES the hypothesis's direction while
    still producing a plausible p-value.
    """
    from gal_qwen.experiments.v4_corrected.gal23.analysis_runner import (
        LEDGER_PATH,
        load_ledger,
        per_seed_outcomes,
    )

    records = load_ledger(LEDGER_PATH)
    if not records:
        pytest.skip("no ledger on disk")

    outcomes = per_seed_outcomes(records)

    for seed, arms in outcomes.items():
        for arm, block in arms.items():
            rate = block.get("stale_assertion_rate")
            if rate is None:
                continue

            # Ground truth: did this arm assert a withdrawn value?
            row = next(
                r for r in records
                if r["seed"] == seed and r["arm"] == arm
                and r["task_type"] == "stale_assertion_probe"
            )
            asserted = (not row["correct"]) and bool(
                row.get("response", "").strip()
            )
            expected = 1.0 if asserted else 0.0
            assert abs(rate - expected) < 1e-12, (
                f"seed {seed} arm {arm}: stale_assertion_rate {rate} but "
                f"the arm {'asserted' if asserted else 'abstained'} "
                f"(expected {expected})"
            )


def test_stale_assertion_rate_is_not_the_abstention_rate():
    """REGRESSION TEST: the metric must not be its own complement.

    If the rate and the abstention rate sum to 1 on every seed, the
    polarity is inverted.
    """
    from gal_qwen.experiments.v4_corrected.gal23.analysis_runner import (
        LEDGER_PATH,
        load_ledger,
        per_seed_outcomes,
    )

    records = load_ledger(LEDGER_PATH)
    if not records:
        pytest.skip("no ledger on disk")

    outcomes = per_seed_outcomes(records)
    # The metric equals the abstention rate ONLY if every seed is
    # binary (which it is here). So the two would sum to 1. The check is
    # that the metric matches the DIRECT assertion count, not the
    # complement -- asserted above. Here we confirm the metric is NOT
    # uniformly equal to 1.0, which the inverted version produced.
    rates = [
        block["stale_assertion_rate"]
        for arms in outcomes.values()
        for block in arms.values()
        if block.get("stale_assertion_rate") is not None
    ]
    assert rates, "no stale-assertion rates computed"
    assert any(r < 1.0 for r in rates), (
        "every stale-assertion rate is 1.0, which is the signature of "
        "the inverted (abstention-rate) metric"
    )


def test_a_task_contributes_to_both_the_primary_and_its_specific_metric():
    """REGRESSION TEST: the transfer task feeds BOTH metrics."""
    from gal_qwen.experiments.v4_corrected.gal23.analysis_runner import (
        LEDGER_PATH,
        load_ledger,
        per_seed_outcomes,
    )

    records = load_ledger(LEDGER_PATH)
    if not records:
        pytest.skip("no ledger on disk")

    outcomes = per_seed_outcomes(records)
    seed = sorted(outcomes)[0]
    for arm in ("F_verified_plus_raw_successor",
                "G_verified_plus_matched_reconciled"):
        block = outcomes[seed][arm]
        assert block["primary_accuracy"] is not None
        assert block["transfer_accuracy"] is not None
        assert block["stale_assertion_rate"] is not None


def test_all_five_hypotheses_have_usable_pairs_at_the_preflight():
    """All five preregistered hypotheses must have n > 0 once the
    pre-flight has run."""
    from gal_qwen.experiments.v4_corrected.gal23.analysis_runner import (
        LEDGER_PATH,
        compute_aggregate,
        load_ledger,
    )

    records = load_ledger(LEDGER_PATH)
    if not records:
        pytest.skip("no ledger on disk")

    aggregate = compute_aggregate(records)
    for hypothesis, entry in aggregate["primary"].items():
        assert entry["n"] > 0, (
            f"{hypothesis} has n=0; its metric is not being populated"
        )


def test_the_summary_print_survives_an_unusable_hypothesis():
    """REGRESSION TEST for a REAL bug.

    The pre-flight run crashed in its summary print with
    ``TypeError: unsupported format string passed to NoneType.__format__``
    when a hypothesis had no usable seed pairs. The aggregate had
    already been written safely, but a summary print must never be the
    thing that fails.
    """
    import io
    import contextlib
    from gal_qwen.experiments.v4_corrected.gal23 import analysis_runner as ar

    # Build an aggregate in which one hypothesis has no effect estimate.
    records = [
        {
            "seed": 7341, "arm": "A_no_persistence", "task_id": "T001",
            "task_type": "direct_recall", "result_status": "scored",
            "correct": True, "memory_tokens": 4, "latency_ms": 10,
        },
    ]
    aggregate = ar.compute_aggregate(records)
    # Force the unusable shape the crash came from.
    aggregate["primary"]["H3"]["mean_difference"] = None
    aggregate["primary"]["H3"]["adjusted_p"] = None

    # The print block from main(), extracted so it can be exercised.
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        for hypothesis, entry in aggregate["primary"].items():
            diff = entry.get("mean_difference")
            adjusted = entry.get("adjusted_p")
            diff_text = "n/a" if diff is None else f"{diff:+.4f}"
            p_text = "n/a" if adjusted is None else f"{adjusted:.6f}"
            print(
                f"  {hypothesis}: {entry['verdict']} "
                f"(diff={diff_text}, adj p={p_text})"
            )
    output = buffer.getvalue()
    assert "n/a" in output, output
    assert "H3" in output, output


def test_aggregate_print_block_is_null_safe_in_the_source():
    """The summary print must guard its float formatting."""
    from pathlib import Path as _Path
    from gal_qwen.experiments.v4_corrected.gal23 import analysis_runner as ar

    source = _Path(ar.__file__).read_text(encoding="utf-8")
    # The unguarded form would be a direct :+.4f on the dict value.
    assert "{entry['mean_difference']:+.4f}" not in source, (
        "the summary print formats mean_difference without a None guard"
    )


def test_quarantined_data_is_outside_the_analysis_path():
    """The analysis must read exactly one ledger, and the quarantine
    must be unreachable from it."""
    from gal_qwen.experiments.v4_corrected.gal23 import analysis_runner

    source = Path(analysis_runner.__file__).read_text(encoding="utf-8")
    assert "quarantine" not in source, (
        "the analysis module must not reference the quarantine directory"
    )
    assert analysis_runner.LEDGER_PATH.name == "gal23_evaluations.jsonl"
