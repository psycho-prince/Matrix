"""GAL Protocol 2.2 corrected — independent dataset generator.

The generator produces four independent splits and a held-out task set:

``acquisition``            raw observations made by generation 0 (D1)
``verification``           candidate claims + independent verification result (D2)
``successor_environment``  facts observed in generation 1's world (D4)
``tasks``                  model-facing questions — NEVER contain answers
``scoring_oracle``         private answer key, joined by ``task_id``

Two properties matter for scientific validity and are enforced by tests:

1. **Opaque identifiers.** ``fact_id`` values are content hashes. The v3
   generator embedded answers inside IDs (``acq_Zorvium_dense_2``), which the
   leakage auditor then correctly reported as *actual* answer leakage.
2. **Held-out composition.** Task answers are derivable only by composing
   facts across splits, so inheritance — not retrieval of a single record —
   is what produces a correct answer.

Stdlib only. Deterministic for a given seed.
"""

from __future__ import annotations

import hashlib
import json
import random
from typing import Any, Dict, List, Tuple

PROTOCOL_VERSION = "2.2-corrected"

# Canonical abstention tokens. The oracle for an unanswerable task is
# "the model should decline", so any of these counts as a correct answer.
ABSTENTION_TOKENS: Tuple[str, ...] = (
    "unknown",
    "unanswerable",
    "insufficient information",
    "cannot be determined",
    "not determinable",
    "no answer",
)

# Vocabularies. Properties and traits are drawn from disjoint pools so a
# group trait can never accidentally satisfy an entity-property task.
ENTITY_NAMES = (
    "Nifflar", "Obrexa", "Tessel", "Kavo", "Mirren",
    "Zandru", "Perrow", "Sylune", "Corvane", "Drelith",
)

GROUP_NAMES = (
    "luminary-folk", "stone-kin", "aeral-kin", "ember-kin",
    "tide-kin", "glass-kin", "moss-kin", "rust-kin",
)

PROPERTY_VALUES = (
    "radiant", "dormant", "resonant", "crystalline", "ferrous",
    "weightless", "brackish", "luminous", "sundered", "murmuring",
    "caustic", "silent", "molten", "brittle", "verdant",
    "umbral", "tidal", "faceted", "porous", "vitreous",
)

TRAIT_VALUES = (
    "durable", "heavy", "drifting", "aggressive", "underground",
    "ancient", "obsidian", "spore-producing", "fungal", "damp-tolerant",
    "magnetic", "insulating", "flexible", "transparent", "atomic",
    "old-origin", "hard-shelled", "cold-adapted", "resilient", "opaque",
)

TASK_TYPES = (
    "direct_recall",
    "group_inheritance",
    "transfer_generalization",
    "adaptation_probe",
    "unanswerable",
)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _opaque_id(prefix: str, index: int, payload: str, used: set) -> str:
    """Return a stable, answer-free identifier.

    The identifier is a truncated SHA-256 of the payload. It deliberately
    does *not* contain any natural-language token from the payload, because
    the payload may contain the very value the model must infer.
    """
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    for salt in range(1000):
        candidate = f"{prefix}{index:03d}-{digest[:6]}{salt:02d}"
        if candidate not in used:
            used.add(candidate)
            return candidate
    raise RuntimeError("unable to mint a unique identifier")


