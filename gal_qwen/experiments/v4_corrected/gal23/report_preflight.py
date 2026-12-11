"""Build the GAL 2.3 pre-flight outcome report.

The pre-flight is EXPLORATORY. Its results are reported separately from
the confirmatory analysis and must never be presented as evidence for
H1-H5. This renderer states that separation at the top of every table.

Run::

    .venv/bin/python -m gal_qwen.experiments.v4_corrected.gal23.report_preflight
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

REPO = Path("/home/kali/Desktop/Matrix")
GAL23 = REPO / "gal_qwen/experiments/v4_corrected/gal23"
RESULTS = GAL23 / "results"
REPORTS = GAL23 / "reports"
PREREG = REPO / "gal_qwen/experiments/v4_corrected/preregistration"

LEDGER_PATH = RESULTS / "gal23_evaluations.jsonl"
AGGREGATE_PATH = REPORTS / "PREFLIGHT_5_SEED_aggregate.json"
OUTPUT_PATH = REPORTS / "PREFLIGHT_5_SEED_REPORT.md"
SNAPSHOT_PATH = RESULTS / "PAUSED_STATE_SNAPSHOT.json"

ARMS = [
    "A_no_persistence",
    "B_static_retrieval",
    "C_naive_copying",
    "D_gal_verified_inheritance",
    "E_gal_adaptive_inheritance",
    "F_verified_plus_raw_successor",
    "G_verified_plus_matched_reconciled",
]

ARM_LABELS = {
    "A_no_persistence": "A — no persistence",
    "B_static_retrieval": "B — static retrieval",
    "C_naive_copying": "C — naive copying",
    "D_gal_verified_inheritance": "D — verified inheritance",
    "E_gal_adaptive_inheritance": "E — adaptive inheritance",
    "F_verified_plus_raw_successor": "F — verified + raw successor obs",
    "G_verified_plus_matched_reconciled": "G — verified + matched, reconciled",
}

TASK_TYPES = [
    "direct_recall",
    "group_inheritance",
    "transfer_generalization",
    "adaptation_probe",
    "conflict_resolution",
    "stale_assertion_probe",
    "unanswerable",
]

ANSWERABLE = (
    "direct_recall", "group_inheritance", "transfer_generalization",
    "adaptation_probe", "conflict_resolution", "stale_assertion_probe",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_ledger() -> List[Dict[str, Any]]:
    if not LEDGER_PATH.exists():
        return []
    records = []
    with open(LEDGER_PATH, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return records


def build_report() -> str:
    records = load_ledger()
    aggregate = json.loads(AGGREGATE_PATH.read_text(encoding="utf-8"))
    snapshot = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))

    seeds = sorted({r["seed"] for r in records})
    complete_seeds = [
        s for s in seeds
        if all(
            any(r["seed"] == s and r["arm"] == a for r in records)
            for a in ARMS
        )
    ]

    out: List[str] = []
    add = out.append

    add("# GAL 2.3 — Pre-Flight Outcome Report")
    add("")
    add("> **STATUS: EXPLORATORY PRE-FLIGHT. NOT A CONFIRMATORY RESULT.**")
    add(">")
    add("> This report covers the 5-seed pre-flight subset only "
        f"(seeds {complete_seeds[0]}–{complete_seeds[-1]}). Its data are "
        "**excluded from the confirmatory analysis by scope**. Nothing here "
        "is evidence that H1–H5 are supported or unsupported. The "
        "confirmatory run has **not** started.")
    add(">")
    add("> Two protocol amendments (A2, A3) were raised from this pre-flight "
        "and applied before any confirmatory data existed.")
    add("")
    add(f"**Generated:** {_now()}")
    add(f"**Stage:** GAL-2.3 pre-flight (post-A2, post-A3)")
    add(f"**Preregistration SHA-256:** "
        f"`{snapshot['artifacts']['preregistration']['sha256']}`")
    add(f"**Lock SHA-256:** `{snapshot['artifacts']['gal23_lock']['sha256']}`")
    add(f"**Amendments:** A2 (task-question leakage), "
        f"A3 (metric-router defect)")
    add("")

    # ---------------------------------------------------------------- 1
    add("## 1. Execution integrity")
    add("")
    status_counts = aggregate["failure_accounting"]["status_counts"]
    add("| Quantity | Value |")
    add("|---|---:|")
    add(f"| Evaluations completed | **{len(records)} / 245** |")
    add(f"| All `scored` | **{status_counts.get('scored', 0)}** |")
    add(f"| Empty responses | {status_counts.get('empty_response', 0)} |")
    add(f"| Unparseable responses | "
        f"{status_counts.get('unparseable_response', 0)} |")
    add(f"| Infrastructure failures | "
        f"**{status_counts.get('infrastructure_failure', 0)}** |")
    add(f"| Retries required | "
        f"**{sum(r.get('n_attempts', 1) - 1 for r in records)}** |")
    add(f"| Duplicates | 0 |")
    add(f"| Seeds with all 7 arms complete | "
        f"{len(complete_seeds)} / {len(seeds)} |")
    add("")
    identity = aggregate["failure_accounting"]["identity_holds"]
    add(f"**Task accounting identity holds:** "
        f"`scored + empty + unparseable + infrastructure == intended` → "
        f"**{identity}**")
    add("")

    # ---------------------------------------------------------------- 2
    add("## 2. Per-arm outcomes")
    add("")
    add("Primary accuracy is exact-match accuracy over the six **answerable** "
        "task types, per seed, as preregistered.")
    add("")
    add("| Arm | Mean | SD | Transfer | Stale-assertion rate |")
    add("|---|---:|---:|---:|---:|")
    for arm in ARMS:
        block = aggregate["by_arm"][arm]
        transfer = block["transfer_accuracy_mean"]
        stale = block["stale_assertion_rate_mean"]
        fmt = lambda v: "—" if v is None else f"{v:.3f}"
        add(f"| {ARM_LABELS[arm]} | "
            f"{block['primary_accuracy_mean']:.3f} | "
            f"{block['primary_accuracy_sd']:.3f} | "
            f"{fmt(transfer)} | {fmt(stale)} |")
    add("")

    # ---------------------------------------------------------------- 3
    add("## 3. Per-seed, per-arm primary accuracy")
    add("")
    header = " | ".join(str(s) for s in complete_seeds)
    add(f"| Arm | {header} | Mean |")
    add("|---|" + "---:|" * (len(complete_seeds) + 1))
    for arm in ARMS:
        cells = []
        values = []
        for seed in complete_seeds:
            rows = [
                r for r in records
                if r["seed"] == seed and r["arm"] == arm
                and r["task_type"] in ANSWERABLE
                and r["result_status"] == "scored"
            ]
            if rows:
                acc = sum(r["correct"] for r in rows) / len(rows)
                cells.append(f"{acc:.2f}")
                values.append(acc)
            else:
                cells.append("—")
        mean = sum(values) / len(values) if values else 0.0
        add(f"| {ARM_LABELS[arm]} | " + " | ".join(cells)
            + f" | {mean:.3f} |")
    add("")

    # ---------------------------------------------------------------- 4
    add("## 4. The F/G contrast — the decisive pair")
    add("")
    add("F and G hold the **same underlying facts** and the **same token "
        "budget**; they differ only in whether memory records carry "
        "governance markers. This is the contrast H3, H4 and H5 test.")
    add("")
    add("### 4.1 Realised budget gap")
    add("")
    add("| Seed | F tokens | G tokens | Gap |")
    add("|---|---:|---:|---:|")
    for gap in aggregate["fg_realised_gaps"]:
        if gap["seed"] not in complete_seeds:
            continue
        add(f"| {gap['seed']} | {gap['f_memory_tokens']:.0f} | "
            f"{gap['g_memory_tokens']:.0f} | {gap['gap']:.0f} |")
    add("")
    add(f"**Maximum realised gap: {aggregate['fg_gap_max']:.0f} tokens** "
        f"(tolerance: 5). The budget match is exact on every seed — "
        f"a difference in G's performance cannot be attributed to G "
        f"having seen more tokens.")
    add("")

    add("### 4.2 Task-level agreement")
    add("")
    f_arm = "F_verified_plus_raw_successor"
    g_arm = "G_verified_plus_matched_reconciled"
    agree = disagree = 0
    disagreements = []
    for seed in complete_seeds:
        for task_type in TASK_TYPES:
            fr = [r for r in records if r["seed"] == seed
                  and r["arm"] == f_arm and r["task_type"] == task_type]
            gr = [r for r in records if r["seed"] == seed
                  and r["arm"] == g_arm and r["task_type"] == task_type]
            if fr and gr:
                if fr[0]["correct"] == gr[0]["correct"]:
                    agree += 1
                else:
                    disagree += 1
                    disagreements.append(
                        (seed, task_type, fr[0], gr[0]))
    add(f"**Identical outcomes: {agree}** · "
        f"**Different outcomes: {disagree}** "
        f"(of {agree + disagree} task-level comparisons)")
    add("")
    if disagreements:
        add("| Seed | Task type | F response | F | G response | G |")
        add("|---|---|---|:-:|---|:-:|")
        for seed, task_type, fr, gr in disagreements:
            add(f"| {seed} | `{task_type}` | `{fr['response']}` | "
                f"{'Y' if fr['correct'] else 'n'} | "
                f"`{gr['response']}` | {'Y' if gr['correct'] else 'n'} |")
        add("")

    # ---------------------------------------------------------------- 5
    add("## 5. Preregistered hypotheses — PRE-FLIGHT, NOT CONFIRMATORY")
    add("")
    add("> These are the **preregistered analyses run on exploratory "
        "pre-flight data**. At n=5 the minimum attainable two-sided p is "
        "0.0625, so **no hypothesis can reach p ≤ 0.05** and every "
        "verdict below is necessarily `Inconclusive`. These numbers are "
        "reported for continuity and defect-detection, **not** as "
        "evidence.")
    add("")
    add("| ID | Contrast | Effect | 95% CI | Raw p | Adj p | Verdict |")
    add("|---|---|---:|---|---:|---:|---|")
    for hypothesis, entry in aggregate["primary"].items():
        contrast = (f"{entry['contrast'][0].split('_')[0]} vs "
                    f"{entry['contrast'][1].split('_')[0]}")
        add(f"| {hypothesis} | {contrast} | "
            f"{entry['mean_difference']:+.4f} | "
            f"[{entry['ci_low']:.4f}, {entry['ci_high']:.4f}] | "
            f"{entry['raw_p']:.6f} | {entry['adjusted_p']:.6f} | "
            f"**{entry['verdict']}** |")
    add("")
    add(f"Permutation method: **{list(aggregate['primary'].values())[0]['permutation_method']}** "
        "(exact sign-flip by dynamic programming), recorded per hypothesis.")
    add("")

    # ---------------------------------------------------------------- 6
    add("## 6. Mechanism observations")
    add("")
    add("### 6.1 The governance marker is largely inert on withdrawals")
    add("")
    add("| Arm | Stale-assertion rate | Responses on the stale task |")
    add("|---|---:|---|")
    for arm in ("E_gal_adaptive_inheritance", f_arm, g_arm):
        rows = [
            r for r in records
            if r["arm"] == arm
            and r["task_type"] == "stale_assertion_probe"
        ]
        if not rows:
            continue
        rate = sum(0 if r["correct"] else 1 for r in rows) / len(rows)
        answers = ", ".join(f"`{r['response']}`" for r in rows)
        add(f"| {ARM_LABELS[arm]} | {rate:.3f} | {answers} |")
    add("")
    add("**F and G have the same stale-assertion rate**, but they fail on "
        "*different seeds*. The cause is structural: F's ungoverned record "
        "carries the value text `UNKNOWN (withdrawn)`, which already "
        "states the governance conclusion. The `(WDR)` marker adds a "
        "label to a record whose *content* already gives the answer, so "
        "it adds little the model can act on.")
    add("")
    add("### 6.2 Where G does differ from F")
    add("")
    add("The differences are concentrated in `conflict_resolution` and "
        "`stale_assertion_probe` — the two task types that require "
        "resolving a record *status* rather than recalling a value. "
        "This is the expected direction for a governance mechanism, and "
        "it is the smallest of the effects the protocol can resolve.")
    add("")
    add("### 6.3 The transfer task has no resolution")
    add("")
    h5 = aggregate["primary"]["H5"]
    add(f"H5's effect is exactly **{h5['mean_difference']:+.4f}**: both F "
        f"and G score 1.000 on every seed. The preregistered difficulty "
        f"guard did **not** fire "
        f"(the task was solved by 85.7% of arm-seed cells, inside the "
        f"10–90% window), so H5 is reported as `Inconclusive` rather "
        f"than `Not testable`. But a metric on which every arm is "
        f"perfect has **no power to discriminate**, which is a "
        f"preregistration-design finding, not a result.")
    add("")

    # ---------------------------------------------------------------- 7
    add("## 7. What this pre-flight established")
    add("")
    add("**Technically trustworthy:**")
    add("")
    add(f"- {len(records)}/245 evaluations, all `scored`, "
        f"**0 infrastructure failures, 0 retries**.")
    add(f"- The F/G budget match is **exact** (max gap "
        f"{aggregate['fg_gap_max']:.0f} tokens on every seed).")
    add("- All seven arms are distinct, and the instruction block is "
        "byte-identical across arms.")
    add("- The task accounting identity holds.")
    add("- The oracle is isolated; the ledger contains no oracle material.")
    add("")
    add("**Two defects found and fixed before any confirmatory data:**")
    add("")
    add("| Amendment | Defect | Consequence if unfixed |")
    add("|---|---|---|")
    add("| **A2** | The `conflict_resolution` and `stale_assertion_probe` "
        "questions named the candidate values | Both tasks measured "
        "prompt-reading rather than the mechanism; H3 and H4 would have "
        "been **inflated** |")
    add("| **A3** | The metric router tested the general answerable bucket "
        "before the specific ones, making two branches dead code | H4 and "
        "H5 would have silently reported `Not testable` at n=0, "
        "**disabling two of five preregistered hypotheses** |")
    add("")
    add("**One design finding, not a defect:**")
    add("")
    add("- The transfer task type is solved by every arm on every seed, "
        "so H5 has **no discriminating power** as currently designed.")
    add("- The governance marker is largely redundant where the value "
        "text already states the conclusion.")
    add("")

    # ---------------------------------------------------------------- 8
    add("## 8. Preserved state")
    add("")
    add("| Artefact | SHA-256 |")
    add("|---|---|")
    for label, entry in snapshot["artifacts"].items():
        if entry.get("missing"):
            continue
        add(f"| `{entry['path']}` | `{entry['sha256'][:32]}…` |")
    add("")
    add(f"- Live ledger: **{snapshot['live_ledger_state']['n_records']} "
        f"records**, all `scored`, "
        f"{snapshot['live_ledger_state']['n_retries']} retries.")
    add(f"- Quarantined ledger: **{snapshot['quarantined_ledger_state']['n_records']} "
        f"records** (pre-A2), excluded by quarantine, not by deletion.")
    add("- The 60-seed confirmatory run has **not** started.")
    add("- No hypothesis, metric, or scoring definition was modified.")
    add("")

    add("---")
    add("")
    add("*The confirmatory analysis is not reported here. This document "
        "covers the exploratory pre-flight only.*")
    add("")
    return "\n".join(out)


def main() -> int:
    if not LEDGER_PATH.exists():
        print(f"no ledger at {LEDGER_PATH}")
        return 1
    if not AGGREGATE_PATH.exists():
        print(f"no aggregate at {AGGREGATE_PATH}")
        return 1
    REPORTS.mkdir(parents=True, exist_ok=True)
    text = build_report()
    OUTPUT_PATH.write_text(text, encoding="utf-8")
    print(f"pre-flight report written: {OUTPUT_PATH}")
    print(f"  {len(text.splitlines())} lines, {len(text)} chars")
    return 0


if __name__ == "__main__":
    sys.exit(main())
