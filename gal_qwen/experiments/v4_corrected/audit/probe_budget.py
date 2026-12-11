"""Diagnostic probe: token costs of each memory representation.

Informs the equal-budget allocation policy. No model calls.
"""

from gal_qwen.experiments.v4_corrected import arms as arms_mod
from gal_qwen.experiments.v4_corrected import dataset as dataset_mod
from gal_qwen.experiments.v4_corrected import memory as memory_mod
from gal_qwen.experiments.v4_corrected import tokenization as tok_mod


def main():
    data = dataset_mod.generate_dataset(7300)
    store = memory_mod.inherit_verified(data["verification"])
    transition = memory_mod.adapt_to_successor_environment(
        store, data["successor_environment"]
    )

    print("=" * 74)
    print("TOKEN COST PER MEMORY LINE — by arm representation")
    print("=" * 74)

    # B: raw acquisition
    b_lines = arms_mod._render_acquisition(data["acquisition"])
    # C: candidate claims
    c_lines = arms_mod._render_candidate_claims(data["verification"])
    # D: verified claims
    d_lines = arms_mod._render_store(store)
    # E: reconciled claims
    e_lines = arms_mod._render_transition(transition)

    for name, lines in (("B raw", b_lines), ("C claim", c_lines),
                        ("D verified", d_lines), ("E reconciled", e_lines)):
        costs = [tok_mod.count_tokens(line) for line in lines]
        print(f"\n{name}: {len(lines)} lines, "
              f"total={sum(costs)} tokens, "
              f"min={min(costs) if costs else 0}, "
              f"max={max(costs) if costs else 0}, "
              f"mean={sum(costs)/len(costs) if costs else 0:.1f}")
        print(f"   sample: {lines[0]!r}")
        print(f"   cost of that line: {costs[0]} tokens")

    print()
    print("=" * 74)
    print("EFFECT OF THE STATUS PREFIX on token cost")
    print("=" * 74)
    claim = next(c for c in store.claims if c.status == "retained")
    base = f"{claim.subject} {claim.attribute}: {claim.value}"
    labelled = claim.as_context_line()
    print(f"  bare:        {base!r} -> {tok_mod.count_tokens(base)} tokens")
    print(f"  labelled:    {labelled!r} -> {tok_mod.count_tokens(labelled)} tokens")
    print(f"  overhead:    {tok_mod.count_tokens(labelled) - tok_mod.count_tokens(base)} tokens/line")

    print()
    print("=" * 74)
    print("HEADER COST")
    print("=" * 74)
    for header in ("Inherited memory:", "No inherited memory is available for this task."):
        print(f"  {header!r} -> {tok_mod.count_tokens(header)} tokens")

    print()
    print("=" * 74)
    print("INSTRUCTION + FRAME COST (constant across arms)")
    print("=" * 74)
    print(f"  instruction:        {tok_mod.count_tokens(arms_mod.INSTRUCTION)} tokens")
    print(f"  'INHERITED MEMORY:' {tok_mod.count_tokens('INHERITED MEMORY:')} tokens")
    print(f"  'QUESTION: '        {tok_mod.count_tokens('QUESTION: ')} tokens")
    print(f"  '\\n\\nANSWER:'        {tok_mod.count_tokens(chr(10)+chr(10)+'ANSWER:')} tokens")

    print()
    print("=" * 74)
    print("FEASIBLE EQUAL BUDGETS")
    print("=" * 74)
    max_b = sum(tok_mod.count_tokens(line) for line in b_lines)
    max_c = sum(tok_mod.count_tokens(line) for line in c_lines)
    max_d = sum(tok_mod.count_tokens(line) for line in d_lines)
    max_e = sum(tok_mod.count_tokens(line) for line in e_lines)
    print(f"  Full-set costs: B={max_b} C={max_c} D={max_d} E={max_e}")
    print(f"  Common equal budget must be <= {min(max_b, max_c, max_d, max_e)}")
    print(f"  (min is the binding constraint: "
          f"{'B' if max_b==min(max_b,max_c,max_d,max_e) else 'C' if max_c==min(max_b,max_c,max_d,max_e) else 'D' if max_d==min(max_b,max_c,max_d,max_e) else 'E'})")


if __name__ == "__main__":
    main()
