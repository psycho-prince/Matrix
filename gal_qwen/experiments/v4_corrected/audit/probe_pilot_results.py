"""Diagnostic probe: verify the pilot accuracy pattern is genuine.

Checks whether the perfect SD=0.000 for arm E is an artifact of the
analysis code or a real property of the model responses.
"""

import collections
import json

LEDGER = "/home/kali/Desktop/Matrix/gal_qwen/experiments/results/pilot_evaluations.jsonl"

rows = []
with open(LEDGER) as handle:
    for line in handle:
        if line.strip():
            rows.append(json.loads(line))

by = collections.defaultdict(lambda: collections.defaultdict(list))
for d in rows:
    by[d["arm"]][d["seed"]].append(d)

print("=" * 76)
print("RAW PER-SEED CORRECTNESS")
print("=" * 76)
print("(answerable = the 4 tasks that have an oracle answer; the 5th is the")
print(" abstention task and is excluded from the primary outcome)")
print()

for arm in sorted(by):
    print(f"{arm}")
    for seed in sorted(by[arm]):
        recs = sorted(by[arm][seed], key=lambda x: x["task_id"])
        answ = [x for x in recs if x["task_type"] != "unanswerable"]
        ca = sum(x["correct"] for x in answ)
        cc = sum(x["correct"] for x in recs)
        flags = "".join("T" if x["correct"] else "." for x in recs)
        print(
            f"  seed {seed}: answerable {ca}/4  all5 {cc}/5   {flags}"
        )
    print()

print("=" * 76)
print("RESPONSE DIVERGENCE CHECK — are the arms actually different?")
print("=" * 76)
for seed in sorted(by["A_no_persistence"]):
    print(f"\nseed {seed}")
    for arm in sorted(by):
        recs = sorted(by[arm][seed], key=lambda x: x["task_id"])
        parts = [
            f"{x['task_id']}={x['parsed_response'][:12]!r}"
            f"{'*' if x['correct'] else ''}"
            for x in recs
        ]
        print(f"  {arm:<34} {'  '.join(parts)}")
    break  # one seed is enough to show divergence

print()
print("=" * 76)
print("DISTINCT RESPONSE SETS PER ARM (proves arms are not identical)")
print("=" * 76)
for arm in sorted(by):
    responses = {
        (d["seed"], d["task_id"]): d["parsed_response"]
        for d in rows if d["arm"] == arm
    }
    distinct = len(set(responses.values()))
    print(f"  {arm:<34} {distinct} distinct response strings / {len(responses)} evaluations")

print()
print("=" * 76)
print("MEMORY HASH DIVERGENCE (arms must hold different memory)")
print("=" * 76)
for arm in sorted(by):
    hashes = {d["memory_sha256"] for d in rows if d["arm"] == arm}
    print(f"  {arm:<34} {len(hashes)} distinct memory hashes across 10 seeds")

print()
print("=" * 76)
print("PROMPT HASH DIVERGENCE (per task, arms must differ)")
print("=" * 76)
per_task = collections.defaultdict(set)
for d in rows:
    per_task[d["task_id"]].add(d["prompt_sha256"])
for task_id in sorted(per_task):
    print(f"  {task_id}: {len(per_task[task_id])} distinct prompt hashes (expect 6 per seed x 10)")
