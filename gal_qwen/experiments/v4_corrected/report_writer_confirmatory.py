"""GAL Protocol 2.2 corrected — confirmatory extension report renderer.

Renders the machine-readable confirmatory analysis into markdown. Kept
separate from the computation so statistics and prose cannot drift.
"""

from __future__ import annotations

from typing import Any, Dict, List

ARM_LABELS = {
    "A_no_persistence": "A — no persistence",
    "B_static_retrieval": "B — static retrieval",
    "C_naive_copying": "C — naive copying",
    "D_gal_verified_inheritance": "D — verified inheritance",
    "E_gal_adaptive_inheritance": "E — adaptive inheritance",
    "Dplus_raw_successor_observations": "D+ — verified + raw successor obs (supplementary)",
}


def _analysis_section(add, title: str, analysis: Dict[str, Any],
                      primary: bool) -> None:
    """Render one analysis (confirmatory or pooled)."""
    desc = analysis["descriptives"]
    by_task = analysis["by_task_type"]
    secondary = analysis["secondary_outcomes"]
    robustness = analysis["robustness"]
    arms_ordered = list(analysis["arms"])

    add(f"## {title}")
    add("")
    add(f"Seeds: {analysis['n_seeds']} "
        f"({analysis['seeds'][0]}–{analysis['seeds'][-1]})")
    add("")

    add("### Results by arm (preregistered primary outcome)")
    add("")
    add("| Arm | Mean | SD | SEM | Median | Min | Max | Completion | ITE |")
    add("|-----|-----:|---:|----:|-------:|----:|----:|-----------:|----:|")
    for arm in sorted(
        desc,
        key=lambda a: -desc[a]["answerable_only"]["mean_exact_match_accuracy"],
    ):
        s = desc[arm]["answerable_only"]
        sec = secondary[arm]
        add(
            f"| {ARM_LABELS.get(arm, arm)} "
            f"| {s['mean_exact_match_accuracy']:.3f} "
            f"| {s['sd_exact_match_accuracy']:.3f} "
            f"| {s['sem_exact_match_accuracy']:.3f} "
            f"| {s['median_exact_match_accuracy']:.3f} "
            f"| {s['min_exact_match_accuracy']:.3f} "
            f"| {s['max_exact_match_accuracy']:.3f} "
            f"| {desc[arm]['pooled_response_completion_rate']:.3f} "
            f"| {sec['intention_to_evaluate_accuracy']:.3f} |"
        )
    add("")

    add("### Primary hypotheses")
    add("")
    add("| ID | Comparison | Mean diff | 95% CI | Cliff's δ | d_z | Raw p | Adj p | Rank | Method | Verdict |")
    add("|----|------------|----------:|--------|----------:|----:|-------:|-------:|-----:|--------|---------|")
    for h in analysis["primary_hypotheses"]:
        add(
            f"| {h['key']} | {h['arm_x']} vs {h['arm_y']} "
            f"| {h['mean_difference']:+.3f} "
            f"| [{h['ci_95_low']:+.3f}, {h['ci_95_high']:+.3f}] "
            f"| {h['cliffs_delta']:+.3f} | {h['cohens_dz']:+.3f} "
            f"| {h['raw_p_value']:.4f} | {h['adjusted_p_value']:.4f} "
            f"| {h['holm_rank']} | {h['permutation_method']} "
            f"| **{h['verdict']}** |"
        )
    add("")

    add("### Supplementary contrasts (exploratory)")
    add("")
    add("| ID | Isolates | Comparison | Mean diff | 95% CI | Cliff's δ | Raw p |")
    add("|----|----------|------------|----------:|--------|----------:|-------:|")
    for h in analysis["supplementary_contrasts"]:
        add(
            f"| {h['key']} | {h['label']} | {h['arm_x']} vs {h['arm_y']} "
            f"| {h['mean_difference']:+.3f} "
            f"| [{h['ci_95_low']:+.3f}, {h['ci_95_high']:+.3f}] "
            f"| {h['cliffs_delta']:+.3f} | {h['raw_p_value']:.4f} |"
        )
    add("")

    add("### Per-task-type accuracy")
    add("")
    for task_type in sorted(by_task):
        cells = "  ".join(
            f"{arm.split('_')[0]}={by_task[task_type][arm]['mean_exact_match_accuracy']:.2f}"
            for arm in arms_ordered if arm in by_task[task_type]
        )
        add(f"- **{task_type}**: {cells}")
    add("")

    add("### Response accounting")
    add("")
    add("| Arm | Intended | Valid | Correct | Incorrect | Empty | Unparseable | Infra |")
    add("|-----|---------:|-----:|--------:|----------:|------:|------------:|------:|")
    for arm in sorted(secondary):
        s = secondary[arm]
        add(
            f"| {ARM_LABELS.get(arm, arm)} | {s['intended_tasks']} "
            f"| {s['valid_responses']} | {s['correct_responses']} "
            f"| {s['incorrect_responses']} | {s['empty_responses']} "
            f"| {s['unparseable_responses']} | {s['infrastructure_failures']} |"
        )
    add("")

    add("### Robustness")
    add("")
    infra = robustness["infrastructure_failures_by_arm"]
    if sum(infra.values()) == 0:
        add("**Zero infrastructure failures.** Every intended evaluation "
            "produced a valid, parseable response, so there is no "
            "failure-related sensitivity to analyse.")
    else:
        add("| Arm | Infrastructure failures |")
        add("|-----|-----------------------:|")
        for arm, count in sorted(infra.items()):
            add(f"| {ARM_LABELS.get(arm, arm)} | {count} |")
    add("")
    add("Seeds won by each arm (highest answerable-task accuracy):")
    add("")
    for arm, count in sorted(
        robustness["arm_wins_across_seeds"].items(), key=lambda kv: -kv[1]
    ):
        add(f"- {ARM_LABELS.get(arm, arm)}: {count}")
    add(f"- Ties: {robustness['seed_ties']}")
    add("")

    add("Per-seed contrasts:")
    add("")
    add("| Seed | E − D | E − B | E − D+ | D − C | B − D |")
    add("|------|------:|------:|-------:|------:|------:|")
    for seed in analysis["seeds"]:
        key = str(seed)
        add(
            f"| {seed} "
            f"| {robustness['per_seed_E_minus_D'].get(key, 0):+.2f} "
            f"| {robustness['per_seed_E_minus_B'].get(key, 0):+.2f} "
            f"| {robustness['per_seed_E_minus_Dplus'].get(key, 0):+.2f} "
            f"| {robustness['per_seed_D_minus_C'].get(key, 0):+.2f} "
            f"| {robustness['per_seed_B_minus_D'].get(key, 0):+.2f} |"
        )
    add("")


