"""Regression tests for v3 leakage auditing against the real runner boundary."""

from gal_qwen.datasets.generator_v3 import generate_protocol_2_1_v3
from gal_qwen.datasets.leakage_auditor_v3 import detect_leakage_v3
from gal_qwen.datasets.validation_v3 import validate_dataset
import gal_qwen.experiments.five_arm_runner_v3_corrected as runner_v3
from gal_qwen.experiments.five_arm_runner_v3_corrected import (
    _build_adaptation_context,
    _build_verified_context,
    _make_tasks,
)


def _audit(dataset, tasks=None):
    return detect_leakage_v3(
        dataset["acquisition"],
        dataset["verification"],
        dataset["evaluation"],
        dataset["model_tasks"] if tasks is None else tasks,
    )


def _actual(findings):
    return [finding for finding in findings if finding["leakage_type"] == "actual"]


def test_generated_seed_set_has_no_direct_oracle_leaks():
    for seed in range(7301, 7311):
        dataset = generate_protocol_2_1_v3(seed)
        assert validate_dataset(dataset) == []
        assert _actual(_audit(dataset)) == [], f"leak at seed {seed}"


def test_answer_in_legitimate_memory_is_not_oracle_leakage():
    dataset = generate_protocol_2_1_v3(7301)
    answer = dataset["evaluation"]["ground_truth"][0]["answer"]
    dataset["verification"]["facts"].append({"trait": answer, "group_id": "known-group"})
    assert _actual(_audit(dataset)) == []


def test_hidden_evidence_path_is_not_forwarded_or_counted_as_leakage():
    dataset = generate_protocol_2_1_v3(7301)
    task = dict(dataset["model_tasks"][0])
    answer = dataset["evaluation"]["ground_truth"][0]["answer"]
    task["evidence_path"] = [f"legacy_fact_id_{answer}"]
    assert _make_tasks([task])[0] == {
        "question_id": task["question_id"],
        "question": task["question"],
    }
    assert _actual(_audit(dataset, [task])) == []


def test_answer_in_forwarded_question_is_reported():
    dataset = generate_protocol_2_1_v3(7301)
    task = dict(dataset["model_tasks"][0])
    answer = dataset["evaluation"]["ground_truth"][0]["answer"]
    task["question"] += f" The answer is {answer}."
    leaks = _actual(_audit(dataset, [task]))
    assert len(leaks) == 1
    assert leaks[0]["question_id"] == task["question_id"]
    assert leaks[0]["context_inspected"] == "forwarded_question"


def test_answer_from_another_oracle_task_in_question_is_reported():
    dataset = generate_protocol_2_1_v3(7301)
    task = dict(dataset["model_tasks"][0])
    other_oracle = dataset["evaluation"]["ground_truth"][1]
    task["question"] += f" The answer to {other_oracle['question_id']} is {other_oracle['answer']}."
    leaks = _actual(_audit(dataset, [task]))
    assert any(f.get("oracle_question_id") == other_oracle["question_id"] for f in leaks)


def test_answer_key_added_to_model_task_is_reported():
    dataset = generate_protocol_2_1_v3(7301)
    task = dict(dataset["model_tasks"][0])
    task["answer"] = dataset["evaluation"]["ground_truth"][0]["answer"]
    assert any(f["type"] == "oracle_answer_in_task_payload" for f in _actual(_audit(dataset, [task])))


def test_generated_fact_ids_are_opaque_and_deterministic():
    first = generate_protocol_2_1_v3(7301)
    second = generate_protocol_2_1_v3(7301)
    ids = [
        fact["fact_id"]
        for key in ("acquisition", "verification")
        for fact in first[key]["facts"]
    ]
    ids.extend(f["fact_id"] for f in first["sector_climate_facts"])
    ids.extend(f["fact_id"] for f in first["entity_sector_facts"])
    assert len(ids) == len(set(ids))
    assert all(identifier.startswith("F-") for identifier in ids)
    answers = [row["answer"].casefold() for row in first["evaluation"]["ground_truth"]]
    assert all(answer not in identifier.casefold() for answer in answers for identifier in ids)
    paths = [
        path
        for split in ("acquisition", "verification")
        for fact in first[split]["facts"]
        for path in fact.get("evidence_path", [])
    ]
    paths.extend(
        path
        for collection in ("sector_climate_facts", "entity_sector_facts")
        for fact in first[collection]
        for field in ("evidence_path",)
        for path in fact.get(field, [])
    )
    paths.extend(
        cited
        for collection in ("verification", "sector_climate_facts", "entity_sector_facts")
        for fact in (first[collection]["facts"] if isinstance(first[collection], dict) else first[collection])
        for cited in fact.get("validation_provenance", {}).get("evidence_cited", [])
    )
    assert all(answer not in path.casefold() for answer in answers for path in paths)
    assert [f["fact_id"] for f in first["acquisition"]["facts"]] == [
        f["fact_id"] for f in second["acquisition"]["facts"]
    ]


def test_fact_ids_are_not_rendered_into_model_contexts():
    marker = "F-0123456789abcdef"
    verification = {
        "facts": [{
            "fact_id": marker,
            "group_id": "sample-group",
            "trait": "resonant",
            "verified": True,
            "validation_provenance": {"decision": "retained"},
        }]
    }
    verified_context, _ = _build_verified_context(verification)
    adapted_context, _ = _build_adaptation_context(
        verification, {}, [], []
    )
    assert marker not in verified_context
    assert marker not in adapted_context


def test_runner_blocks_leakage_before_any_model_call(monkeypatch, tmp_path):
    dataset = generate_protocol_2_1_v3(7301)
    answer = dataset["evaluation"]["ground_truth"][0]["answer"]
    dataset["model_tasks"][0]["question"] += f" Answer: {answer}."
    monkeypatch.setattr(runner_v3, "generate_protocol_2_1_v3", lambda seed: dataset)
    monkeypatch.setattr(
        runner_v3,
        "_run_ollama",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError("model called before leak gate")
        ),
    )

    result = runner_v3.run_five_arms_seeded(7301, str(tmp_path))

    assert result["error"].startswith("Leakage audit failed:")
    assert any(f["leakage_type"] == "actual" for f in result["leakage_findings"])
    assert list(tmp_path.iterdir()) == []
