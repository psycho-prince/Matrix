"""
Validation v3 — enforce Protocol 2.1 data contract requirements.

Validates:
1. All facts have required fields (fact_id, entity_id/group_id, property/trait, source, verified)
2. Bijective ground_truth_map (5 unique question_ids → 5 answers)
3. Every evidence path resolves to an actual fact ID (including sector/climate facts)
4. model_tasks must NOT contain answer field
5. scoring_oracle MUST contain answer field
6. q1_questions must have 5 entries matching ground_truth question_ids
7. evaluation_only flag must be True
8. Manifest must have 3 SHA-256 hashes
"""

from typing import Dict, List, Any


def validate_dataset(dataset: Dict[str, Any]) -> List[Dict[str, str]]:
    """Validate dataset against Protocol 2.1 contract requirements.

    Returns a list of validation errors (empty list = valid).
    """
    errors: List[Dict[str, str]] = []

    # Requirement 1: All facts must have required fields
    for split_name, split_data in [('acquisition', dataset['acquisition']),
                                    ('verification', dataset['verification'])]:
        for fact in split_data['facts']:
            required_fields = ['fact_id', 'entity_id' if split_name == 'acquisition' else 'group_id',
                              'property' if split_name == 'acquisition' else 'trait',
                              'source', 'verified']
            missing = [f for f in required_fields if f not in fact]
            if missing:
                errors.append({f'{split_name}_missing_field': f'Fact {fact.get("fact_id", "?")} missing: {", ".join(missing)}'})

    # Requirement 2: Bijective ground_truth_map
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
    # v3: Check against acquisition facts, verification facts, AND sector/climate/entity_sector facts
    acq_fact_ids = {f['fact_id'] for f in dataset['acquisition']['facts']}
    ver_fact_ids = {f['fact_id'] for f in dataset['verification']['facts']}
    # v3: Also check sector and entity_sector facts
    sec_fact_ids = {f['fact_id'] for f in dataset.get('sector_climate_facts', [])}
    entity_sec_fact_ids = {f['fact_id'] for f in dataset.get('entity_sector_facts', [])}

    for q in dataset['evaluation']['ground_truth']:
        for ep in q.get('evidence_path', []):
            if not (ep in acq_fact_ids or ep in ver_fact_ids or ep in sec_fact_ids or ep in entity_sec_fact_ids):
                errors.append({'evidence_path_resolution': f'Question {q["question_id"]} evidence_path "{ep}" does not resolve to any fact'})

    # Requirement 5: model_tasks must NOT contain 'answer' field
    for task in dataset.get('model_tasks', []):
        if 'answer' in task:
            errors.append({'model_tasks_has_answer': 'model_tasks must not contain "answer" field'})

    # Requirement 6: scoring_oracle MUST contain 'answer' field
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

    # Requirement 8: Manifest must have 3 SHA-256 hashes
    manifest = dataset.get('manifest', {})
    required_hashes = {'acquisition_sha256', 'verification_sha256', 'evaluation_sha256'}
    if not required_hashes.issubset(set(manifest.keys())):
        errors.append({'missing_manifest_hashes': f'Manifest missing hashes: {required_hashes - set(manifest.keys())}'})

    return errors
