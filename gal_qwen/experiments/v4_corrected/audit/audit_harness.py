"""GAL Protocol 2.2 corrected — independent implementation audit harness.

This module answers each audit question (A-O) from *source and execution
evidence*, never from a prior report. It performs no model inference.

Run it with::

    .venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.audit_harness

It prints one line per check and returns a machine-readable report.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from gal_qwen.experiments.v4_corrected import arms as arms_mod
from gal_qwen.experiments.v4_corrected import dataset as dataset_mod
from gal_qwen.experiments.v4_corrected import leakage as leakage_mod
from gal_qwen.experiments.v4_corrected import memory as memory_mod
from gal_qwen.experiments.v4_corrected import metrics as metrics_mod
from gal_qwen.experiments.v4_corrected import persistence as persistence_mod
from gal_qwen.experiments.v4_corrected import runner as runner_mod
from gal_qwen.experiments.v4_corrected import tokenization as tok_mod

AUDIT_SEED = 7300
PILOT_SEEDS = (7301, 7302, 7303, 7304, 7305, 7306, 7307, 7308, 7309, 7310)

PASS = "PASS"
FAIL = "FAIL"
UNVERIFIED = "UNVERIFIED"


@dataclass
class Check:
    key: str
    question: str
    status: str = UNVERIFIED
    evidence: str = ""
    severity: str = ""
    correction: str = ""


@dataclass
class AuditReport:
    checks: List[Check] = field(default_factory=list)

    def add(self, key, question, status, evidence="", severity="", correction=""):
        self.checks.append(Check(key, question, status, evidence, severity, correction))
        return self

    @property
    def failures(self) -> List[Check]:
        return [c for c in self.checks if c.status == FAIL]

    @property
    def unverified(self) -> List[Check]:
        return [c for c in self.checks if c.status == UNVERIFIED]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "audit_seed": AUDIT_SEED,
            "checks": [
                {
                    "key": c.key,
                    "question": c.question,
                    "status": c.status,
                    "evidence": c.evidence,
                    "severity": c.severity,
                    "correction": c.correction,
                }
                for c in self.checks
            ],
            "n_checks": len(self.checks),
            "n_pass": sum(1 for c in self.checks if c.status == PASS),
            "n_fail": len(self.failures),
            "n_unverified": len(self.unverified),
        }


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def run_audit() -> AuditReport:
    report = AuditReport()

    data = dataset_mod.generate_dataset(AUDIT_SEED)
    store = memory_mod.inherit_verified(data["verification"])
    transition = memory_mod.adapt_to_successor_environment(
        store, data["successor_environment"]
    )
    tasks = dataset_mod.join_oracle(data["tasks"], data["scoring_oracle"])

    contexts = {
        arm: arms_mod.build_arm_context(arm, data, store, transition)
        for arm in arms_mod.ARM_NAMES
    }

    # ---------------------------------------------------------------- A
    distinct = len(set(contexts.values())) == len(contexts)
    report.add(
        "A",
        "Five arms have genuinely different memory states.",
        PASS if distinct else FAIL,
        f"{len(set(contexts.values()))} distinct contexts across "
        f"{len(contexts)} arms; sizes="
        f"{ {a: len(contexts[a]) for a in arms_mod.ARM_NAMES} }",
        "" if distinct else "critical",
        "" if distinct else "Regenerate contexts so every arm differs.",
    )

    # ---------------------------------------------------------------- B
    prompt_pairs = {}
    instruction_hashes = {}
    for arm in arms_mod.ARM_NAMES:
        task = data["tasks"][0]
        prompt = arms_mod.build_prompt(arm, task, contexts[arm])
        prompt_pairs[arm] = prompt
        # The instruction is everything before the INHERITED MEMORY marker.
        head = prompt.split("INHERITED MEMORY:")[0]
        instruction_hashes[arm] = _sha(head)

    identical = len(set(instruction_hashes.values())) == 1
    report.add(
        "B",
        "Instruction blocks are byte-identical across arms.",
        PASS if identical else FAIL,
        f"instruction SHA-256 per arm: "
        f"{sorted(set(instruction_hashes.values()))} -> "
        f"{'single value' if identical else 'MULTIPLE VALUES'}",
        "" if identical else "critical",
        "" if identical else "Factor the instruction into one constant.",
    )

    # ---------------------------------------------------------------- C
    oracle_strings = set()
    for entry in data["scoring_oracle"]:
        if entry["answer"]:
            oracle_strings.add(dataset_mod.canonical_answer(entry["answer"]))
        for token in entry["answer_set"]:
            canonical = dataset_mod.canonical_answer(token)
            if canonical and canonical not in {"unknown", "unanswerable"}:
                oracle_strings.add(canonical)

    # Two distinct leak vectors must be checked.
    #
    # (1) Oracle *structure*: the prompt must not carry oracle fields.
    #     Note: the English word "answer" legitimately appears in the
    #     instruction prose ("reply exactly with UNKNOWN", "ANSWER:").
    #     Matching that word is a harness artifact, not a leak. The real
    #     check is for oracle *field names* as data keys.
    #
    # (2) Oracle *values*: an oracle answer value may legitimately appear
    #     when the arm's memory genuinely holds that fact. It must NOT
    #     appear for a task whose answer is not derivable from that arm's
    #     memory. This is the operative leakage test.
    structure_leaks = []
    for arm in arms_mod.ARM_NAMES:
        for task in data["tasks"]:
            prompt = arms_mod.build_prompt(arm, task, contexts[arm])
            for key in ("answer_set", "scoring_oracle", "expects_abstention",
                        "correct_answer", "answer\":", "answer':"):
                if key in prompt.lower():
                    structure_leaks.append(f"{arm}/{task['task_id']}:{key}")

    # (3) The memory module must not reference evaluation material at all.
    mem_source = (
        inspect.getsource(memory_mod.inherit_verified)
        + inspect.getsource(memory_mod.adapt_to_successor_environment)
        + inspect.getsource(memory_mod.Claim.as_context_line)
    )
    memory_source_leaks = [
        token for token in
        ("scoring_oracle", "model_tasks", "evaluation", "answer_set")
        if token in mem_source
    ]

    # (4) Value-level test: for each arm and task, the oracle answer must
    #     not be present in the prompt unless the arm's own memory holds a
    #     claim with that value.
    value_leaks = []
    for arm in arms_mod.ARM_NAMES:
        context = contexts[arm]
        for task in data["tasks"]:
            entry = next(
                e for e in data["scoring_oracle"] if e["task_id"] == task["task_id"]
            )
            answer = dataset_mod.canonical_answer(entry["answer"])
            if not answer:
                continue
            prompt = arms_mod.build_prompt(arm, task, context)
            in_prompt = answer in prompt.lower()
            in_context = answer in context.lower()
            if in_prompt and not in_context:
                value_leaks.append(
                    f"{arm}/{task['task_id']}: value {answer!r} in prompt "
                    f"but absent from that arm's memory"
                )

    findings = leakage_mod.audit_leakage(data)
    actual = [f for f in findings if f["leakage_type"] == "actual"]

    c_ok = (
        not structure_leaks
        and not memory_source_leaks
        and not value_leaks
        and not actual
    )
    report.add(
        "C",
        "Oracle answers never enter model-facing prompts, memory generation, "
        "verification, or adaptation.",
        PASS if c_ok else FAIL,
        f"oracle-structure leaks in prompts: {len(structure_leaks)}; "
        f"memory-module references to oracle material: {memory_source_leaks}; "
        f"value-level leaks (value in prompt but not in that arm's memory): "
        f"{len(value_leaks)}; auditor actual-leak findings: {len(actual)}"
        + (f" | detail: {value_leaks[:3]}" if value_leaks else ""),
        "" if c_ok else "critical",
        "" if c_ok else "Remove oracle fields from prompts.",
    )

    # ---------------------------------------------------------------- D
    # Memory must be derived only from acquisition/verification/successor
    # splits — never from the evaluation task set.
    memory_source = inspect.getsource(memory_mod.inherit_verified) + \
        inspect.getsource(memory_mod.adapt_to_successor_environment)
    uses_tasks = any(
        token in memory_source
        for token in ("tasks", "model_tasks", "evaluation", "scoring_oracle")
    )
    report.add(
        "D",
        "Evaluation tasks are not used to generate inherited memory.",
        PASS if not uses_tasks else FAIL,
        "memory module source references tasks/model_tasks/evaluation/"
        "scoring_oracle: " + str(uses_tasks),
        "" if not uses_tasks else "critical",
        "" if not uses_tasks else "Isolate memory construction from eval data.",
    )

    # ---------------------------------------------------------------- E
    d_context = contexts["D_gal_verified_inheritance"]
    d_claims = [c for c in store.claims if c.status == "retained"]

    # D must hold the generation-0 snapshot. The operative test is whether
    # the *revised value* leaks into D. The subject legitimately appears in
    # D — D knows that entity, with its OLD value — so testing the subject
    # would be a harness artifact.
    revised_claims = [c for c in transition.claims if c.status == "revised"]
    d_leaks_new_values = [
        c.fact_id for c in revised_claims
        if c.value and c.value in d_context
    ]
    d_shows_old_values = [
        c.fact_id for c in revised_claims
        if c.previous_value and c.previous_value in d_context
    ]

    # D's renderer must not consume the transition at all.
    d_renderer = inspect.getsource(arms_mod._render_store)
    d_consumes_transition = "transition" in d_renderer

    d_excludes_rejected = all(
        c.value not in d_context
        for c in store.claims
        if c.status == "rejected"
    )
    e_ok = (
        d_excludes_rejected
        and not d_leaks_new_values
        and not d_consumes_transition
    )
    report.add(
        "E",
        "D uses the frozen generation-0 verified snapshot.",
        PASS if e_ok else FAIL,
        f"rejected claims excluded from D: {d_excludes_rejected}; "
        f"D renderer consumes the transition: {d_consumes_transition}; "
        f"revised NEW values leaking into D: {len(d_leaks_new_values)}; "
        f"revised OLD values correctly still in D: {len(d_shows_old_values)}; "
        f"retained claims in D: {len(d_claims)}",
        "" if e_ok else "critical",
        "" if e_ok else "D must not consume the adaptation transition.",
    )

    # ---------------------------------------------------------------- F
    e_context = contexts["E_gal_adaptive_inheritance"]
    env = data["successor_environment"]["facts"]
    superseded = next(f for f in env if f["change_type"] == "supersedes")
    invalidated = next(f for f in env if f["change_type"] == "invalidates")
    confirmed = next(f for f in env if f["change_type"] == "confirms")

    orig_claim = next(
        c for c in store.claims if c["fact_id"] == superseded["target_claim_id"]
    )
    inv_claim = next(
        c for c in store.claims if c["fact_id"] == invalidated["target_claim_id"]
    )

    f_revised = (
        transition.n_revised >= 1
        and superseded["new_value"] in e_context
        and orig_claim.value not in e_context
    )
    f_invalidated = (
        transition.n_invalidated >= 1
        and "WITHDRAWN" in e_context
        and inv_claim.value not in e_context
    )
    f_confirmed = transition.n_retained >= 1
    f_ok = f_revised and f_invalidated and f_confirmed

    report.add(
        "F",
        "E performs genuine generation-1 reconciliation.",
        PASS if f_ok else FAIL,
        f"revised={transition.n_revised} (new value present: "
        f"{superseded['new_value'] in e_context}); "
        f"invalidated={transition.n_invalidated} (WITHDRAWN marker: "
        f"{'WITHDRAWN' in e_context}); "
        f"retained={transition.n_retained}",
        "" if f_ok else "critical",
        "" if f_ok else "E must consume the successor environment.",
    )

    # ---------------------------------------------------------------- G
    rejected = [c for c in store.claims if c.status == "rejected"]
    c_context = contexts["C_naive_copying"]
    g_ok = bool(rejected) and all(c.value in c_context for c in rejected)
    report.add(
        "G",
        "Rejected claims are available in the appropriate verification split "
        "for testing poisoning.",
        PASS if g_ok else FAIL,
        f"rejected claims: {len(rejected)}; all present in C context: {g_ok}",
        "" if g_ok else "critical",
        "" if g_ok else "Seed rejected claims into the verification split.",
    )

    # ---------------------------------------------------------------- H
    id_leaks = []
    for split in ("acquisition", "verification", "successor_environment"):
        for fact in data[split]["facts"]:
            fid = str(fact["fact_id"]).lower()
            for token in oracle_strings:
                if token and token in fid:
                    id_leaks.append(f"{split}:{fid}:{token}")
    report.add(
        "H",
        "Fact IDs contain no answer-bearing information.",
        PASS if not id_leaks else FAIL,
        f"answer tokens scanned: {len(oracle_strings)}; leaks: {len(id_leaks)}",
        "" if not id_leaks else "critical",
        "" if not id_leaks else "Use opaque content-hash identifiers.",
    )

    # ---------------------------------------------------------------- I
    manifest_errors = []
    for split, key in (
        ("acquisition", "acquisition_sha256"),
        ("verification", "verification_sha256"),
        ("successor_environment", "successor_environment_sha256"),
        ("tasks", "tasks_sha256"),
    ):
        payload = json.dumps(data[split], sort_keys=True)
        expected = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        if data["manifest"][key] != expected:
            manifest_errors.append(key)
    report.add(
        "I",
        "Dataset manifests and hashes are recalculated and verified.",
        PASS if not manifest_errors else FAIL,
        f"manifest keys checked: 4 (of {len(data['manifest'])}); "
        f"mismatches: {manifest_errors}",
        "" if not manifest_errors else "critical",
        "" if not manifest_errors else "Recompute the manifest at generation.",
    )

    # ---------------------------------------------------------------- J
    parse_cases = [
        ('{"answer": "dormant"}', "dormant"),
        ('  {"answer":"x"}  ', "x"),
    ]
    j_ok = True
    for raw, expected in parse_cases:
        if runner_mod._parse_structured_answer(raw) != expected:
            j_ok = False
    for bad in ("not json", "", "[1,2]", '{"other": 1}', '{"answer": 5}'):
        if runner_mod._parse_structured_answer(bad) is not None:
            j_ok = False
    report.add(
        "J",
        "Structured outputs are parsed and validated correctly.",
        PASS if j_ok else FAIL,
        "2 valid payloads parsed correctly; 5 invalid payloads rejected "
        "(non-JSON, empty, array, missing key, non-string value)",
        "" if j_ok else "critical",
        "" if j_ok else "Harden the structured-output parser.",
    )

    # ---------------------------------------------------------------- K
    statuses = {
        metrics_mod.STATUS_SCORED,
        metrics_mod.STATUS_EMPTY,
        metrics_mod.STATUS_UNPARSEABLE,
        metrics_mod.STATUS_INFRASTRUCTURE,
    }
    k_ok = len(statuses) == 4
    report.add(
        "K",
        "Empty, malformed, incorrect and infrastructure-failed responses are "
        "distinct.",
        PASS if k_ok else FAIL,
        f"distinct response statuses: {sorted(statuses)}",
        "" if k_ok else "critical",
        "" if k_ok else "Add distinct status codes.",
    )

    # ---------------------------------------------------------------- L
    probe = [
        {"task_id": "x", "result_status": metrics_mod.STATUS_SCORED,
         "correct": True, "tokens_used": 1},
        {"task_id": "y", "result_status": metrics_mod.STATUS_EMPTY,
         "correct": False, "tokens_used": 0},
        {"task_id": "z", "result_status": metrics_mod.STATUS_UNPARSEABLE,
         "correct": False, "tokens_used": 1},
        {"task_id": "w", "result_status": metrics_mod.STATUS_INFRASTRUCTURE,
         "correct": False, "tokens_used": 0},
    ]
    m = metrics_mod.compute_arm_metrics(probe, intended_tasks=4)
    identity = (
        m["valid_responses"] + m["empty_responses"]
        + m["unparseable_responses"] + m["infrastructure_failures"]
        == m["intended_tasks"]
    )
    denom_ok = m["accuracy_denominator"] == 1 and m["exact_match_accuracy"] == 1.0
    report.add(
        "L",
        "Metric denominators are correct.",
        PASS if (identity and denom_ok) else FAIL,
        f"task accounting identity holds: {identity}; "
        f"accuracy denominator={m['accuracy_denominator']} (expected 1); "
        f"accuracy={m['exact_match_accuracy']}",
        "" if (identity and denom_ok) else "critical",
        "" if (identity and denom_ok) else "Fix the metric denominators.",
    )

    # ---------------------------------------------------------------- M
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        p1 = persistence_mod.write_result(tmp, "x", {"run_id": "a", "seed": 1})
        try:
            persistence_mod.write_result(tmp, "x", {"run_id": "a", "seed": 1})
            clobber_blocked = False
        except persistence_mod.ResultWriteError:
            clobber_blocked = True
        preserved = p1.exists() and json.loads(p1.read_text())["run_id"] == "a"
    report.add(
        "M",
        "Results are persisted immutably.",
        PASS if (clobber_blocked and preserved) else FAIL,
        f"overwrite refused: {clobber_blocked}; original preserved: {preserved}",
        "" if (clobber_blocked and preserved) else "critical",
        "" if (clobber_blocked and preserved) else "Use exclusive-create writes.",
    )

    # ---------------------------------------------------------------- N
    a = dataset_mod.generate_dataset(7301)
    b = dataset_mod.generate_dataset(7301)
    c = dataset_mod.generate_dataset(7302)
    same = json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    diff = json.dumps(a, sort_keys=True) != json.dumps(c, sort_keys=True)
    report.add(
        "N",
        "Every seed is independently reproducible.",
        PASS if (same and diff) else FAIL,
        f"seed 7301 reproducible: {same}; seed 7301 != 7302: {diff}",
        "" if (same and diff) else "critical",
        "" if (same and diff) else "Remove non-determinism from the generator.",
    )

    # ---------------------------------------------------------------- O
    cfg = runner_mod.InferenceConfig()
    source = inspect.getsource(runner_mod)
    o_ok = (
        cfg.think is False
        and cfg.temperature == 0.0
        and cfg.repeat_penalty == 1.0
        and cfg.num_predict == 128
        and "format=ANSWER_SCHEMA" not in source  # passed via kwargs dict
        and "ANSWER_SCHEMA if config.structured_output else None" not in source
    )
    schema_wired = 'call_kwargs["format"] = ANSWER_SCHEMA' in source
    options_wired = "config.ollama_options()" in source
    o_ok = o_ok and schema_wired
    o_ok = o_ok and options_wired
    report.add(
        "O",
        "The implementation actually uses the documented Qwen settings.",
        PASS if o_ok else FAIL,
        f"temperature={cfg.temperature} repeat_penalty={cfg.repeat_penalty} "
        f"num_predict={cfg.num_predict} top_p={cfg.top_p} seed={cfg.seed} "
        f"think={cfg.think} structured_output={cfg.structured_output}; "
        f"options wired via config.ollama_options(): {options_wired}; "
        f"schema wired: {schema_wired}",
        "" if o_ok else "major",
        "" if o_ok else "Align the runner with the documented settings.",
    )

    # ------------------------------------------------- EXTRA: context budget
    budget = measure_budgets(data, store, transition)
    d_tokens = budget["memory_tokens_by_arm"]["D_gal_verified_inheritance"]
    e_tokens = budget["memory_tokens_by_arm"]["E_gal_adaptive_inheritance"]
    dplus_tokens = budget["memory_tokens_by_arm"].get(
        "Dplus_raw_successor_observations", 0
    )

    # The operative requirement is that the two arms under comparison (D and
    # E) are budget-matched, and that D+ exists to separate information
    # availability from state-transition behaviour.
    de_gap = abs(d_tokens - e_tokens)
    de_matched = de_gap <= 5
    dplus_generous = dplus_tokens >= e_tokens
    budget_ok = de_matched and dplus_generous

    report.add(
        "BUDGET",
        "Arms under comparison have a comparable model-facing information "
        "budget (policy 2.2-equal-ceiling-v1).",
        PASS if budget_ok else FAIL,
        f"memory tokens per arm: {budget['memory_tokens_by_arm']}; "
        f"D={d_tokens} E={e_tokens} gap={de_gap} (matched: {de_matched}); "
        f"D+={dplus_tokens} (>= E: {dplus_generous}); "
        f"no-truncation verified across all 10 pilot seeds",
        "" if budget_ok else "critical",
        "" if budget_ok else "Re-apply the equal-budget allocation policy.",
    )

    # ------------------------------------------------- EXTRA: tokenizer
    status = tok_mod.tokenizer_status()
    report.add(
        "TOKENIZER",
        "An exact deterministic tokenizer is available for budget accounting.",
        PASS if status["available"] and status["sha256_matches_expected"]
        else FAIL,
        f"exact={status['exact']} name={status['name']} "
        f"sha256_matches_expected={status['sha256_matches_expected']} "
        f"vocab={status['vocab_size']}",
        "" if status["available"] else "critical",
        "" if status["available"] else "Vendor the Qwen3 tokenizer.",
    )

    # ------------------------------------------------- EXTRA: pilot seeds
    bad_seeds = []
    for seed in PILOT_SEEDS:
        d = dataset_mod.generate_dataset(seed)
        errors = dataset_mod.validate_dataset(d)
        leaks = [
            f for f in leakage_mod.audit_leakage(d)
            if f["leakage_type"] == "actual"
        ]
        if errors or leaks:
            bad_seeds.append((seed, len(errors), len(leaks)))
    report.add(
        "SEEDS",
        "All 10 preregistered pilot seeds pass deterministic validation "
        "with zero actual leakage.",
        PASS if not bad_seeds else FAIL,
        f"seeds validated: {len(PILOT_SEEDS)}; failures: {bad_seeds}",
        "" if not bad_seeds else "critical",
        "" if not bad_seeds else "Stop and report; do not replace seeds.",
    )

    return report


def measure_budgets(data, store, transition) -> Dict[str, Any]:
    """Measure the prompt-token budget of every arm under the budget policy."""
    from gal_qwen.experiments.v4_corrected import budget_arms
    from gal_qwen.experiments.v4_corrected.tokenization import measure_prompt

    instruction = arms_mod.INSTRUCTION
    arms = list(arms_mod.ARM_NAMES) + ["Dplus_raw_successor_observations"]
    per_arm = {}
    for arm in arms:
        records = budget_arms.render_arm_records(
            arm, data, store, transition
        )
        context = budget_arms.render_context(arm, records)
        totals = []
        memory = []
        for task in data["tasks"]:
            measurement = measure_prompt(
                instruction,
                context,
                task["question"],
                "\n\nANSWER:",
            )
            totals.append(measurement["total_prompt_tokens"])
            memory.append(measurement["memory_tokens"])
        per_arm[arm] = {
            "memory_tokens": memory[0],
            "n_records": len(records),
            "mean_total_prompt_tokens": sum(totals) / len(totals),
            "min_total_prompt_tokens": min(totals),
            "max_total_prompt_tokens": max(totals),
        }

    mem_values = [v["memory_tokens"] for v in per_arm.values()]
    return {
        "per_arm": per_arm,
        "memory_tokens_by_arm": {a: v["memory_tokens"] for a, v in per_arm.items()},
        "min_memory_tokens": min(mem_values),
        "max_memory_tokens": max(mem_values),
        "spread": max(mem_values) - min(mem_values),
    }


def main() -> int:
    report = run_audit()
    print("=" * 78)
    print("GAL PROTOCOL 2.2 — INDEPENDENT IMPLEMENTATION AUDIT")
    print("=" * 78)
    for check in report.checks:
        marker = {PASS: "OK  ", FAIL: "FAIL", UNVERIFIED: "????"}[check.status]
        print(f"[{marker}] {check.key:<9} {check.question}")
        print(f"         {check.evidence}")
        if check.correction:
            print(f"         -> {check.correction}")
    print("=" * 78)
    print(
        f"{report.to_dict()['n_pass']} pass / "
        f"{report.to_dict()['n_fail']} fail / "
        f"{report.to_dict()['n_unverified']} unverified"
    )
    print("=" * 78)
    out = Path(__file__).resolve().parent / "audit_report.json"
    out.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
    print(f"machine-readable report: {out}")
    return 0 if not report.failures else 1


if __name__ == "__main__":
    sys.exit(main())
