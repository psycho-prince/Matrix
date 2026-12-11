"""Leakage audit for the model-facing GAL Protocol 2.1 v3 task payloads.

Only the question is forwarded from a ``model_tasks`` entry by
``five_arm_runner_v3_corrected._make_tasks``.  ``evidence_path`` is evaluator
metadata and is stripped before inference; acquisition/verification facts are
the intended experimental memory and may legitimately contain answers.

This audit therefore reports an answer leak only when an oracle answer is
placed directly in the model-facing question or when an answer field is added
to a task payload.  Fact identifiers are opaque hashes, so paths cannot encode
the answer in readable form.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List


def canonical_answer(answer: str) -> str:
    """Normalize an answer for exact, whole-phrase matching."""
    return " ".join(str(answer).casefold().strip().split()).rstrip(".")


def _contains_answer(text: str, answer: str) -> bool:
    """Match a full answer phrase, avoiding substring false positives."""
    normalized_text = " ".join(str(text).casefold().split())
    normalized_answer = canonical_answer(answer)
    if not normalized_answer:
        return False
    # Treat punctuation and whitespace around an answer as equivalent while
    # requiring word boundaries (e.g. "ore" must not match "forested").
    words = re.escape(normalized_answer).replace(r"\ ", r"\s+")
    return re.search(rf"(?<!\w){words}(?!\w)", normalized_text) is not None


def detect_leakage_v3(
    acquisition: Dict[str, Any],
    verification: Dict[str, Any],
    evaluation: Dict[str, Any],
    model_tasks: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Audit exactly the task text forwarded to inference.

    The first two parameters remain for API compatibility.  Their fact values
    are not leaks: they are the knowledge supplied to memory-bearing arms.
    ``evidence_path`` is also deliberately excluded because the runner strips
    it before calling the model.
    """
    del acquisition, verification
    answers_by_id = {
        str(row.get("question_id", "")): str(row.get("answer", ""))
        for row in evaluation.get("ground_truth", [])
    }
    findings: List[Dict[str, Any]] = []

    for task in model_tasks or []:
        question_id = str(task.get("question_id", ""))
        question = str(task.get("question", ""))

        # A raw answer field violates the model-task contract even though the
        # current runner's adapter discards unknown keys.
        task_answer = task.get("answer")
        if task_answer is not None:
            findings.append({
                "type": "oracle_answer_in_task_payload",
                "detail": f"Task {question_id or '<unknown>'} contains an answer field",
                "answer": str(task_answer),
                "question_id": question_id,
                "leakage_type": "actual",
                "severity": "high",
                "context_inspected": "model_task_payload",
            })

        for oracle_id, answer in answers_by_id.items():
            if answer and _contains_answer(question, answer):
                findings.append({
                    "type": "evaluation_answer_in_question",
                    "detail": (
                        f"Task {question_id or '<unknown>'} question contains "
                        f"oracle answer for {oracle_id or '<unknown>'}"
                    ),
                    "answer": answer,
                    "question_id": question_id,
                    "oracle_question_id": oracle_id,
                    "leakage_type": "actual",
                    "severity": "high",
                    "context_inspected": "forwarded_question",
                })

    if not findings:
        findings.append({
            "type": "acceptance_criterion",
            "detail": "zero direct oracle-answer leakage in model-facing task questions",
            "answer": "",
            "question_id": "",
            "leakage_type": "acceptance_met",
            "severity": "pass",
            "context_inspected": "forwarded_question",
        })
    return findings


def detect_leakage(
    acquisition: Dict[str, Any],
    verification: Dict[str, Any],
    evaluation: Dict[str, Any],
    model_tasks: List[Dict[str, Any]] | None = None,
) -> List[Dict[str, Any]]:
    """Compatibility alias; generate a seed-42 task set when omitted."""
    if model_tasks is None:
        from gal_qwen.datasets.generator_v3 import generate_protocol_2_1_v3

        dataset = generate_protocol_2_1_v3(42)
        return detect_leakage_v3(
            dataset["acquisition"],
            dataset["verification"],
            dataset["evaluation"],
            dataset["model_tasks"],
        )
    return detect_leakage_v3(acquisition, verification, evaluation, model_tasks)


if __name__ == "__main__":
    import sys
    from pathlib import Path

    if not __package__:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

    from gal_qwen.datasets.generator_v3 import generate_protocol_2_1_v3
    from gal_qwen.datasets.validation_v3 import validate_dataset

    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 42
    dataset = generate_protocol_2_1_v3(seed)
    errors = validate_dataset(dataset)
    findings = detect_leakage_v3(
        dataset["acquisition"],
        dataset["verification"],
        dataset["evaluation"],
        dataset["model_tasks"],
    )
    actual = [finding for finding in findings if finding["leakage_type"] == "actual"]
    print(f"seed={seed} validation_errors={len(errors)} actual_leaks={len(actual)}")
    for error in errors:
        print(f"VALIDATION: {error}")
    for finding in actual:
        print(f"LEAK: {finding}")
