"""Diagnostic probe: does Amendment A1 preserve the D/E budget match?

The amended (WDR) value is 5 tokens where the legacy one was 3. Arm E
holds one withdrawn record and Arm D holds none, so the amendment could
widen the D/E budget gap by 2 tokens. This probe measures the realised
gap across all pilot and confirmatory seeds.
"""

import sys

REPO = "/home/kali/Desktop/Matrix"
sys.path.insert(0, str(REPO))

from gal_qwen.experiments.v4_corrected import budget_arms
from gal_qwen.experiments.v4_corrected.budget import (
    BUDGET_POLICY_AMENDMENT,
    WITHDRAWN_VALUE,
    WITHDRAWN_VALUE_LEGACY,
)
from gal_qwen.experiments.v4_corrected.dataset import generate_dataset
from gal_qwen.experiments.v4_corrected.memory import (
    adapt_to_successor_environment,
    inherit_verified,
)
from gal_qwen.experiments.v4_corrected.tokenization import count_tokens

D = "D_gal_verified_inheritance"
E = "E_gal_adaptive_inheritance"
DPLUS = "Dplus_raw_successor_observations"

ALL_SEEDS = list(range(7300, 7331))


def measure(seed, value):
    budget_arms.WITHDRAWN_VALUE = value
    data = generate_dataset(seed)
    store = inherit_verified(data["verification"])
    tr = adapt_to_successor_environment(store, data["successor_environment"])
    out = {}
    for arm in (D, E, DPLUS):
        recs = budget_arms.render_arm_records(arm, data, store, tr)
        out[arm] = budget_arms.measure_records(recs)["memory_tokens"]
    return out


def main():
    print("=" * 76)
    print("AMENDMENT A1 — BUDGET IMPACT")
    print("=" * 76)
    print(f"amendment: {BUDGET_POLICY_AMENDMENT}")
    print(f"legacy value:   {WITHDRAWN_VALUE_LEGACY!r} "
          f"({count_tokens(WITHDRAWN_VALUE_LEGACY)} tokens)")
    print(f"amended value:  {WITHDRAWN_VALUE!r} "
          f"({count_tokens(WITHDRAWN_VALUE)} tokens)")
    print()

    for label, value in (("LEGACY", WITHDRAWN_VALUE_LEGACY),
                         ("AMENDED", WITHDRAWN_VALUE)):
        gaps = []
        dplus_minus_e = []
        for seed in ALL_SEEDS:
            m = measure(seed, value)
            gaps.append(m[E] - m[D])
            dplus_minus_e.append(m[DPLUS] - m[E])
        print(f"--- {label} ---")
        print(f"  E - D gap:      min={min(gaps):+d} max={max(gaps):+d} "
              f"mean={sum(gaps)/len(gaps):+.2f}")
        print(f"  max |E - D| =   {max(abs(g) for g in gaps)} tokens")
        print(f"  D+ - E margin:  min={min(dplus_minus_e):+d} "
              f"max={max(dplus_minus_e):+d}")
        print()

    # Restore the amended value for normal operation.
    budget_arms.WITHDRAWN_VALUE = WITHDRAWN_VALUE

    print("=" * 76)
    print("BUDGET-MATCH REQUIREMENT")
    print("=" * 76)
    gaps = []
    for seed in ALL_SEEDS:
        m = measure(seed, WITHDRAWN_VALUE)
        gaps.append(m[E] - m[D])
    max_gap = max(abs(g) for g in gaps)
    if max_gap <= 5:
        print(f"PASS — max |E - D| = {max_gap} tokens (budget policy allows <= 5)")
    else:
        print(f"FAIL — max |E - D| = {max_gap} tokens exceeds the 5-token limit")
        print("The amendment widened the D/E budget gap beyond the preregistered")
        print("tolerance. A compensating neutral-pad record would be required,")
        print("but padding is forbidden by policy P6. Report and stop.")


if __name__ == "__main__":
    main()