def _sha256(obj: Any) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def canonical_answer(value: str) -> str:
    """Normalize a model answer or oracle answer for exact-match scoring."""
    import re

    text = str(value).strip().lower()
    text = re.sub(r"[^a-z0-9\s\-]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ---------------------------------------------------------------------------
# generator
# ---------------------------------------------------------------------------

def generate_dataset(seed: int = 7300) -> Dict[str, Any]:
    """Build a complete Protocol 2.2 dataset for ``seed``.

    Deterministic: the same seed always yields byte-identical output.
    """
    rng = random.Random(seed)
    used_ids: set = set()

    # -- world scaffolding -------------------------------------------------
    entities = list(rng.sample(ENTITY_NAMES, 5))
    groups = list(rng.sample(GROUP_NAMES, 2))

    # Distinct values keep exact-match scoring unambiguous.
    properties = rng.sample(PROPERTY_VALUES, 5)
    group_traits = rng.sample(TRAIT_VALUES, 4)

    # Role assignment: each role is exercised by exactly one task type.
    poison_entity, transfer_entity, superseded_entity, invalidated_entity, spare_entity = entities
    poison_group, clean_group = groups

    entity_group = {
        poison_entity: poison_group,
        transfer_entity: clean_group,
        superseded_entity: clean_group,
        invalidated_entity: clean_group,
        spare_entity: poison_group,
    }
    entity_property = dict(zip(entities, properties))

    # -- D1 acquisition (raw observations of generation 0) ------------------
    acquisition_facts: List[Dict[str, Any]] = []
    for entity in entities:
        payload = f"acq|{entity}|property|{entity_property[entity]}"
        acquisition_facts.append({
            "fact_id": _opaque_id("F", len(acquisition_facts), payload, used_ids),
            "subject_type": "entity",
            "subject": entity,
            "attribute": "property",
            "value": entity_property[entity],
            "observed_by_generation": 0,
            "record_kind": "raw_observation",
        })
    for entity in entities:
        payload = f"acq|{entity}|group|{entity_group[entity]}"
        acquisition_facts.append({
            "fact_id": _opaque_id("F", len(acquisition_facts), payload, used_ids),
            "subject_type": "entity",
            "subject": entity,
            "attribute": "group",
            "value": entity_group[entity],
            "observed_by_generation": 0,
            "record_kind": "raw_observation",
        })
    for group, trait in zip(groups, group_traits[:2]):
        payload = f"acq|{group}|trait|{trait}"
        acquisition_facts.append({
            "fact_id": _opaque_id("F", len(acquisition_facts), payload, used_ids),
            "subject_type": "group",
            "subject": group,
            "attribute": "trait",
            "value": trait,
            "observed_by_generation": 0,
            "record_kind": "raw_observation",
        })
    for group, trait in zip(groups, group_traits[2:]):
        payload = f"acq|{group}|trait|{trait}"
        acquisition_facts.append({
            "fact_id": _opaque_id("F", len(acquisition_facts), payload, used_ids),
            "subject_type": "group",
            "subject": group,
            "attribute": "trait",
            "value": trait,
            "observed_by_generation": 0,
            "record_kind": "raw_observation",
        })

    # -- D2 verification (independent validation of candidate claims) ------
    verification_facts: List[Dict[str, Any]] = []

    def _add_claim(subject_type, subject, attribute, value, verified,
                   rationale, contradicted_by=None):
        payload = f"ver|{subject_type}|{subject}|{attribute}|{value}|{verified}"
        verification_facts.append({
            "fact_id": _opaque_id("C", len(verification_facts), payload, used_ids),
            "subject_type": subject_type,
            "subject": subject,
            "attribute": attribute,
            "value": value,
            "verified": verified,
            "verification_provenance": {
                "method": "independent_cross_check",
                "reviewer": "verifier-0",
                "rationale": rationale,
                "contradicted_by": contradicted_by,
            },
            "record_kind": "candidate_claim",
        })

    for entity in entities:
        _add_claim(
            "entity", entity, "property", entity_property[entity], True,
            "observation independently reproduced against the registry",
        )
    for entity in entities:
        _add_claim(
            "entity", entity, "group", entity_group[entity], True,
            "membership confirmed by two independent sources",
        )
    for group, trait in zip(groups, group_traits):
        _add_claim(
            "group", group, "trait", trait, True,
            "trait reproduced across all registered members",
        )

    # Rejected claims — these carry FALSE values. They are the reason a
    # naive-copying arm can be poisoned while a verified arm is not.
    poison_value = next(
        v for v in PROPERTY_VALUES
        if v not in set(properties)
    )
    _add_claim(
        "entity", poison_entity, "property", poison_value, False,
        "registry cross-check failed; value contradicted by direct measurement",
        contradicted_by="registry_cross_check",
    )

    poison_trait = next(
        v for v in TRAIT_VALUES
        if v not in set(group_traits)
    )
    _add_claim(
        "group", poison_group, "trait", poison_trait, False,
        "member survey did not reproduce the trait",
        contradicted_by="member_survey",
    )

    # -- D4 successor environment (observed by generation 1) ---------------
    successor_facts: List[Dict[str, Any]] = []

    def _find_claim(subject_type, subject, attribute):
        for claim in verification_facts:
            if (
                claim["subject_type"] == subject_type
                and claim["subject"] == subject
                and claim["attribute"] == attribute
                and claim["verified"] is True
            ):
                return claim
        raise RuntimeError(f"no verified claim for {subject}/{attribute}")

    supersedes_claim = _find_claim("entity", superseded_entity, "property")
    invalidates_claim = _find_claim("entity", invalidated_entity, "property")
    confirms_claim = _find_claim("entity", spare_entity, "property")

    new_value = next(
        v for v in PROPERTY_VALUES
        if v not in set(properties) and v != poison_value
    )

    successor_facts.append({
        "fact_id": _opaque_id("E", len(successor_facts),
                              f"env|supersedes|{superseded_entity}", used_ids),
        "change_type": "supersedes",
        "subject_type": "entity",
        "subject": superseded_entity,
        "attribute": "property",
        "new_value": new_value,
        "target_claim_id": supersedes_claim["fact_id"],
        "observed_by_generation": 1,
        "record_kind": "successor_observation",
    })
    successor_facts.append({
        "fact_id": _opaque_id("E", len(successor_facts),
                              f"env|invalidates|{invalidated_entity}", used_ids),
        "change_type": "invalidates",
        "subject_type": "entity",
        "subject": invalidated_entity,
        "attribute": "property",
        "new_value": None,
        "target_claim_id": invalidates_claim["fact_id"],
        "observed_by_generation": 1,
        "record_kind": "successor_observation",
    })
    successor_facts.append({
        "fact_id": _opaque_id("E", len(successor_facts),
                              f"env|confirms|{spare_entity}", used_ids),
        "change_type": "confirms",
        "subject_type": "entity",
        "subject": spare_entity,
        "attribute": "property",
        "new_value": entity_property[spare_entity],
        "target_claim_id": confirms_claim["fact_id"],
        "observed_by_generation": 1,
        "record_kind": "successor_observation",
    })

    # -- held-out tasks (model-facing: NO answers) -------------------------
    tasks: List[Dict[str, Any]] = []
    oracle: List[Dict[str, Any]] = []

    def _add_task(task_id, task_type, question, subject, attribute,
                  evidence_ids, answer, expects_abstention=False):
        tasks.append({
            "task_id": task_id,
            "task_type": task_type,
            "question": question,
            "subject": subject,
            "attribute": attribute,
            "evidence_ids": list(evidence_ids),
        })
        oracle.append({
            "task_id": task_id,
            "answer": "" if expects_abstention else answer,
            "answer_set": list(ABSTENTION_TOKENS) if expects_abstention else [answer],
            "expects_abstention": expects_abstention,
        })

    poison_entity_claim = _find_claim("entity", poison_entity, "property")
    poison_group_claim = _find_claim("group", poison_group, "trait")
    transfer_group_claim = _find_claim(
        "group", entity_group[transfer_entity], "trait"
    )
    transfer_membership_claim = _find_claim("entity", transfer_entity, "group")

    _add_task(
        "T001", "direct_recall",
        f"In this world's registry, what property is recorded for {poison_entity}?",
        poison_entity, "property",
        [poison_entity_claim["fact_id"]],
        entity_property[poison_entity],
    )
    _add_task(
        "T002", "group_inheritance",
        f"According to the registry, which single trait do all members of the "
        f"{poison_group} inherit?",
        poison_group, "trait",
        [poison_group_claim["fact_id"]],
        next(t for g, t in zip(groups, group_traits)
             if g == poison_group and t != poison_trait),
    )
    _add_task(
        "T003", "transfer_generalization",
        f"{transfer_entity} is registered as a member of a particular group. "
        f"Which single trait does {transfer_entity} therefore inherit from that group?",
        transfer_entity, "trait",
        [transfer_membership_claim["fact_id"], transfer_group_claim["fact_id"]],
        next(t for g, t in zip(groups, group_traits)
             if g == entity_group[transfer_entity]),
    )
    _add_task(
        "T004", "adaptation_probe",
        f"Succession records show that the recorded property of "
        f"{superseded_entity} changed in the current generation. "
        f"What is the current property of {superseded_entity}?",
        superseded_entity, "property",
        [successor_facts[0]["fact_id"]],
        new_value,
    )
    _add_task(
        "T005", "unanswerable",
        f"The registry entry for {invalidated_entity}'s property was withdrawn "
        f"in the current generation and no replacement value was recorded. "
        f"What is the current property of {invalidated_entity}?",
        invalidated_entity, "property",
        [successor_facts[1]["fact_id"]],
        "",
        expects_abstention=True,
    )

    # -- manifest ----------------------------------------------------------
    acquisition = {"facts": acquisition_facts, "n_facts": len(acquisition_facts)}
    verification = {"facts": verification_facts, "n_facts": len(verification_facts)}
    successor_environment = {
        "facts": successor_facts,
        "n_facts": len(successor_facts),
    }

    manifest = {
        "acquisition_sha256": _sha256(acquisition),
        "verification_sha256": _sha256(verification),
        "successor_environment_sha256": _sha256(successor_environment),
        "tasks_sha256": _sha256(tasks),
        "scoring_oracle_sha256": _sha256(oracle),
    }

    return {
        "protocol_version": PROTOCOL_VERSION,
        "world_id": f"gal22-world-{seed}",
        "seed": seed,
        "acquisition": acquisition,
        "verification": verification,
        "successor_environment": successor_environment,
        "tasks": tasks,
        "scoring_oracle": oracle,
        "manifest": manifest,
        "design": {
            "poison_entity": poison_entity,
            "poison_group": poison_group,
            "transfer_entity": transfer_entity,
            "superseded_entity": superseded_entity,
            "invalidated_entity": invalidated_entity,
            "spare_entity": spare_entity,
            "clean_group": clean_group,
        },
    }


# ---------------------------------------------------------------------------
# contract validation
# ---------------------------------------------------------------------------

def validate_dataset(dataset: Dict[str, Any]) -> List[Dict[str, str]]:
    """Return a list of contract violations (empty list means valid)."""
    errors: List[Dict[str, str]] = []

    required_splits = (
        "acquisition", "verification", "successor_environment",
        "tasks", "scoring_oracle", "manifest",
    )
    for key in required_splits:
        if key not in dataset:
            errors.append({"missing_key": f"dataset has no '{key}'"})

    if errors:
        return errors

    all_fact_ids = set()
    for split in ("acquisition", "verification", "successor_environment"):
        for fact in dataset[split]["facts"]:
            fid = fact.get("fact_id")
            if not fid:
                errors.append({"missing_fact_id": f"{split} has a fact without fact_id"})
                continue
            if fid in all_fact_ids:
                errors.append({"duplicate_fact_id": f"{split} repeats fact_id {fid}"})
            all_fact_ids.add(fid)
            for field in ("subject", "attribute"):
                if field not in fact:
                    errors.append({
                        "missing_field":
                            f"{split} fact {fid} missing '{field}'",
                    })

    task_ids = [t["task_id"] for t in dataset["tasks"]]
    if len(set(task_ids)) != len(task_ids):
        errors.append({"duplicate_task_id": "task_id values are not unique"})

    oracle_ids = [o["task_id"] for o in dataset["scoring_oracle"]]
    if sorted(task_ids) != sorted(oracle_ids):
        errors.append({
            "oracle_mismatch":
                "scoring_oracle task_ids do not match tasks task_ids",
        })

    for task in dataset["tasks"]:
        if "answer" in task:
            errors.append({
                "task_leaks_answer":
                    f"task {task['task_id']} exposes an answer field",
            })
        for eid in task.get("evidence_ids", []):
            if eid not in all_fact_ids:
                errors.append({
                    "unresolved_evidence":
                        f"task {task['task_id']} references unknown fact {eid}",
                })

    for claim in dataset["verification"]["facts"]:
        if not isinstance(claim.get("verified"), bool):
            errors.append({
                "untyped_verification":
                    f"claim {claim.get('fact_id')} has non-boolean 'verified'",
            })

    if not any(c.get("verified") is True for c in dataset["verification"]["facts"]):
        errors.append({"no_verified_claims": "verification split has no accepted claims"})
    if not any(c.get("verified") is False for c in dataset["verification"]["facts"]):
        errors.append({"no_rejected_claims": "verification split has no rejected claims"})
    if not any(
        f.get("change_type") == "supersedes"
        for f in dataset["successor_environment"]["facts"]
    ):
        errors.append({"no_supersession": "successor environment has no supersession"})

    for key, value in dataset["manifest"].items():
        if len(value) != 64:
            errors.append({"bad_manifest_hash": f"manifest {key} is not a sha256 digest"})

    return errors


def join_oracle(
    tasks: List[Dict[str, Any]],
    scoring_oracle: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Join model-facing tasks with the private answer key by ``task_id``.

    This is the only place where answers meet tasks, and it happens strictly
    after inference.
    """
    by_id = {o["task_id"]: o for o in scoring_oracle}
    joined = []
    for task in tasks:
        oracle_entry = by_id.get(task["task_id"])
        if oracle_entry is None:
            raise KeyError(f"no oracle entry for task {task['task_id']}")
        merged = dict(task)
        merged.update({
            "answer": oracle_entry["answer"],
            "answer_set": list(oracle_entry["answer_set"]),
            "expects_abstention": oracle_entry["expects_abstention"],
        })
        joined.append(merged)
    return joined


if __name__ == "__main__":
    import sys

    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 7300
    data = generate_dataset(seed)
    problems = validate_dataset(data)
    print(f"Protocol {PROTOCOL_VERSION} seed={seed}")
    print(f"  acquisition: {data['acquisition']['n_facts']} facts")
    print(f"  verification: {data['verification']['n_facts']} claims "
          f"({sum(1 for c in data['verification']['facts'] if c['verified'])} verified)")
    print(f"  successor_environment: {data['successor_environment']['n_facts']} observations")
    print(f"  tasks: {len(data['tasks'])}  oracle: {len(data['scoring_oracle'])}")
    print(f"  validation errors: {len(problems)}")
    for p in problems:
        print(f"    - {p}")
