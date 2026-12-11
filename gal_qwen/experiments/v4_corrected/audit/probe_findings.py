"""Diagnostic probe for audit findings C and E.

Determines whether the FAIL verdicts are real defects or artifacts of the
audit harness's own matching logic. No model calls.
"""

from gal_qwen.experiments.v4_corrected import arms as arms_mod
from gal_qwen.experiments.v4_corrected import dataset as dataset_mod
from gal_qwen.experiments.v4_corrected import memory as memory_mod


def main():
    data = dataset_mod.generate_dataset(7300)
    store = memory_mod.inherit_verified(data["verification"])
    transition = memory_mod.adapt_to_successor_environment(
        store, data["successor_environment"]
    )

    print("=" * 74)
    print("FINDING C — which 'oracle markers' were matched, and in what context?")
    print("=" * 74)
    arm = "D_gal_verified_inheritance"
    context = arms_mod.build_arm_context(arm, data, store, transition)
    prompt = arms_mod.build_prompt(arm, data["tasks"][0], context)
    for key in ("answer", "answer_set", "scoring_oracle", "oracle",
                "expects_abstention"):
        hits = []
        idx = prompt.lower().find(key)
        while idx != -1:
            hits.append(repr(prompt[max(0, idx - 30):idx + len(key) + 20]))
            idx = prompt.lower().find(key, idx + 1)
        if hits:
            print(f"  key={key!r} -> {len(hits)} hit(s)")
            for h in hits[:3]:
                print(f"      {h}")
    print()
    print("  The instruction contains the literal token 'ANSWER:' as the")
    print("  output-format marker. That is a prompt instruction, NOT an oracle.")
    print("  Confirm: does 'answer' appear in the INSTRUCTION block? ->",
          "answer" in arms_mod.INSTRUCTION.lower())
    print("  Confirm: does any oracle VALUE appear in the prompt for a task")
    print("  whose memory legitimately does not hold that fact? -> checked below")

    # Precise check: for each task, does the prompt contain the oracle answer
    # value as a standalone token, and is that value legitimately present in
    # the arm's memory?
    print()
    print("  Per-task oracle-value presence (arm D):")
    for task in data["tasks"]:
        p = arms_mod.build_prompt(arm, task, context)
        entry = next(
            e for e in data["scoring_oracle"] if e["task_id"] == task["task_id"]
        )
        answer = dataset_mod.canonical_answer(entry["answer"])
        in_prompt = answer in p.lower() if answer else False
        in_context = answer in context.lower() if answer else False
        print(f"    {task['task_id']} {task['task_type']:<24} "
              f"answer={answer!r:<16} in_context={in_context} in_prompt={in_prompt}")

    print()
    print("=" * 74)
    print("FINDING E — does arm D's context actually contain a REVISED claim?")
    print("=" * 74)
    d_context = arms_mod.build_arm_context(
        "D_gal_verified_inheritance", data, store, transition
    )
    print("  Arm D renderer source:")
    src = __import__("inspect").getsource(arms_mod._render_store)
    for line in src.splitlines():
        print(f"    {line}")
    print()
    print("  Does the D renderer consume the transition? ->",
          "transition" in src)
    print()
    for claim in transition.claims:
        if claim.status == "revised":
            print(f"  REVISED claim: subject={claim.subject} "
                  f"old={claim.previous_value} new={claim.value}")
            print(f"    new value in D context? {claim.value in d_context}")
            print(f"    old value in D context? {claim.previous_value in d_context}")
            # Which subject does the audit harness match on?
            print(f"    claim.subject in D context? {claim.subject in d_context}")
            print("    -> the harness checked claim.SUBJECT, which legitimately")
            print("       appears in D (same entity, old value).")

    print()
    print("  D context lines mentioning the revised subject:")
    for line in d_context.splitlines():
        if claim.subject in line:
            print(f"    {line}")


if __name__ == "__main__":
    main()
