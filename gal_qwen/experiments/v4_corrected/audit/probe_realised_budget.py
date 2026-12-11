"""Diagnostic probe: realised information budget under policy 2.2-equal-ceiling-v1.

Shows the actual per-arm memory composition for the preregistered pilot
seeds, so the budget design document can quote real numbers.
"""

from gal_qwen.experiments.v4_corrected import budget_arms
from gal_qwen.experiments.v4_corrected.arms import ARM_NAMES
from gal_qwen.experiments.v4_corrected.dataset import generate_dataset
from gal_qwen.experiments.v4_corrected.memory import (
    adapt_to_successor_environment,
    inherit_verified,
)
from gal_qwen.experiments.v4_corrected.tokenization import measure_prompt
from gal_qwen.experiments.v4_corrected import arms as arms_mod

PILOT_SEEDS = (7301, 7302, 7303, 7304, 7305, 7306, 7307, 7308, 7309, 7310)
DPLUS = "Dplus_raw_successor_observations"
ALL_ARMS = ARM_NAMES + (DPLUS,)


def main():
    print("=" * 84)
    print("REALISED MEMORY BUDGET — policy 2.2-equal-ceiling-v1")
    print("=" * 84)

    totals = {arm: {"records": 0, "tokens": 0, "prompts": 0} for arm in ALL_ARMS}

    for seed in PILOT_SEEDS:
        data = generate_dataset(seed)
        store = inherit_verified(data["verification"])
        transition = adapt_to_successor_environment(
            store, data["successor_environment"]
        )
        for arm in ALL_ARMS:
            records = budget_arms.render_arm_records(arm, data, store, transition)
            context = budget_arms.render_context(arm, records)
            measurement = budget_arms.measure_records(records)
            totals[arm]["records"] += measurement["n_records"]
            totals[arm]["tokens"] += measurement["memory_tokens"]
            for task in data["tasks"]:
                m = measure_prompt(
                    arms_mod.INSTRUCTION, context, task["question"], "\n\nANSWER:"
                )
                totals[arm]["prompts"] += m["total_prompt_tokens"]

    print(f"\n{'arm':<36} {'records/seed':>13} {'mem tok/seed':>14} "
          f"{'prompt tok/seed':>16}")
    print("-" * 84)
    for arm in ALL_ARMS:
        t = totals[arm]
        print(f"{arm:<36} {t['records']/len(PILOT_SEEDS):>13.1f} "
              f"{t['tokens']/len(PILOT_SEEDS):>14.1f} "
              f"{t['prompts']/len(PILOT_SEEDS):>16.1f}")

    print()
    print("=" * 84)
    print("SAMPLE RENDERED MEMORY BLOCKS (seed 7301)")
    print("=" * 84)
    data = generate_dataset(7301)
    store = inherit_verified(data["verification"])
    transition = adapt_to_successor_environment(
        store, data["successor_environment"]
    )
    for arm in ALL_ARMS:
        records = budget_arms.render_arm_records(arm, data, store, transition)
        context = budget_arms.render_context(arm, records)
        m = budget_arms.measure_records(records)
        print(f"\n--- {arm}  ({m['n_records']} records, {m['memory_tokens']} mem tokens) ---")
        print(context)

    print()
    print("=" * 84)
    print("SEED 7300 COMPARISON — old policy vs new policy")
    print("=" * 84)
    data = generate_dataset(7300)
    store = inherit_verified(data["verification"])
    transition = adapt_to_successor_environment(
        store, data["successor_environment"]
    )
    for arm in ALL_ARMS:
        records = budget_arms.render_arm_records(arm, data, store, transition)
        m = budget_arms.measure_records(records)
        print(f"  {arm:<36} {m['n_records']:>3} records  {m['memory_tokens']:>4} tokens")


if __name__ == "__main__":
    main()