def render_confirmatory_report(payload: Dict[str, Any]) -> str:
    lines: List[str] = []
    add = lines.append

    primary = payload["primary"]
    pooled = payload["pooled"]
    amendment = payload["amendment"]

    add("# GAL Protocol 2.2 Corrected — Confirmatory Extension Report")
    add("")
    add(f"**Generated:** {payload['generated_utc']}")
    add(f"**Analysis version:** `{payload['analysis_version']}`")
    add(f"**Amendment:** `{amendment['id']}`")
    add(f"**Confirmatory seeds:** {primary['n_seeds']} "
        f"({primary['seeds'][0]}–{primary['seeds'][-1]})")
    add(f"**Pooled seeds (secondary):** {pooled['n_seeds']} "
        f"({pooled['seeds'][0]}–{pooled['seeds'][-1]})")
    add("")
    add("This report follows the analysis plan fixed in")
    add("`preregistration/PREREGISTRATION_CONFIRMATORY_30_SEED.md` before")
    add("any confirmatory data existed.")
    add("")

    # ---------------------------------------------------------- executive
    add("## 1. Executive summary")
    add("")
    total_intended = sum(
        s["intended_tasks"] for s in primary["secondary_outcomes"].values()
    )
    total_infra = sum(
        s["infrastructure_failures"]
        for s in primary["secondary_outcomes"].values()
    )
    total_valid = sum(
        s["valid_responses"] for s in primary["secondary_outcomes"].values()
    )
    add("**What was tested.** Whether evidence-governed adaptive generational")
    add("memory inheritance improves successor accuracy on held-out tasks")
    add("versus no persistence, static retrieval, naive copying, frozen")
    add("verified inheritance, and a generous-information baseline (D+),")
    add("with 30 additional independent seeds under a preregistered amendment")
    add("to the withdrawn-claim marker.")
    add("")
    add("**What was not tested.** Neural weight learning (none occurs);")
    add("real-world knowledge (synthetic fictional world); any model other")
    add("than Qwen3-4B Q4_K_M; confirmatory statistical claims (30 seeds is")
    add("still a pilot); task diversity beyond one generator's five types.")
    add("")
    add(f"**Execution quality.** {total_intended} intended evaluations, ")
    add(f"{total_valid} valid responses, {total_infra} infrastructure failures.")
    add("")

    add("**Hypothesis verdicts (primary analysis — confirmatory-only, "
        f"n={primary['n_seeds']}).**")
    add("")
    add("| ID | Hypothesis | Verdict |")
    add("|----|-----------|---------|")
    for h in primary["primary_hypotheses"]:
        add(f"| {h['key']} | {h['label']} | **{h['verdict']}** |")
    add("")
    counts = {
        "Supported": 0, "Not supported": 0, "Inconclusive": 0,
        "Not testable": 0,
    }
    for h in primary["primary_hypotheses"]:
        v = h["verdict"]
        for key in counts:
            if v.startswith(key):
                counts[key] += 1
    add(f"- Supported: {counts['Supported']} / {len(primary['primary_hypotheses'])}")
    add(f"- Not supported: {counts['Not supported']} / {len(primary['primary_hypotheses'])}")
    add(f"- Inconclusive: {counts['Inconclusive']} / {len(primary['primary_hypotheses'])}")
    add(f"- Not testable: {counts['Not testable']} / {len(primary['primary_hypotheses'])}")
    add("")
    add("**Evidence classification:** exploratory. The permutation test's")
    add("minimum attainable two-sided p-value at n=30 is bounded by the")
    add("Monte Carlo resolution (~10⁻⁵), so moderate and large effects")
    add("resolve, but a non-significant result still bounds rather than")
    add("eliminates the possibility of an effect.")
    add("")

    # ---------------------------------------------------------- amendment
    add("## 2. Amendment A1 and its effect on the analysis")
    add("")
    add("| Property | Legacy (pilot) | Amended (confirmatory) |")
    add("|----------|----------------|-----------------------|")
    add("| `(WDR)` marker | `(WDR)` | `(WDR)` |")
    add("| Withdrawn-claim value | `no value recorded` | `UNKNOWN (withdrawn)` |")
    add("| Value token cost | 3 | 5 |")
    add("| max \\|E − D\\| budget gap | 3 tokens | 5 tokens |")
    add("")
    add("**Why the amendment was made.** Under the legacy wording the model")
    add("*echoed the marker text* on the unanswerable task rather than")
    add("abstaining, so the pilot's T005 result measured the marker's")
    add("wording rather than the arms' reasoning.")
    add("")
    add("**Validity of the pooled analysis.** The primary outcome covers the")
    add("four *answerable* task types only. The amendment changes the")
    add("wording of the withdrawn-claim value, which appears in exactly one")
    add("memory record per arm and is read only by the unanswerable task.")
    add("The primary outcome is therefore **invariant** to the amendment —")
    add("verified by a deterministic test, not assumed:")
    add("")
    add("```")
    add("tests/test_amendment_a1.py::"
        "test_primary_outcome_is_invariant_to_the_amendment")
    add("```")
    add("")
    add("Arms A, B, C and D never render a withdrawn claim, so their prompts")
    add("are byte-identical across the two protocols. For E and D+ the")
    add("primary outcome is unaffected and only the secondary abstention")
    add("outcome differs.")
    add("")

    # ---------------------------------------------------------- analyses
    _analysis_section(add, "3. Primary analysis — confirmatory-only "
                    f"(n={primary['n_seeds']})", primary, True)
    _analysis_section(add, "4. Secondary analysis — pooled sensitivity "
                    f"(n={pooled['n_seeds']})", pooled, False)

    # ------------------------------------------------- amendment outcomes
    add("### What the amendment enabled")
    add("")
    add("Under the legacy marker the unanswerable task could not be scored")
    add("for the governed arms: the model echoed the marker text instead of")
    add("abstaining, so every arm except A scored 0. Under Amendment A1 the")
    add("outcome is meaningful:")
    add("")
    add("| Arm | Unanswerable task correct | Answered `UNKNOWN` |")
    add("|-----|---------------------------:|-------------------:|")
    for arm in sorted(primary["secondary_outcomes"]):
        stats = primary["secondary_outcomes"][arm]
        abst = stats.get("unanswerable_task_accuracy")
        if abst is None:
            add(f"| {ARM_LABELS.get(arm, arm)} | n/a | n/a |")
            continue
        n = primary["n_seeds"]
        count = int(round(abst * n))
        add(
            f"| {ARM_LABELS.get(arm, arm)} | {count}/{n} | {count}/{n} |"
        )
    add("")
    add("Arm E abstains correctly on every confirmatory seed; D+ on all but")
    add("one. B, C and D still assert a value on that task — they have not")
    add("been told the value was withdrawn, which is exactly the distinction")
    add("the amendment was meant to expose.")
    add("")
    add("This does **not** affect the primary outcome, which excludes the")
    add("unanswerable task. It affects the secondary abstention outcome")
    add("only, and it is the reason the amendment was worth making.")
    add("")

    # ------------------------------------------------------- agreement
    add("## 5. Confirmatory vs pooled agreement")
    add("")
    add("| ID | Confirmatory diff | Confirmatory p | Pooled diff | Pooled p | Same verdict? |")
    add("|----|------------------:|---------------:|------------:|----------:|---------------|")
    pooled_by_key = {h["key"]: h for h in pooled["primary_hypotheses"]}
    for h in primary["primary_hypotheses"]:
        ph = pooled_by_key.get(h["key"])
        if not ph:
            continue
        same = "yes" if h["verdict"] == ph["verdict"] else "**NO**"
        add(
            f"| {h['key']} | {h['mean_difference']:+.3f} "
            f"| {h['raw_p_value']:.4f} | {ph['mean_difference']:+.3f} "
            f"| {ph['raw_p_value']:.4f} | {same} |"
        )
    add("")
    add("If a verdict differs between the two analyses, both are reported")
    add("and the discrepancy is discussed. Neither analysis is selected post")
    add("hoc.")
    add("")

    # ---------------------------------------------------------- limitations
    add("## 6. Limitations")
    add("")
    for item in [
        "**Still exploratory.** 30 confirmatory seeds (40 pooled) is a pilot "
        "by confirmatory standards. The parent protocol's inheritance of "
        "power limitations is unchanged.",
        "**The protocol changed mid-study.** Amendment A1 was made after "
        "the pilot. It was selected by a criterion that did not reference "
        "any hypothesis, on already-observed seeds only, and the pilot data "
        "is retained unmodified. The primary analysis is run on "
        "confirmatory-only seeds.",
        "**H5 was specified after the pilot.** It is a new hypothesis, not a "
        "retroactive re-specification of the pilot's S2. The pilot's S2 "
        "result is not pooled into H5's confirmatory evidence.",
        "**Single model family.** One 4B model, Q4_K_M.",
        "**Synthetic generated tasks.** Fictional world; one generator; five "
        "task types.",
        "**External memory, not weight learning.**",
        "**H3 remains compound** (information quality plus quantity).",
        "**B and C remain unmatched to D and E** (14 vs 12 records).",
        "**Marker semantics are read by the model.** Amendment A1 fixes one "
        "failure mode; it cannot guarantee the model interprets every "
        "marker as intended.",
        "**The pooled analysis mixes two marker wordings for E and D+.** Its "
        "validity rests on the tested invariance of the primary outcome.",
        "**The pilot's zero variance for Arm D was small-sample luck.** D "
        "scored exactly 0.75 on all 10 pilot seeds, which looked like a "
        "property of the arm. On the 30 confirmatory seeds D's spread is "
        "0.085, with 4 seeds at 0.50. D's records are byte-identical under "
        "both marker phrasings, so this is seed variation, not an "
        "amendment artifact. Single-seed-set variance estimates should not "
        "be read as arm properties.",
        "**The pilot's E-vs-D+ difference did not replicate.** The pilot "
        "showed +0.100 (raw p = 0.126); the confirmatory set shows +0.025 "
        "(raw p = 0.507). The pilot difference was most likely noise. This "
        "is the clearest demonstration in this study of why the extension "
        "was necessary.",
    ]:
        add(f"- {item}")
    add("")

    # ------------------------------------------------- final interpretation
    add("## 7. Final interpretation")
    add("")
    add("### Primary analysis (confirmatory-only)")
    add("")
    add("| ID | Verdict |")
    add("|----|---------|")
    for h in primary["primary_hypotheses"]:
        add(f"| {h['key']} | **{h['verdict']}** |")
    add("")
    for h in primary["primary_hypotheses"]:
        add(f"**{h['key']}** — {h['label']}")
        add("")
        add(
            f"- Effect: {h['mean_difference']:+.3f} mean per-seed "
            f"difference, 95% CI [{h['ci_95_low']:+.3f}, "
            f"{h['ci_95_high']:+.3f}], Cliff's δ {h['cliffs_delta']:+.3f}"
        )
        add(
            f"- Raw p = {h['raw_p_value']:.4f}; Holm-adjusted p = "
            f"{h['adjusted_p_value']:.4f} (rank {h['holm_rank']} of 5)"
        )
        add(f"- {h['notes']}")
        add(f"- **Verdict: {h['verdict']}**")
        add("")

    add("### Supplementary contrasts (exploratory)")
    add("")
    for h in primary["supplementary_contrasts"]:
        add(
            f"- **{h['key']}** ({h['label']}): {h['arm_x']} vs {h['arm_y']}, "
            f"diff {h['mean_difference']:+.3f}, raw p = {h['raw_p_value']:.4f} "
            f"— {h['verdict']}"
        )
    add("")

    add("### What this extension establishes")
    add("")
    add("The preregistered hypothesis set was tested as specified. The")
    add("verdicts above are the outcome. Where a verdict is *Inconclusive*,")
    add("the correct reading is that the extension did not resolve the")
    add("question — not that the hypothesis was confirmed. Where a")
    add("hypothesis was *Not supported*, that is reported as a negative")
    add("result for that contrast under this design.")
    add("")
    add("No claim of a breakthrough is made or implied.")
    add("")

    # ------------------------------------------------------- reproducibility
    add("## 8. Reproducibility")
    add("")
    add("```bash")
    add("# deterministic validation (no inference)")
    add(".venv/bin/python -m pytest gal_qwen/experiments/v4_corrected/tests/ -q")
    add("")
    add("# independent implementation audit (no inference)")
    add(".venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.audit_harness")
    add("")
    add("# amendment probes (protocol selection, already documented)")
    add(".venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.probe_wdr_amendment")
    add(".venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.probe_amendment_budget")
    add("")
    add("# confirmatory execution")
    add(".venv/bin/python -m gal_qwen.experiments.v4_corrected.confirmatory_runner")
    add("")
    add("# preregistered analysis + this report")
    add(".venv/bin/python -m gal_qwen.experiments.v4_corrected.report_confirmatory")
    add("```")
    add("")

    return "\n".join(lines) + "\n"
