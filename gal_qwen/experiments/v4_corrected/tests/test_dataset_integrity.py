"""Stage 1 — dataset integrity tests for GAL Protocol 2.2 corrected.

These are hard gates: no model inference may run until they pass.
"""

import json

import pytest

from gal_qwen.experiments.v4_corrected.dataset import (
    PROTOCOL_VERSION,
    generate_dataset,
    validate_dataset,
    join_oracle,
)


TASK_TYPES = {
    "direct_recall",
    "group_inheritance",
    "transfer_generalization",
    "adaptation_probe",
    "unanswerable",
}


@pytest.fixture(scope="module")
def dataset():
    return generate_dataset(7300)


def test_validation_reports_no_errors(dataset):
    errors = validate_dataset(dataset)
    assert errors == [], f"dataset contract violations: {errors}"


def test_same_seed_is_deterministic():
    a = generate_dataset(7300)
    b = generate_dataset(7300)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_different_seeds_produce_different_worlds():
    a = generate_dataset(7300)
    b = generate_dataset(7301)
    assert a["world_id"] != b["world_id"]
    assert json.dumps(a["tasks"], sort_keys=True) != json.dumps(b["tasks"], sort_keys=True)


def test_protocol_version_recorded(dataset):
    assert dataset["protocol_version"] == PROTOCOL_VERSION


def test_model_tasks_carry_no_answers(dataset):
    for task in dataset["tasks"]:
        assert "answer" not in task
        assert "answer_set" not in task
        assert "correct_answer" not in task


def test_scoring_oracle_is_complete_and_unique(dataset):
    task_ids = [t["task_id"] for t in dataset["tasks"]]
    oracle_ids = [o["task_id"] for o in dataset["scoring_oracle"]]
    assert len(set(oracle_ids)) == len(oracle_ids)
    assert sorted(task_ids) == sorted(oracle_ids)


def test_join_oracle_links_by_task_id(dataset):
    joined = join_oracle(dataset["tasks"], dataset["scoring_oracle"])
    assert len(joined) == len(dataset["tasks"])
    by_id = {o["task_id"]: o for o in dataset["scoring_oracle"]}
    for item in joined:
        assert item["answer"] == by_id[item["task_id"]]["answer"]


def test_every_task_type_is_represented(dataset):
    seen = {t["task_type"] for t in dataset["tasks"]}
    assert seen == TASK_TYPES, f"missing task types: {TASK_TYPES - seen}"


def test_fact_ids_are_opaque_not_answer_bearing(dataset):
    """fact_id must not embed the answer word — that was a real leakage vector."""
    answers = set()
    for entry in dataset["scoring_oracle"]:
        answers.update(a.lower() for a in entry["answer_set"] if a.strip())
    assert answers, "oracle has no concrete answers to check"
    for split in ("acquisition", "verification", "successor_environment"):
        for fact in dataset[split]["facts"]:
            fid = fact["fact_id"].lower()
            for answer in answers:
                assert answer not in fid, f"{split} fact_id {fid} embeds answer {answer}"


def test_manifest_hashes_match_split_contents(dataset):
    import hashlib

    for split, key in (
        ("acquisition", "acquisition_sha256"),
        ("verification", "verification_sha256"),
        ("successor_environment", "successor_environment_sha256"),
        ("tasks", "tasks_sha256"),
    ):
        payload = json.dumps(dataset[split], sort_keys=True)
        expected = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        assert dataset["manifest"][key] == expected
        assert len(expected) == 64


def test_verification_split_contains_both_accepted_and_rejected(dataset):
    facts = dataset["verification"]["facts"]
    assert any(f["verified"] is True for f in facts), "no accepted claims to inherit"
    assert any(f["verified"] is False for f in facts), "no rejected claims — D vs C cannot differ"


def test_successor_environment_contains_a_supersession(dataset):
    env = dataset["successor_environment"]["facts"]
    assert any(f.get("change_type") == "supersedes" for f in env), (
        "no environmental change — E cannot differ from D"
    )


def test_adaptation_probe_matches_a_superseded_fact(dataset):
    env_ids = {
        f["fact_id"]
        for f in dataset["successor_environment"]["facts"]
        if f.get("change_type") == "supersedes"
    }
    probes = [t for t in dataset["tasks"] if t["task_type"] == "adaptation_probe"]
    assert probes, "no adaptation probe task"
    for task in probes:
        assert set(task["evidence_ids"]) & env_ids, (
            f"adaptation probe {task['task_id']} has no successor-evidence link"
        )
