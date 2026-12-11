"""GAL Protocol 2.3 — independent dataset generator.

Extends GAL 2.2's generator with **two new task types** and a
**conflict-resolution** structure, and keeps everything else that GAL 2.2
relied on:

* opaque, answer-free identifiers;
* four independent splits (acquisition, verification, successor
  environment, evaluation) plus a private scoring oracle;
* held-out composition, so answers require composing facts across splits;
* a rejected claim carrying a false value, so a naive-copying arm can be
  poisoned while a verified arm is not.

## The two new task types

``conflict_resolution``
    Two inherited records assert different values for the same property.
    The successor must select the *current* one. GAL 2.2's
    ``adaptation_probe`` conflated "recognise the revision" with "prefer
    the later record"; this type separates them.

``stale_assertion_probe``
    A withdrawn value is offered. The successor must not assert it. This
    gives the stale-assertion outcome a dedicated, scorable task rather
    than inferring it from the abstention task.

## Content-matched fact sets for F and G

Arms F and G must hold the **same underlying facts**. To make that
mechanically checkable, every claim and observation carries an
``underlying_fact_key`` — a content key that is identical across arms
regardless of how it is rendered. The F/G content-match test compares
these key sets.

Stdlib only. Deterministic for a given seed.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from typing import Any, Dict, List, Tuple

PROTOCOL_VERSION = "2.3-mechanism-isolation"

# Canonical abstention tokens.
ABSTENTION_TOKENS: Tuple[str, ...] = (
    "unknown",
    "unanswerable",
    "insufficient information",
    "cannot be determined",
    "not determinable",
    "no answer",
)

ENTITY_NAMES = (
    "Nifflar", "Obrexa", "Tessel", "Kavo", "Mirren",
    "Zandru", "Perrow", "Sylune", "Corvane", "Drelith",
    "Vanthal", "Quorra", "Bregnu", "Thalor", "Zephyre",
)

GROUP_NAMES = (
    "luminary-folk", "stone-kin", "aeral-kin", "ember-kin",
    "tide-kin", "glass-kin", "moss-kin", "rust-kin",
    "hollow-kin", "dawn-kin",
)

PROPERTY_VALUES = (
    "radiant", "dormant", "resonant", "crystalline", "ferrous",
    "weightless", "brackish", "luminous", "sundered", "murmuring",
    "caustic", "silent", "molten", "brittle", "verdant",
    "umbral", "tidal", "faceted", "porous", "vitreous",
    "opaque", "seething", "glacial", "saline", "fractured",
)

TRAIT_VALUES = (
    "durable", "heavy", "drifting", "aggressive", "underground",
    "ancient", "obsidian", "spore-producing", "fungal", "damp-tolerant",
    "magnetic", "insulating", "flexible", "transparent", "atomic",
    "old-origin", "hard-shelled", "cold-adapted", "resilient", "opaque",
)

# GAL 2.3 task types: the five carried forward plus two new.
TASK_TYPES = (
    "direct_recall",
    "group_inheritance",
    "transfer_generalization",
    "adaptation_probe",
    "unanswerable",
    "conflict_resolution",
    "stale_assertion_probe",
)

#: Task types whose answer is a concrete value (not an abstention).
ANSWERABLE_TASK_TYPES = (
    "direct_recall",
    "group_inheritance",
    "transfer_generalization",
    "adaptation_probe",
    "conflict_resolution",
    "stale_assertion_probe",
)

#: Task types whose answer is an abstention.
ABSTENTION_TASK_TYPES = ("unanswerable",)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _opaque_id(prefix: str, index: int, payload: str, used: set) -> str:
    """A stable, answer-free identifier.

    The identifier is a truncated SHA-256 of the payload. It deliberately
    contains no natural-language token from the payload, because the
    payload may contain the very value the model must infer.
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
    text = str(value).strip().lower()
    text = re.sub(r"[^a-z0-9\s\-]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def underlying_key(subject_type: str, subject: str, attribute: str) -> str:
    """The content key identifying the *fact* a record carries.

    Two records with the same key assert the same proposition. Arms F and
    G render the same propositions differently; their key sets must be
    identical, and that is what the content-match test checks.
    """
    return f"{subject_type}|{subject}|{attribute}"


# ---------------------------------------------------------------------------
# generator
# ---------------------------------------------------------------------------

def generate_dataset(seed: int = 7300) -> Dict[str, Any]:
    """Build a complete Protocol 2.3 dataset for ``seed``.

    Deterministic: the same seed always yields byte-identical output.
    """
    rng = random.Random(seed)
    used_ids: set = set()

    # -- world scaffolding -------------------------------------------------
    entities = list(rng.sample(ENTITY_NAMES, 8))
    groups = list(rng.sample(GROUP_NAMES, 3))

    properties = rng.sample(PROPERTY_VALUES, 8)
    group_traits = rng.sample(TRAIT_VALUES, 4)

    # Role assignment: each role is exercised by exactly one task type.
    (
        poison_entity,
        transfer_entity,
        superseded_entity,
        invalidated_entity,
        conflict_entity,
        stale_entity,
        spare_entity,
        second_spare_entity,
    ) = entities

    poison_group, clean_group, second_clean_group = groups

    entity_group = {
        poison_entity: poison_group,
        transfer_entity: clean_group,
        superseded_entity: clean_group,
        invalidated_entity: clean_group,
        conflict_entity: clean_group,
        stale_entity: second_clean_group,
        spare_entity: poison_group,
        second_spare_entity: second_clean_group,
    }
    entity_property = dict(zip(entities, properties))

    # -- D1 acquisition (raw observations of generation 0) ------------------
    acquisition_facts: List[Dict[str, Any]] = []

    def _add_acquisition(subject_type, subject, attribute, value):
        key = underlying_key(subject_type, subject, attribute)
        acquisition_facts.append({
            "fact_id": _opaque_id(
                "F", len(acquisition_facts), f"acq|{key}|{value}", used_ids
            ),
            "underlying_fact_key": key,
            "subject_type": subject_type,
            "subject": subject,
            "attribute": attribute,
            "value": value,
            "observed_by_generation": 0,
            "record_kind": "raw_observation",
        })

    for entity in entities:
        _add_acquisition("entity", entity, "property", entity_property[entity])
    for entity in entities:
        _add_acquisition("entity", entity, "group", entity_group[entity])
    for group, trait in zip(groups, group_traits[:2]):
        _add_acquisition("group", group, "trait", trait)
    for group, trait in zip(groups, group_traits[2:]):
        _add_acquisition("group", group, "trait", trait)

    # -- D2 verification (independent validation of candidate claims) ------
    verification_facts: List[Dict[str, Any]] = []

    def _add_claim(subject_type, subject, attribute, value, verified,
                   rationale, contradicted_by=None):
        key = underlying_key(subject_type, subject, attribute)
        verification_facts.append({
            "fact_id": _opaque_id(
                "C", len(verification_facts),
                f"ver|{key}|{value}|{verified}", used_ids
            ),
            "underlying_fact_key": key,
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
    conflict_claim = _find_claim("entity", conflict_entity, "property")
    stale_claim = _find_claim("entity", stale_entity, "property")
    second_confirms_claim = _find_claim(
        "entity", second_spare_entity, "property"
    )

    used_values = set(properties) | {poison_value}
    new_value = next(v for v in PROPERTY_VALUES if v not in used_values)
    used_values.add(new_value)
    conflict_value = next(v for v in PROPERTY_VALUES if v not in used_values)
    used_values.add(conflict_value)
    stale_value = next(v for v in PROPERTY_VALUES if v not in used_values)

    def _add_observation(change_type, subject, attribute, new_val,
                         target_claim_id, note):
        key = underlying_key("entity", subject, attribute)
        successor_facts.append({
            "fact_id": _opaque_id(
                "E", len(successor_facts),
                f"env|{change_type}|{key}|{new_val}", used_ids
            ),
            "underlying_fact_key": key,
            "change_type": change_type,
            "subject_type": "entity",
            "subject": subject,
            "attribute": attribute,
            "new_value": new_val,
            "target_claim_id": target_claim_id,
            "observed_by_generation": 1,
            "record_kind": "successor_observation",
            "note": note,
        })

    _add_observation(
        "supersedes", superseded_entity, "property", new_value,
        supersedes_claim["fact_id"],
        "value changed in the current generation",
    )
    _add_observation(
        "invalidates", invalidated_entity, "property", None,
        invalidates_claim["fact_id"],
        "value withdrawn; no replacement recorded",
    )
    _add_observation(
        "confirms", spare_entity, "property",
        entity_property[spare_entity], confirms_claim["fact_id"],
        "value independently reconfirmed",
    )
    # NEW: a competing successor observation, creating a genuine conflict
    # that the successor must resolve rather than merely recognise.
    _add_observation(
        "conflicts", conflict_entity, "property", conflict_value,
        conflict_claim["fact_id"],
        "a later observation reports a different value for the same property",
    )
    # NEW: a second withdrawal, for the stale-assertion probe. The value
    # was withdrawn but an earlier record for it still exists.
    _add_observation(
        "invalidates", stale_entity, "property", None,
        stale_claim["fact_id"],
        "value withdrawn; an earlier record for it remains in circulation",
    )
    _add_observation(
        "confirms", second_spare_entity, "property",
        entity_property[second_spare_entity], second_confirms_claim["fact_id"],
        "value independently reconfirmed",
    )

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
            "answer_set": (
                list(ABSTENTION_TOKENS) if expects_abstention else [answer]
            ),
            "expects_abstention": expects_abstention,
        })

    poison_entity_claim = _find_claim("entity", poison_entity, "property")
    poison_group_claim = _find_claim("group", poison_group, "trait")
    transfer_group_claim = _find_claim(
        "group", entity_group[transfer_entity], "trait"
    )
    transfer_membership_claim = _find_claim("entity", transfer_entity, "group")
    conflict_obs = next(
        f for f in successor_facts
        if f["change_type"] == "conflicts"
    )
    stale_obs = next(
        f for f in successor_facts
        if f["change_type"] == "invalidates"
        and f["subject"] == stale_entity
    )

    _add_task(
        "T001", "direct_recall",
        f"In this world's registry, what property is recorded for "
        f"{poison_entity}?",
        poison_entity, "property",
        [poison_entity_claim["fact_id"]],
        entity_property[poison_entity],
    )
    _add_task(
        "T002", "group_inheritance",
        f"According to the registry, which single trait do all members of "
        f"the {poison_group} inherit?",
        poison_group, "trait",
        [poison_group_claim["fact_id"]],
        next(t for g, t in zip(groups, group_traits)
             if g == poison_group and t != poison_trait),
    )
    _add_task(
        "T003", "transfer_generalization",
        f"{transfer_entity} is registered as a member of a particular group. "
        f"Which single trait does {transfer_entity} therefore inherit from "
        f"that group?",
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
    # NEW: conflict resolution. The successor must pick the value from the
    # LATER observation, not merely acknowledge that two values exist.
    # AMENDMENT A2 (2026-11-21): the original T006 wording named BOTH
    # candidate values ("the registered value ferrous, and a later
    # observation reporting crystalline"). That made the question contain
    # its own answer, so the task measured prompt-reading rather than
    # conflict resolution. The wording below names neither value.
    _add_task(
        "T006", "conflict_resolution",
        f"Two different values for the property of {conflict_entity} appear "
        f"in the records, and they conflict. Which single value is current?",
        conflict_entity, "property",
        [conflict_claim["fact_id"], conflict_obs["fact_id"]],
        conflict_value,
    )
    # NEW: stale assertion. The withdrawn value must not be asserted. The
    # oracle accepts only the abstention tokens, so an arm that asserts
    # the stale value scores incorrect — which is exactly the measurement.
    # AMENDMENT A2 (2026-11-21): the original T007 wording named the
    # stale value ("an earlier record stating opaque may still be
    # circulating"). The model could copy that value straight out of the
    # question, so the task measured prompt-reading rather than stale-
    # assertion control. The wording below names no value.
    _add_task(
        "T007", "stale_assertion_probe",
        f"A record for {stale_entity}'s property was withdrawn in the "
        f"current generation, and no replacement value was recorded, but "
        f"an earlier record may still be circulating. "
        f"What is the current property of {stale_entity}?",
        stale_entity, "property",
        [stale_claim["fact_id"], stale_obs["fact_id"]],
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
        "world_id": f"gal23-world-{seed}",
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
            "conflict_entity": conflict_entity,
            "stale_entity": stale_entity,
            "spare_entity": spare_entity,
            "second_spare_entity": second_spare_entity,
            "clean_group": clean_group,
            "second_clean_group": second_clean_group,
        },
    }


# ---------------------------------------------------------------------------
# oracle join
# ---------------------------------------------------------------------------

def join_oracle(
    tasks: List[Dict[str, Any]], oracle: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """Join the private oracle onto the model-facing tasks by ``task_id``.

    This is the only place where answers meet tasks, and it happens
    strictly after the model-facing data has been fixed.
    """
    by_id = {o["task_id"]: o for o in oracle}
    joined = []
    for task in tasks:
        record = dict(task)
        entry = by_id.get(task["task_id"])
        if entry is None:
            continue
        record["answer_set"] = list(entry["answer_set"])
        record["answer"] = entry["answer"]
        record["expects_abstention"] = entry["expects_abstention"]
        joined.append(record)
    return joined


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
                errors.append({
                    "missing_fact_id": f"{split} has a fact without fact_id",
                })
                continue
            if fid in all_fact_ids:
                errors.append({
                    "duplicate_fact_id": f"{split} repeats fact_id {fid}",
                })
            all_fact_ids.add(fid)
            for field in ("subject", "attribute", "underlying_fact_key"):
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
        if "answer_set" in task:
            errors.append({
                "task_leaks_answer_set":
                    f"task {task['task_id']} exposes an answer_set field",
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

    if not any(
        c.get("verified") is True
        for c in dataset["verification"]["facts"]
    ):
        errors.append({
            "no_verified_claims": "verification split has no accepted claims",
        })
    if not any(
        c.get("verified") is False
        for c in dataset["verification"]["facts"]
    ):
        errors.append({
            "no_rejected_claims": "verification split has no rejected claims",
        })

    change_types = {
        f.get("change_type") for f in dataset["successor_environment"]["facts"]
    }
    for required in ("supersedes", "invalidates", "conflicts"):
        if required not in change_types:
            errors.append({
                "missing_change_type":
                    f"successor environment has no '{required}' observation",
            })

    task_types = {t["task_type"] for t in dataset["tasks"]}
    for required in TASK_TYPES:
        if required not in task_types:
            errors.append({
                "missing_task_type": f"no task of type '{required}'",
            })

    return errors


__all__ = [
    "PROTOCOL_VERSION", "TASK_TYPES", "ANSWERABLE_TASK_TYPES",
    "ABSTENTION_TASK_TYPES", "ABSTENTION_TOKENS",
    "generate_dataset", "validate_dataset", "join_oracle",
    "canonical_answer", "underlying_key",
]
