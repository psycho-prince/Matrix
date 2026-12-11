"""Acceptance tests for the current Protocol 2.1 v3 dataset contract."""

import hashlib
import json

from gal_qwen.datasets.generator_v3 import generate_protocol_2_1_v3
from gal_qwen.datasets.leakage_auditor_v3 import detect_leakage_v3
from gal_qwen.datasets.validation_v3 import validate_dataset
from gal_qwen.experiments.five_arm_runner_v3_corrected import _make_tasks


def _audit(dataset):
    return detect_leakage_v3(
        dataset["acquisition"], dataset["verification"], dataset["evaluation"],
        dataset["model_tasks"],
    )


def _manifest_hash(payload):
    canonical = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def test_same_seed_produces_identical_dataset_and_manifest():
    first = generate_protocol_2_1_v3(7300)
    second = generate_protocol_2_1_v3(7300)
    assert first == second
    assert validate_dataset(first) == []
    assert first["manifest"] == second["manifest"]


def test_different_seeds_produce_distinct_evaluation_draws():
    first = generate_protocol_2_1_v3(7300)
    second = generate_protocol_2_1_v3(8000)
    assert first["evaluation"]["ground_truth"] != second["evaluation"]["ground_truth"]
    assert len(first["acquisition"]["facts"]) == len(second["acquisition"]["facts"])


def test_model_tasks_do_not_contain_oracle_answers():
    dataset = generate_protocol_2_1_v3(7300)
    assert all("answer" not in task for task in dataset["model_tasks"])
    assert all("answer" in row for row in dataset["scoring_oracle"])
    assert not [f for f in _audit(dataset) if f["leakage_type"] == "actual"]


def test_task_ids_are_unique_and_match_oracle_ids():
    dataset = generate_protocol_2_1_v3(7300)
    task_ids = [task["question_id"] for task in dataset["model_tasks"]]
    oracle_ids = [row["question_id"] for row in dataset["scoring_oracle"]]
    assert len(task_ids) == len(set(task_ids))
    assert set(task_ids) == set(oracle_ids)
    assert len(dataset["evaluation"]["ground_truth"]) == len(set(task_ids))


def test_fact_ids_are_unique_across_memory_splits():
    dataset = generate_protocol_2_1_v3(7300)
    ids = [
        fact["fact_id"]
        for split in ("acquisition", "verification")
        for fact in dataset[split]["facts"]
    ]
    ids.extend(fact["fact_id"] for fact in dataset["sector_climate_facts"])
    ids.extend(fact["fact_id"] for fact in dataset["entity_sector_facts"])
    assert len(ids) == len(set(ids))


def test_manifest_hashes_match_canonical_split_content():
    dataset = generate_protocol_2_1_v3(7300)
    acquisition = {
        "facts": [
            {key: fact[key] for key in ("fact_id", "entity_id", "property")}
            for fact in dataset["acquisition"]["facts"]
        ]
    }
    verification = {
        "facts": [
            {key: fact[key] for key in ("fact_id", "group_id", "trait")}
            for fact in dataset["verification"]["facts"]
        ]
    }
    evaluation = {
        "ground_truth": [
            {key: row[key] for key in ("question_id", "question", "answer")}
            for row in dataset["evaluation"]["ground_truth"]
        ],
        "sector_climate_facts": [
            {key: fact[key] for key in ("fact_id", "sector", "climate")}
            for fact in dataset["sector_climate_facts"]
        ],
        "entity_sector_facts": [
            {key: fact[key] for key in ("fact_id", "entity_id", "sector")}
            for fact in dataset["entity_sector_facts"]
        ],
    }
    manifest = dataset["manifest"]
    assert manifest["acquisition_sha256"] == _manifest_hash(acquisition)
    assert manifest["verification_sha256"] == _manifest_hash(verification)
    assert manifest["evaluation_sha256"] == _manifest_hash(evaluation)


def test_runner_adapter_strips_oracle_and_evidence_metadata():
    dataset = generate_protocol_2_1_v3(7300)
    tasks = _make_tasks(dataset["model_tasks"])
    assert len(tasks) == len(dataset["model_tasks"])
    assert all(set(task) == {"question_id", "question"} for task in tasks)
    assert all("answer" not in task and "evidence_path" not in task for task in tasks)


def test_leakage_auditor_catches_injected_answer_in_any_question():
    dataset = generate_protocol_2_1_v3(7300)
    injected = dict(dataset["model_tasks"][0])
    oracle = dataset["scoring_oracle"][-1]
    injected["question"] += f" The answer is {oracle['answer']}."
    findings = detect_leakage_v3(
        dataset["acquisition"], dataset["verification"], dataset["evaluation"], [injected]
    )
    actual = [finding for finding in findings if finding["leakage_type"] == "actual"]
    assert any(finding.get("oracle_question_id") == oracle["question_id"] for finding in actual)


def test_seeded_datasets_validate_and_have_zero_leaks():
    for seed in range(7301, 7311):
        dataset = generate_protocol_2_1_v3(seed)
        assert validate_dataset(dataset) == [], f"validation failed at seed {seed}"
        assert not [f for f in _audit(dataset) if f["leakage_type"] == "actual"], f"leak at seed {seed}"
