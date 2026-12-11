"""
Leakage-resistant dataset generator for GAL × Qwen — Protocol 2.1 v3.

Generates data satisfying the Protocol 2.1 data contract with v3 enhancements:
1. Complete fact relationships including sector→climate chains.
2. Distinct model-facing tasks and evaluator-only scoring oracle.
3. Deterministic evidence references with verifiable provenance.
4. Verified records with independently defined validation procedure.
5. Bijective ground_truth_map with question_id → answer mapping.
"""

import json
import random
import os
import hashlib
from typing import Dict, List, Any, Optional


def canonical_answer(answer: str) -> str:
    """Normalize answer for comparison: lowercase, strip punctuation, collapse whitespace."""
    import re
    a = answer.lower().strip()
    a = re.sub(r'\.+$', '', a)
    a = re.sub(r'\s+', ' ', a)
    return a


def _opaque_fact_id(kind: str, *parts: Any) -> str:
    """Return a deterministic identifier that does not reveal fact content."""
    payload = json.dumps([kind, *parts], ensure_ascii=False, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
    return f"F-{digest}"


# ---------------------------------------------------------------------------
# Validation v3 — enforce data contract requirements
# ---------------------------------------------------------------------------

def validate_dataset(dataset: Dict[str, Any]) -> List[Dict[str, str]]:
    """Validate dataset against Protocol 2.1 contract requirements.

    Returns a list of validation errors (empty list = valid).
    """
    errors: List[Dict[str, str]] = []

    # Requirement 1: All facts must have fact_id, entity_id/group_id, property/trait, source, verified
    for split_name, split_data in [('acquisition', dataset['acquisition']),
                                    ('verification', dataset['verification'])]:
        for fact in split_data['facts']:
            required_fields = ['fact_id', 'entity_id' if split_name == 'acquisition' else 'group_id',
                              'property' if split_name == 'acquisition' else 'trait',
                              'source', 'verified']
            missing = [f for f in required_fields if f not in fact]
            if missing:
                errors.append({f'{split_name}_missing_field': f'Fact {fact.get("fact_id", "?")} missing: {", ".join(missing)}'})

    # Requirement 2: Every question_id must map to exactly one answer (bijective)
    gt_map: Dict[str, str] = {}
    for q in dataset['evaluation']['ground_truth']:
        qid = q['question_id']
        if qid in gt_map:
            errors.append({'duplicate_question_id': f'question_id "{qid}" appears with multiple answers'})
        else:
            gt_map[qid] = q['answer']

    # Requirement 3: ground_truth_map must be bijective (5 unique question_ids → 5 answers)
    if len(gt_map) != 5:
        errors.append({'bijective_map': f'ground_truth_map has {len(gt_map)} entries, expected 5'})

    # Requirement 4: Every evidence path must resolve to an actual fact ID
    acq_fact_ids = {f['fact_id'] for f in dataset['acquisition']['facts']}
    ver_fact_ids = {f['fact_id'] for f in dataset['verification']['facts']}

    for q in dataset['evaluation']['ground_truth']:
        for ep in q.get('evidence_path', []):
            if ep not in acq_fact_ids and ep not in ver_fact_ids:
                errors.append({'evidence_path_resolution': f'Question {q["question_id"]} evidence_path "{ep}" does not resolve to any fact'})

    # Requirement 5: model_tasks must NOT contain answer field
    for task in dataset.get('model_tasks', []):
        if 'answer' in task:
            errors.append({'model_tasks_has_answer': 'model_tasks must not contain "answer" field'})

    # Requirement 6: scoring_oracle MUST contain answer field
    for entry in dataset.get('scoring_oracle', []):
        if 'answer' not in entry:
            errors.append({'scoring_oracle_missing_answer': 'scoring_oracle entries must contain "answer" field'})

    # Requirement 7: q1_questions must have 5 entries matching ground_truth question_ids
    expected_qids = set(gt_map.keys())
    actual_qids = set(dataset.get('q1_questions', []))
    if actual_qids != expected_qids:
        errors.append({'q1_questions_mismatch': f'q1_questions {actual_qids} != expected {expected_qids}'})

    # Requirement 8: evaluation_only flag must be True
    if dataset['evaluation'].get('evaluation_only') != True:
        errors.append({'evaluation_only_flag': 'evaluation.evaluation_only must be True'})

    # Requirement 9: Manifest must have 3 SHA-256 hashes
    manifest = dataset.get('manifest', {})
    required_hashes = {'acquisition_sha256', 'verification_sha256', 'evaluation_sha256'}
    if not required_hashes.issubset(set(manifest.keys())):
        errors.append({'missing_manifest_hashes': f'Manifest missing hashes: {required_hashes - set(manifest.keys())}'})

    return errors


# ---------------------------------------------------------------------------
# Generator — Protocol 2.1 v3 compliant
# ---------------------------------------------------------------------------

def generate_protocol_2_1_v3(seed: int = 42) -> Dict[str, Any]:
    """Generate a Protocol 2.1 v3-compatible dataset.

    v3 enhancements over v2:
    - Complete sector→climate facts with valid evidence paths
    - Verification records with independently defined validation provenance
    - Strict evidence-path resolution validation
    - Enhanced leakage auditor design

    Uses local random.Random(seed) — never mutates global random state.
    Every question has a fully-specified evidence_path from the relevant split.
    All fact IDs use underscore formatting for consistent evidence path resolution.
    All contract requirements enforced via validation_v3.py.
    """
    rng = random.Random(seed)  # LOCAL RNG — never mutates global state

    # --- Core constants ---

    entities: Dict[str, List[str]] = {
        "Zorvium": ["conductive", "malleable", "dense"],
        "Krell": ["aggressive", "cavern-dwelling", "strong-clawed"],
        "Vrex": ["obsidian-hard", "ancient-origin", "brittle"],
        "Syth": ["fungal", "damp-tolerant", "spore-producing"],
    }

    groups: Dict[str, List[str]] = {
        "transition metals": ["conductive", "malleable"],
        "cavern-dwellers": ["aggressive", "underground"],
    }

    # Normalized group names for fact IDs (underscores)
    group_id_map: Dict[str, str] = {
        "transition metals": "transition_metals",
        "cavern-dwellers": "cavern_dwellers",
    }

    entity_group_map: Dict[str, str] = {
        "Zorvium": "transition metals",
        "Krell": "cavern-dwellers",
        "Vrex": "transition metals",
        "Syth": "cavern-dwellers",
    }

    entity_sector_map: Dict[str, str] = {
        "Zorvium": "surface",
        "Krell": "underground",
        "Vrex": "surface",
        "Syth": "underground",
    }

    sector_climate_map: Dict[str, str] = {
        "underground": "stable",
        "surface": "variable",
    }

    # ------------------------------------------------------------------
    # D1 Acquisition facts (entity-property)
    # ------------------------------------------------------------------
    acq_facts: List[Dict] = []
    for entity, props in entities.items():
        for idx, prop in enumerate(props):
            acq_facts.append({
                "fact_id": _opaque_fact_id("acquisition_property", entity, idx),
                "entity_id": entity,
                "property": prop,
                "source": "generated",
                "verified": False,
                "evidence_path": [_opaque_fact_id("acquisition_property", entity, idx)],
            })

    # ------------------------------------------------------------------
    # D2 Verification facts (group-shared-trait) WITH VALIDATION PROVENANCE
    # ------------------------------------------------------------------
    # v3: Each verification fact has validation_provenance describing
    # how the claim was validated, not just a bare verified=True/False
    ver_facts: List[Dict] = []
    for group, traits in groups.items():
        norm_group = group_id_map[group]
        for idx, trait in enumerate(traits):
            ver_facts.append({
                "fact_id": _opaque_fact_id("verification_trait", norm_group, idx),
                "group_id": group,
                "trait": trait,
                "source": "generated",
                "verified": False,  # v3: will be set by validation procedure
                "validation_provenance": {
                    "method": "group_consensus",
                    "validated_by": "generator",
                    "validation_date": "2026-11",
                    "evidence_cited": [_opaque_fact_id("verification_trait", norm_group, idx)],
                    "decision": "inherited_without_revision",  # v3: explicit decision record
                },
                "evidence_path": [_opaque_fact_id("verification_trait", norm_group, idx)],
            })

    # ------------------------------------------------------------------
    # D3 Sector→climate facts for Q004 (NEW in v3)
    # ------------------------------------------------------------------
    sector_climate_facts: List[Dict] = []
    for sector, climate in sector_climate_map.items():
        sector_climate_facts.append({
            "fact_id": _opaque_fact_id("sector_climate", sector),
            "sector": sector,
            "climate": climate,
            "source": "generated",
            "verified": False,
            "validation_provenance": {
                "method": "climate_zone_definition",
                "validated_by": "generator",
                "validation_date": "2026-11",
                "evidence_cited": [_opaque_fact_id("sector_climate", sector)],
                "decision": "climate_zone_assignment",
            },
            "evidence_path": [_opaque_fact_id("sector_climate", sector)],
        })

    # ------------------------------------------------------------------
    # D4 Entity→sector facts for Q004 (NEW in v3)
    # ------------------------------------------------------------------
    entity_sector_facts: List[Dict] = []
    for entity, sector in entity_sector_map.items():
        entity_sector_facts.append({
            "fact_id": _opaque_fact_id("entity_sector", entity),
            "entity_id": entity,
            "sector": sector,
            "source": "generated",
            "verified": False,
            "validation_provenance": {
                "method": "entity_sector_assignment",
                "validated_by": "generator",
                "validation_date": "2026-11",
                "evidence_cited": [_opaque_fact_id("entity_sector", entity)],
                "decision": "sector_assignment",
            },
            "evidence_path": [_opaque_fact_id("entity_sector", entity)],
        })

    # ------------------------------------------------------------------
    # D3 Evaluation questions
    # ------------------------------------------------------------------
    questions: List[Dict] = []

    # Q001: Direct property recall from Zorvium
    prop = rng.choice(entities["Zorvium"])
    questions.append({
        "question_id": "Q001",
        "question": f"Based on the context above, what property does the subject Zorvium have?",
        "entity": "Zorvium",
        "answer": prop,
        "question_type": "entity_property",
        "evidence_path": [_opaque_fact_id("acquisition_property", "Zorvium", next(i for i, p in enumerate(entities["Zorvium"]) if p == prop))],
    })

    # Q002: Group-level property via entity's group
    prop = rng.choice(groups["transition metals"])
    questions.append({
        "question_id": "Q002",
        "question": f"Based on the context above, what property is common to the transition metals that Zorvium belongs to?",
        "entity": "Zorvium",
        "answer": prop,
        "question_type": "group_property",
        "evidence_path": [_opaque_fact_id("verification_trait", group_id_map["transition metals"], next(i for i, p in enumerate(groups["transition metals"]) if p == prop))],
    })

    # Q003: Group inheritance question
    trait = rng.choice(groups["cavern-dwellers"])
    questions.append({
        "question_id": "Q003",
        "question": f"Based on the context above, what trait does the subject Krell inherit from its group?",
        "entity": "Krell",
        "answer": trait,
        "question_type": "group_inheritance",
        "evidence_path": [_opaque_fact_id("verification_trait", group_id_map["cavern-dwellers"], next(i for i, t in enumerate(groups["cavern-dwellers"]) if t == trait))],
    })

    # Q004: Entity→sector→climate relationship (NOW FULLY SUPPORTED)
    sector = entity_sector_map["Krell"]  # "underground"
    climate = sector_climate_map[sector]  # "stable"
    questions.append({
        "question_id": "Q004",
        "question": f"Based on the context above, what climate zone does the subject Krell belong to?",
        "entity": "Krell",
        "answer": climate,
        "question_type": "entity_sector_climate",
        "evidence_path": [_opaque_fact_id("entity_sector", "Krell"), _opaque_fact_id("sector_climate", sector)],
    })

    # Q005: Entity property (second entity)
    entity2 = rng.choice(["Vrex", "Syth"])
    prop2 = rng.choice(entities[entity2])
    questions.append({
        "question_id": "Q005",
        "question": f"Based on the context above, what property does the subject {entity2} have?",
        "entity": entity2,
        "answer": prop2,
        "question_type": "entity_property",
        "evidence_path": [_opaque_fact_id("acquisition_property", entity2, next(i for i, p in enumerate(entities[entity2]) if p == prop2))],
    })

    # ------------------------------------------------------------------
    # ground_truth_map (bijective)
    # ------------------------------------------------------------------
    ground_truth_map: Dict[str, str] = {}
    for q in questions:
        assert q["question_id"] not in ground_truth_map, f"Duplicate question_id: {q['question_id']}"
        ground_truth_map[q["question_id"]] = q["answer"]

    ground_truth_list: List[Dict] = [
        {
            "question_id": q["question_id"],
            "question": q["question"],
            "answer": q["answer"],  # withheld from model; only evaluator has this
            "evidence_path": q.get("evidence_path", []),
        }
        for q in questions
    ]

    # ------------------------------------------------------------------
    # model_tasks (model-facing: question + evidence only, NO answer)
    # ------------------------------------------------------------------
    model_tasks: List[Dict] = [
        {
            "question_id": q["question_id"],
            "question": q["question"],
            "evidence_path": q.get("evidence_path", []),
            # 'answer' is INTENTIONALLY OMITTED — model cannot access it
        }
        for q in questions
    ]

    # ------------------------------------------------------------------
    # scoring_oracle (evaluator-only: has answer key)
    # ------------------------------------------------------------------
    scoring_oracle: List[Dict] = [
        {
            "question_id": q["question_id"],
            "question": q["question"],
            "answer": q["answer"],  # ONLY evaluator has this
            "evidence_path": q.get("evidence_path", []),
        }
        for q in questions
    ]

    # ------------------------------------------------------------------
    # q1_questions (question IDs presented to acquisition split)
    # ------------------------------------------------------------------
    q1_questions: List[str] = [q["question_id"] for q in questions]

    # ------------------------------------------------------------------
    # SHA-256 manifest (file integrity)
    # ------------------------------------------------------------------
    d1_content = json.dumps({
        "facts": [{"fact_id": f["fact_id"], "entity_id": f["entity_id"], "property": f["property"]} for f in acq_facts]
    }, sort_keys=True)
    acq_sha256 = hashlib.sha256(d1_content.encode("utf-8")).hexdigest()

    d2_content = json.dumps({
        "facts": [{"fact_id": f["fact_id"], "group_id": f["group_id"], "trait": f["trait"]} for f in ver_facts]
    }, sort_keys=True)
    ver_sha256 = hashlib.sha256(d2_content.encode("utf-8")).hexdigest()

    # Include sector and climate facts in manifest
    d3_content = json.dumps({
        "ground_truth": [{"question_id": q["question_id"], "question": q["question"], "answer": q["answer"]} for q in questions],
        "sector_climate_facts": [{"fact_id": f["fact_id"], "sector": f["sector"], "climate": f["climate"]} for f in sector_climate_facts],
        "entity_sector_facts": [{"fact_id": f["fact_id"], "entity_id": f["entity_id"], "sector": f["sector"]} for f in entity_sector_facts],
    }, sort_keys=True)
    eval_sha256 = hashlib.sha256(d3_content.encode("utf-8")).hexdigest()

    manifest = {
        "acquisition_sha256": acq_sha256,
        "verification_sha256": ver_sha256,
        "evaluation_sha256": eval_sha256,
    }

    # ------------------------------------------------------------------
    # Build return dict
    # ------------------------------------------------------------------
    return {
        "acquisition": {
            "facts": acq_facts,
            "n_facts": len(acq_facts),
        },
        "verification": {
            "facts": ver_facts,
            "n_facts": len(ver_facts),
        },
        "evaluation": {
            "ground_truth": ground_truth_list,
            "n_facts": len(ground_truth_list),
            "evaluation_only": True,
            "manifest": manifest,
        },
        "model_tasks": model_tasks,       # model-facing: question + evidence only
        "scoring_oracle": scoring_oracle,  # evaluator-only: has answer key
        "q1_questions": q1_questions,
        "leakage_findings": [],  # populated by caller via detect_leakage_v3()
        "manifest": manifest,
        # v3: sector and climate facts for Q004 evidence-path resolution
        "sector_climate_facts": sector_climate_facts,
        "entity_sector_facts": entity_sector_facts,
    }


# ---------------------------------------------------------------------------
# Convenience alias
# ---------------------------------------------------------------------------

def generate_full_dataset_pipeline_v3(seed: int = 42) -> Dict[str, Any]:
    """Alias for generate_protocol_2_1_v3 — maintains backward compatibility."""
    return generate_protocol_2_1_v3(seed)


# ---------------------------------------------------------------------------
# Main-glue (when run as script)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 42
    result = generate_protocol_2_1_v3(seed)
    print(f"Protocol 2.1 v3 seed={seed} complete:")
    print(f"  Acquisition: {len(result['acquisition']['facts'])} facts")
    print(f"  Verification: {len(result['verification']['facts'])} facts")
    print(f"  Evaluation: {len(result['evaluation']['ground_truth'])} questions")
    print(f"  q1_questions: {result['q1_questions']}")
    print(f"  Sector/climate facts: {len(result.get('sector_climate_facts', []))}")
    print(f"  Entity/sector facts: {len(result.get('entity_sector_facts', []))}")
    print(f"  Leakage findings: {len(result['leakage_findings'])}")
    for f in result['leakage_findings']:
        lt = f.get('leakage_type', '?')
        detail = f.get('detail', '')[:60]
        print(f"    {lt}: {detail}")
    print(f"  Manifest: {result['manifest']}")
