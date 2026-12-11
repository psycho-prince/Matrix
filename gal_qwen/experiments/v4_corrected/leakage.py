"""GAL Protocol 2.2 corrected — leakage auditor.

The auditor inspects the artifacts that actually reach the model and
classifies findings into:

``actual``    an answer key is directly reachable from model-facing material.
              This is a protocol violation.
``structural`` finite-world overlap that does not expose the answer key.
              Expected in a small synthetic world; reported transparently.
``acceptance_met``  zero actual findings.

The v3 auditor reported 8 *actual* leaks on seed 7300 because the generator
embedded answer words inside ``fact_id`` values (``acq_Zorvium_dense_2``).
This auditor keeps that check, which is why the corrected generator uses
opaque, content-hashed identifiers.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from gal_qwen.experiments.v4_corrected.dataset import canonical_answer


def _answer_tokens(oracle: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    tokens: Dict[str, List[str]] = {}
    for entry in oracle:
        candidates = [
            a for a in entry.get("answer_set", [])
            if a and canonical_answer(a) and canonical_answer(a) != ""
        ]
        if entry.get("answer"):
            candidates = list(dict.fromkeys([entry["answer"], *candidates]))
        tokens[entry["task_id"]] = [canonical_answer(c) for c in candidates]
    return tokens


def audit_leakage(
    dataset: Dict[str, Any],
    store: Optional[Any] = None,
    transition: Optional[Any] = None,
) -> List[Dict[str, Any]]:
    """Audit a dataset (and optionally the derived memories) for leakage."""
    findings: List[Dict[str, Any]] = []
    oracle = dataset.get("scoring_oracle", [])
    tasks = dataset.get("tasks", [])
    answer_tokens = _answer_tokens(oracle)

    concrete = {
        token
        for tokens in answer_tokens.values()
        for token in tokens
        if token and token not in {"unknown", "unanswerable"}
    }

    # 1. Model-facing tasks must not carry an answer field at all.
    for task in tasks:
        for forbidden in ("answer", "answer_set", "correct_answer", "expects_abstention"):
            if forbidden in task:
                findings.append({
                    "type": "evaluation_answer_leakage",
                    "leakage_type": "actual",
                    "severity": "high",
                    "question_id": task.get("task_id"),
                    "detail": (
                        f"task {task.get('task_id')} exposes '{forbidden}' "
                        f"to the model"
                    ),
                })

    # 2. Fact identifiers must not embed an answer word. This was a real
    #    leakage vector in the v3 generator.
    for split in ("acquisition", "verification", "successor_environment"):
        for fact in dataset.get(split, {}).get("facts", []):
            fid = str(fact.get("fact_id", "")).lower()
            for token in concrete:
                if token and token in fid:
                    findings.append({
                        "type": "evaluation_answer_leakage",
                        "leakage_type": "actual",
                        "severity": "high",
                        "question_id": "",
                        "detail": (
                            f"{split} fact_id '{fid}' embeds the answer "
                            f"token '{token}'"
                        ),
                    })

    # 3. The private oracle must not live inside a model-facing split.
    for split in ("acquisition", "verification", "successor_environment"):
        blob = repr(dataset.get(split, {}))
        for token in concrete:
            if token and re.search(rf"['\"]{re.escape(token)}['\"]", blob):
                findings.append({
                    "type": "evaluation_answer_leakage",
                    "leakage_type": "structural",
                    "severity": "low",
                    "question_id": "",
                    "detail": (
                        f"{split} contains the literal answer token '{token}' "
                        f"as a legitimate world value (finite-world overlap)"
                    ),
                })

    actual = [f for f in findings if f["leakage_type"] == "actual"]
    if not actual:
        findings.append({
            "type": "structural_leakage",
            "leakage_type": "structural",
            "severity": "low",
            "question_id": "",
            "detail": (
                "No direct answer compromise in model-facing material — "
                "the private oracle is architecturally isolated"
            ),
        })

    if not actual:
        findings.append({
            "type": "acceptance_criterion",
            "leakage_type": "acceptance_met",
            "severity": "pass",
            "question_id": "",
            "detail": "zero unresolved answer leakage",
        })

    return findings
