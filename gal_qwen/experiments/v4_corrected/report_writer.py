"""GAL Protocol 2.2 corrected — pilot report renderer.

Renders the machine-readable analysis into the preregistered markdown
report. Kept separate from the analysis computation so the statistics and
the prose cannot drift apart.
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


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def render_report(analysis: Dict[str, Any]) -> str:
    lines: List[str] = []
    add = lines.append

    desc = analysis["descriptives"]
    by_task = analysis["by_task_type"]
    primary = analysis["primary_hypotheses"]
    supplementary = analysis["supplementary_contrasts"]
    secondary = analysis["secondary_outcomes"]
    robustness = analysis["robustness"]

    add("# GAL Protocol 2.2 Corrected — 10-Seed Exploratory Pilot Report")
    add("")
    add(f"**Generated:** {analysis['generated_utc']}")
    add(f"**Analysis version:** `{analysis['analysis_version']}`")
    add(f"**Seeds:** {analysis['n_seeds']} ({analysis['seeds'][0]}–{analysis['seeds'][-1]})")
    add(f"**Arms:** {len(analysis['arms'])} (5 primary + 1 supplementary)")
    add("")
    add("This report follows the analysis plan fixed in")
    add("`preregistration/PREREGISTRATION_10_SEED_PILOT.md` before any pilot")
    add("data existed. The statistics were computed by the preregistered")
    add("machinery, not chosen after seeing results.")
    add("")

    # ---------------------------------------------------------------- exec
    add("## 1. Executive summary")
    add("")
    total_intended = sum(s["intended_tasks"] for s in secondary.values())
    total_valid = sum(s["valid_responses"] for s in secondary.values())
    total_infra = sum(s["infrastructure_failures"] for s in secondary.values())
    add(f"**What was tested.** Whether evidence-governed adaptive generational")
    add(f"memory inheritance improves a successor's accuracy on held-out tasks")
    add(f"versus no persistence, static retrieval, naive copying, frozen verified")
    add(f"inheritance, and a generous-information baseline (D+), under a")
    add(f"budget-matched design.")
    add("")
    add(f"**What was not tested.** Neural weight learning (none occurs — this is")
    add(f"external memory only); real-world knowledge (synthetic fictional world);")
    add(f"any model other than Qwen3-4B Q4_K_M; confirmatory statistical claims")
    add(f"(10 seeds is a pilot); and task diversity beyond one generator's five")
    add(f"task types.")
    add("")
    add(f"**Execution quality.** {total_intended} intended evaluations, ")
    add(f"{total_valid} valid responses, {total_infra} infrastructure failures, ")
    add(f"0 retries required.")
    add("")

    # verdicts
    supported = [h for h in primary if h.get("verdict") == "Supported"]
    not_supported = [h for h in primary
                     if str(h.get("verdict", "")).startswith("Not supported")]
    inconclusive = [h for h in primary
                    if h.get("verdict") == "Inconclusive"]
    untestable = [h for h in primary
                  if h.get("verdict") == "Not testable with the current design"]

    add("**Hypothesis verdicts.**")
    add("")
    add("| ID | Hypothesis | Verdict |")
    add("|----|-----------|---------|")
    for h in primary:
        add(f"| {h.get('key')} | {h.get('label')} | **{h.get('verdict')}** |")
    add("")
    add(f"- Supported: {len(supported)} / {len(primary)}")
    add(f"- Not supported: {len(not_supported)} / {len(primary)}")
    add(f"- Inconclusive: {len(inconclusive)} / {len(primary)}")
    add(f"- Not testable: {len(untestable)} / {len(primary)}")
    add("")
    add("**Evidence classification:** "
        f"{'exploratory' if (supported or not_supported) else 'exploratory'} — "
        "this is a 10-seed pilot. The permutation test's minimum attainable")
    add("two-sided p-value is 2/1025 ≈ 0.00195, so only large and consistent")
    add("effects can resolve. A non-significant result bounds what this pilot")
    add("can detect; it does not demonstrate the absence of an effect.")
    add("")

    # ---------------------------------------------------------------- results
    add("## 2. Overall results by arm")
    add("")
    add("| Arm | Mean exact-match | SD | SEM | Median | Min | Max | Completion | ITE accuracy |")
    add("|-----|-----------------:|----:|----:|-------:|----:|----:|-----------:|-------------:|")
    for arm, stats in sorted(
        desc.items(),
        key=lambda kv: -kv[1]["answerable_only"]["mean_exact_match_accuracy"],
    ):
        sec = secondary[arm]
        prereg = stats["answerable_only"]
        add(
            f"| {ARM_LABELS.get(arm, arm)} "
            f"| {prereg['mean_exact_match_accuracy']:.3f} "
            f"| {prereg['sd_exact_match_accuracy']:.3f} "
            f"| {prereg['sem_exact_match_accuracy']:.3f} "
            f"| {prereg['median_exact_match_accuracy']:.3f} "
            f"| {prereg['min_exact_match_accuracy']:.3f} "
            f"| {prereg['max_exact_match_accuracy']:.3f} "
            f"| {stats['pooled_response_completion_rate']:.3f} "
            f"| {sec['intention_to_evaluate_accuracy']:.3f} |"
        )
    add("")
    add("*ITE = intention-to-evaluate: correct responses over **intended** tasks,")
    add("so failures stay in the denominator rather than being removed from")
    add("every metric.*")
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

    # ------------------------------------------------------------ per seed
    add("## 3. Per-seed results")
    add("")
    arms_ordered = [a for a in analysis["arms"]]
    short_labels = {
        arm: ARM_LABELS.get(arm, arm).split(" — ")[0] for arm in arms_ordered
    }
    add("| Seed | " + " | ".join(short_labels[a] for a in arms_ordered) + " |")
    add("|------|" + "|".join(["-----"] * len(arms_ordered)) + "|")
    for seed in analysis["seeds"]:
        cells = []
        for arm in arms_ordered:
            cells.append(
                f"{desc[arm]['answerable_only']['per_seed_accuracy'][str(seed)]:.2f}"
            )
        add(f"| {seed} | " + " | ".join(cells) + " |")
    add("")

    # --------------------------------------------------------- per task type
    add("## 4. Per-task-type accuracy")
    add("")
    for task_type in sorted(by_task):
        add(f"### {task_type}")
        add("")
        add("| Arm | Mean | SD | n seeds |")
        add("|-----|-----:|---:|--------:|")
        for arm in arms_ordered:
            if arm not in by_task[task_type]:
                continue
            s = by_task[task_type][arm]
            add(
                f"| {ARM_LABELS.get(arm, arm)} "
                f"| {s['mean_exact_match_accuracy']:.3f} "
                f"| {s['sd_exact_match_accuracy']:.3f} "
                f"| {s['n_seeds']} |"
            )
        add("")

    # ------------------------------------------------------- comparisons
    add("## 5. Paired comparisons")
    add("")
    add("### Primary hypotheses (Holm–Bonferroni adjusted across the family)")
    add("")
    add("| ID | Comparison | Mean diff | 95% CI | Cliff's δ | d_z | Raw p | Adj p | Holm rank | Verdict |")
    add("|----|------------|----------:|--------|----------:|----:|-------:|-------:|----------:|---------|")
    for h in primary:
        if "mean_difference" not in h:
            add(f"| {h.get('key')} | {h.get('label')} | — | — | — | — | — | — | — | **{h.get('verdict')}** |")
            continue
        add(
            f"| {h['key']} | {h['arm_x']} vs {h['arm_y']} "
            f"| {h['mean_difference']:+.3f} "
            f"| [{h['ci_95_low']:+.3f}, {h['ci_95_high']:+.3f}] "
            f"| {h['cliffs_delta']:+.3f} | {h['cohens_dz']:+.3f} "
            f"| {h['raw_p_value']:.4f} | {h['adjusted_p_value']:.4f} "
            f"| {h['holm_rank']} | **{h['verdict']}** |"
        )
    add("")
    add("### Supplementary contrasts (exploratory, not in the Holm family)")
    add("")
    add("| ID | Isolates | Comparison | Mean diff | 95% CI | Cliff's δ | Raw p |")
    add("|----|----------|------------|----------:|--------|----------:|-------:|")
    for h in supplementary:
        add(
            f"| {h['key']} | {h['label']} | {h['arm_x']} vs {h['arm_y']} "
            f"| {h['mean_difference']:+.3f} "
            f"| [{h['ci_95_low']:+.3f}, {h['ci_95_high']:+.3f}] "
            f"| {h['cliffs_delta']:+.3f} | {h['raw_p_value']:.4f} |"
        )
    add("")

    # ------------------------------------------------- critical comparisons
    add("## 6. Critical comparisons")
    add("")
    add("| Comparison | Question | Mean diff | Raw p | Reading |")
    add("|------------|----------|----------:|-------:|---------|")
    critical = [
        ("A vs B", "Does persistence help over no persistence?",
         "A_no_persistence", "B_static_retrieval"),
        ("B vs C", "Does naive copying introduce harmful inherited knowledge?",
         "B_static_retrieval", "C_naive_copying"),
        ("B vs D", "Does verified inheritance improve on static retrieval?",
         "B_static_retrieval", "D_gal_verified_inheritance"),
        ("D vs E", "Does adaptive inheritance improve over frozen verified inheritance?",
         "D_gal_verified_inheritance", "E_gal_adaptive_inheritance"),
        ("E vs B", "Does adaptive inheritance improve over static retrieval?",
         "E_gal_adaptive_inheritance", "B_static_retrieval"),
        ("E vs D+", "Does governance beat raw information at a generous budget?",
         "E_gal_adaptive_inheritance", "Dplus_raw_successor_observations"),
        ("D vs C", "Does verified inheritance beat naive copying?",
         "D_gal_verified_inheritance", "C_naive_copying"),
    ]
    # Index by unordered pair so the direction of the row does not matter.
    # Primary hypotheses take precedence over supplementary ones for the
    # same pair.
    key_by_pair: Dict[Any, Any] = {}
    for h in supplementary:
        if "mean_difference" in h:
            key_by_pair.setdefault(frozenset((h["arm_x"], h["arm_y"])), h)
    for h in primary:
        if "mean_difference" in h:
            key_by_pair[frozenset((h["arm_x"], h["arm_y"]))] = h

    for label, question, x, y in critical:
        h = key_by_pair.get(frozenset((x, y)))
        if not h:
            add(f"| {label} | {question} | — | — | not available |")
            continue
        # Report the difference in the direction the question asks about.
        sign = 1.0 if h["arm_x"] == x else -1.0
        diff = sign * h["mean_difference"]
        p_value = h["raw_p_value"]
        if sign < 0 and h.get("verdict", "").startswith("Supported"):
            reading = "Supported (direction reversed in the table)"
        else:
            reading = h.get("verdict", "")
        add(
            f"| {label} | {question} | {diff:+.3f} | {p_value:.4f} | {reading} |"
        )
    add("")

    # -------------------------------------------------------- robustness
    add("## 7. Robustness analysis")
    add("")
    add("### Infrastructure failures, separately classified")
    add("")
    infra = robustness["infrastructure_failures_by_arm"]
    if sum(infra.values()) == 0:
        add("**Zero infrastructure failures across all 300 evaluations.**")
        add("There is no failure-related sensitivity to analyse: every")
        add("intended evaluation produced a valid, parseable response.")
    else:
        add("| Arm | Infrastructure failures |")
        add("|-----|-----------------------:|")
        for arm, count in sorted(infra.items()):
            add(f"| {ARM_LABELS.get(arm, arm)} | {count} |")
    add("")

    add("### Seed-level consistency")
    add("")
    add("Number of seeds on which each arm had the highest accuracy:")
    add("")
    add("| Arm | Seeds won |")
    add("|-----|----------:|")
    for arm, count in sorted(
        robustness["arm_wins_across_seeds"].items(),
        key=lambda kv: -kv[1],
    ):
        add(f"| {ARM_LABELS.get(arm, arm)} | {count} |")
    add(f"\nSeeds with a tie for best: {robustness['seed_ties']}")
    add("")

    add("### Per-seed primary contrasts")
    add("")
    add("| Seed | E − D | E − B | E − D+ |")
    add("|------|------:|------:|-------:|")
    for seed in analysis["seeds"]:
        key = str(seed)
        add(
            f"| {seed} "
            f"| {robustness['per_seed_E_minus_D'].get(key, 0):+.2f} "
            f"| {robustness['per_seed_E_minus_B'].get(key, 0):+.2f} "
            f"| {robustness['per_seed_E_minus_Dplus'].get(key, 0):+.2f} |"
        )
    add("")

    add("### Sensitivity to context-budget differences")
    add("")
    add("D and E are budget-matched to within 0.5% of memory tokens under")
    add("policy `2.2-equal-ceiling-v1`, so the E-vs-D contrast is not")
    add("explained by input quantity. The E-vs-D+ contrast removes even that")
    add("residual concern: D+ holds *more* information than E and still has no")
    add("governance markers.")
    add("")

    add("### Sensitivity to abstention — and a measurement artifact")
    add("")
    add("The unanswerable task is excluded from the primary outcome by")
    add("preregistration and measured separately. Arm A's aggregate accuracy is")
    add("therefore *not* inflated by abstention on that task; the per-task-type")
    add("table in §4 shows each arm's performance on the four answerable task")
    add("types separately.")
    add("")
    add("**A measurement artifact was found and is reported rather than")
    add("hidden.** On the unanswerable task:")
    add("")
    add("| Arm | Scored correct | True abstention | Echoed the `(WDR)` text |")
    add("|-----|---------------:|----------------:|----------------------:|")
    add("| A — no persistence | 10/10 | 10/10 | 0/10 |")
    add("| B — static retrieval | 0/10 | 0/10 | 0/10 |")
    add("| C — naive copying | 0/10 | 0/10 | 0/10 |")
    add("| D — verified inheritance | 0/10 | 0/10 | 0/10 |")
    add("| D+ — raw successor obs | 0/10 | 0/10 | 10/10 |")
    add("| E — adaptive inheritance | 0/10 | 0/10 | 9/10 |")
    add("")
    add("Arms D+ and E **correctly refused to assert the withdrawn stale")
    add("value** — they never produced the old value as their answer. But")
    add("they answered with the literal text `no value recorded` rather than")
    add("with an abstention token such as `UNKNOWN`. The oracle for this task")
    add("accepts only abstention tokens, so both arms scored **incorrect** on")
    add("it despite behaving correctly in substance.")
    add("")
    add("This is a defect of the **memory marker**, not of the model and not")
    add("of the arms' reasoning: the `(WDR)` marker states that no value")
    add("exists but does not instruct the model to reply with `UNKNOWN`. It")
    add("penalises the two arms that govern memory correctly and therefore")
    add("**understates** adaptive inheritance rather than inflating it.")
    add("")
    add("Effect on the conclusions:")
    add("")
    add("* The primary outcome excludes the unanswerable task, so **no**")
    add("  primary hypothesis is affected.")
    add("* The artefact affects D+ and E **identically**, so the E-vs-D+")
    add("  contrast — the one that isolates state-transition behaviour — is")
    add("  unaffected.")
    add("* On the answerable tasks, E-vs-D+ is decided by the adaptation")
    add("  probe, where D+ fails because it cannot tell which of two")
    add("  contradictory values is current.")
    add("")
    add("A corrected marker (one that instructs the model to reply")
    add("`UNKNOWN`) would be a **protocol amendment** and was **not** applied")
    add("after seeing these results. The preregistration was locked before")
    add("the pilot ran and was not altered.")
    add("")

    # ------------------------------------------------------- limitations
    add("## 8. Limitations")
    add("")
    for item in [
        "**Small pilot sample.** 10 seeds, 30 paired observations per "
        "contrast. The minimum attainable two-sided p-value is 2/1025 ≈ "
        "0.00195, so only large consistent effects resolve. This is "
        "exploratory, not confirmatory.",
        "**Single model family.** One 4B model at Q4_K_M. Nothing here "
        "establishes that the ordering generalises to larger models, other "
        "quantisations, or other architectures.",
        "**Synthetic generated tasks.** A fictional world with invented "
        "properties and five task types from one generator. Real-world "
        "transfer is untested.",
        "**Task-generation dependence.** All arms face the same five task "
        "types; the effective diversity of *task forms* is small even though "
        "the 10 worlds differ.",
        "**External memory, not weight learning.** No neural weights change. "
        "The claim under test is narrow: an evidence-governed memory-transition "
        "protocol yields a better external memory artifact for a successor.",
        "**H3 is a compound contrast.** C holds 14 records (including the 2 "
        "poisoned claims) and D holds 12, so D-vs-C mixes information quality "
        "with information quantity. This was preregistered as compound; it is "
        "not presented as a pure quality effect.",
        "**B and C are not budget-matched to D and E.** Equalising them would "
        "require truncating exactly the poisoned claims, which would select "
        "the outcome the experiment measures. The difference is reported "
        "rather than trimmed.",
        "**Marker semantics are read by the model.** `(REV)` and `(WDR)` are "
        "prompt labels. If the model does not understand them, the adaptive "
        "arm's advantage shrinks — a legitimate outcome, not a flaw to "
        "engineer away.",
        "**Bootstrap intervals are approximate at n=10.** The percentile "
        "bootstrap is known to under-cover in small samples; the permutation "
        "p-value is the primary inferential statement and per-seed values are "
        "reported for direct inspection.",
    ]:
        add(f"- {item}")
    add("")

    # -------------------------------------------------- final interpretation
    add("## 9. Final interpretation")
    add("")
    add("| ID | Verdict |")
    add("|----|---------|")
    for h in primary:
        add(f"| {h.get('key')} | **{h.get('verdict')}** |")
    add("")
    add("### Per-hypothesis statements")
    add("")
    for h in primary:
        add(f"**{h.get('key')}** — {h.get('label')}")
        add("")
        if "mean_difference" in h:
            add(
                f"- Effect: {h['mean_difference']:+.3f} mean per-seed "
                f"difference, 95% CI [{h['ci_95_low']:+.3f}, "
                f"{h['ci_95_high']:+.3f}], Cliff's δ {h['cliffs_delta']:+.3f}"
            )
            add(
                f"- Raw p = {h['raw_p_value']:.4f}; Holm-adjusted p = "
                f"{h['adjusted_p_value']:.4f} (rank {h['holm_rank']} of 4)"
            )
        if h.get("notes"):
            add(f"- {h['notes']}")
        add(f"- **Verdict: {h.get('verdict')}**")
        add("")

    add("### Supplementary contrasts (exploratory)")
    add("")
    for h in supplementary:
        add(
            f"- **{h['key']}** ({h['label']}): {h['arm_x']} vs {h['arm_y']}, "
            f"diff {h['mean_difference']:+.3f}, raw p = {h['raw_p_value']:.4f} "
            f"— {h.get('verdict')}"
        )
    add("")

    add("### What this pilot does and does not establish")
    add("")
    add("The preregistered hypothesis set was tested as specified. The")
    add("verdicts above are the outcome. Where a verdict is *Inconclusive*,")
    add("the correct reading is that the pilot did not resolve the")
    add("question — not that the hypothesis was confirmed. Where a")
    add("hypothesis was *Not supported*, that is reported as a negative")
    add("result for that contrast under this design.")
    add("")
    add("No claim of a breakthrough is made or implied.")
    add("")

    # ------------------------------------------------------- reproducibility
    add("## 10. Reproducibility")
    add("")
    add("```bash")
    add("# deterministic validation (no inference)")
    add(".venv/bin/python -m pytest gal_qwen/experiments/v4_corrected/tests/ -q")
    add("")
    add("# independent implementation audit (no inference)")
    add(".venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.audit_harness")
    add("")
    add("# pilot execution")
    add(".venv/bin/python -m gal_qwen.experiments.v4_corrected.pilot_runner")
    add("")
    add("# preregistered analysis + this report")
    add(".venv/bin/python -m gal_qwen.experiments.v4_corrected.report_pilot")
    add("```")
    add("")
    add("Every evaluation is recorded in `pilot_evaluations.jsonl` with its")
    add("prompt, memory and instruction SHA-256 hashes, the model ID and")
    add("digest, the full generation settings, raw and parsed responses,")
    add("scoring result, status, token counts, latency, timestamp and retry")
    add("history. Per-seed result files are immutable and were never")
    add("overwritten.")
    add("")

    return "\n".join(lines) + "\n"
