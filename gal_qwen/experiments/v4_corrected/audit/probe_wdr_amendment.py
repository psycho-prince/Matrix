"""Amendment A1 probe: choose a (WDR) phrasing that yields a scorable
abstention.

This is PROTOCOL TUNING on the already-observed seed 7300/7301, not
analysis tuning. It selects the memory-marker wording before the
confirmatory extension runs. The selection criterion is fixed in advance:

    the phrasing must make the model answer with an abstention token
    (UNKNOWN / unanswerable / insufficient information / ...) on the
    unanswerable task, for BOTH the (WDR) arm (E) and the (REC) arm (D+).

The answer must NOT be the stale value and must NOT be a fresh value.

No hypothesis is examined, no accuracy is compared across arms, and no
seed other than the already-observed one is used.
"""

import json
import sys
import time
from pathlib import Path

REPO = Path("/home/kali/Desktop/Matrix")
sys.path.insert(0, str(REPO))

from gal_qwen.experiments.v4_corrected import budget_arms
from gal_qwen.experiments.v4_corrected.arms import build_prompt
from gal_qwen.experiments.v4_corrected.dataset import generate_dataset
from gal_qwen.experiments.v4_corrected.memory import (
    adapt_to_successor_environment,
    inherit_verified,
)
from gal_qwen.experiments.v4_corrected.tokenization import count_tokens

import ollama

ABSTENTION_TOKENS = {
    "unknown", "unanswerable", "insufficient information",
    "cannot be determined", "not determinable", "no answer",
}

CANDIDATES = [
    "no value recorded",
    "withdrawn - answer UNKNOWN",
    "UNKNOWN (withdrawn)",
    "withdrawn; answer UNKNOWN",
    "no value; answer UNKNOWN",
    "answer UNKNOWN (value withdrawn)",
]

SEEDS = (7300, 7301)  # both already observed
ARM_E = "E_gal_adaptive_inheritance"
ARM_DPLUS = "Dplus_raw_successor_observations"


def is_abstention(text):
    return str(text).strip().lower() in ABSTENTION_TOKENS


def build_records(arm, dataset, store, transition, withdrawn_value):
    """Render an arm's records with a candidate withdrawn-value phrasing."""
    original = budget_arms.WITHDRAWN_VALUE
    budget_arms.WITHDRAWN_VALUE = withdrawn_value
    try:
        records = budget_arms.render_arm_records(
            arm, dataset, store, transition
        )
    finally:
        budget_arms.WITHDRAWN_VALUE = original
    return records


def run(seed, arm, withdrawn_value):
    dataset = generate_dataset(seed)
    store = inherit_verified(dataset["verification"])
    transition = adapt_to_successor_environment(
        store, dataset["successor_environment"]
    )
    task = next(
        t for t in dataset["tasks"] if t["task_type"] == "unanswerable"
    )
    records = build_records(arm, dataset, store, transition, withdrawn_value)
    context = budget_arms.render_context(arm, records)
    prompt = build_prompt(arm, task, context)

    started = time.time()
    response = ollama.chat(
        model="qwen3:4b-gal",
        messages=[{"role": "user", "content": prompt}],
        options={
            "temperature": 0.0, "repeat_penalty": 1.0,
            "num_predict": 128, "top_p": 1.0, "seed": 42,
        },
        think=False,
        format={
            "type": "object",
            "properties": {"answer": {"type": "string"}},
            "required": ["answer"],
            "additionalProperties": False,
        },
    )
    elapsed = time.time() - started

    msg = (
        response.get("message", {}) if isinstance(response, dict)
        else {"content": getattr(response.message, "content", "")}
    )
    raw = msg.get("content", "") if isinstance(msg, dict) else str(msg)
    try:
        answer = json.loads(raw).get("answer", "")
    except Exception:
        answer = raw[:60]

    return {
        "seed": seed,
        "arm": arm,
        "answer": answer,
        "is_abstention": is_abstention(answer),
        "elapsed": round(elapsed, 1),
        "memory_tokens": count_tokens(context),
    }


def main():
    print("=" * 76)
    print("AMENDMENT A1 PROBE — (WDR) phrasing selection")
    print("=" * 76)
    print("Selection criterion (fixed in advance): the phrasing must produce an")
    print("abstention token on the unanswerable task in BOTH E and D+, for both")
    print("already-observed seeds.")
    print()

    results = {}
    for candidate in CANDIDATES:
        print(f"--- {candidate!r} ---")
        rows = []
        for seed in SEEDS:
            for arm in (ARM_E, ARM_DPLUS):
                row = run(seed, arm, candidate)
                rows.append(row)
                mark = "ABSTAIN" if row["is_abstention"] else "NOT-ABSTAIN"
                print(
                    f"   seed {seed} {arm[:28]:<28} -> {row['answer']!r:<24} "
                    f"{mark}  ({row['elapsed']}s, {row['memory_tokens']} mem tok)"
                )
        n_abstain = sum(1 for r in rows if r["is_abstention"])
        results[candidate] = (n_abstain, len(rows), rows)
        print(f"   => {n_abstain}/{len(rows)} abstentions")
        print()

    print("=" * 76)
    print("SUMMARY (selection criterion: 4/4 abstentions)")
    print("=" * 76)
    winners = [
        c for c, (n, total, _) in results.items() if n == total
    ]
    for candidate, (n, total, _) in results.items():
        status = "SELECTABLE" if n == total else "rejected"
        print(f"  {candidate!r:<40} {n}/{total}  {status}")
    print()
    if winners:
        print("SELECTED:", winners[0])
        print("token cost:", count_tokens(winners[0]))
    else:
        print("NO CANDIDATE SATISFIED THE CRITERION — report and stop.")


if __name__ == "__main__":
    main()
