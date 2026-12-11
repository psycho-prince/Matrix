"""Diagnostic probe: find markers with identical Qwen3 token widths."""

from gal_qwen.experiments.v4_corrected.tokenization import count_tokens, tokenize

CANDIDATES = [
    "[REC]", "[CLM]", "[VER]", "[REV]", "[WDR]",
    "[RAW]", "[NEW]", "[OLD]", "[SET]", "[OBS]",
    "[R]", "[C]", "[V]", "[U]", "[N]",
    "{REC}", "{CLM}", "{VER}", "{REV}", "{WDR}",
    "<REC>", "<CLM>", "<VER>", "<REV>", "<WDR>",
    "(REC)", "(CLM)", "(VER)", "(REV)", "(WDR)",
    "REC:", "CLM:", "VER:", "REV:", "WDR:",
    "[rec]", "[clm]", "[ver]", "[rev]", "[wdr]",
    "[REC ]", "[CLM ]", "[VER ]", "[REV ]", "[WDR ]",
]


def main():
    print("Token width of each candidate marker:")
    print("-" * 62)
    widths = {}
    for marker in CANDIDATES:
        n = count_tokens(marker)
        widths[marker] = n
        print(f"  {marker:<10} {n} tokens   {tokenize(marker)}")

    print()
    print("Groups by width:")
    buckets = {}
    for marker, n in widths.items():
        buckets.setdefault(n, []).append(marker)
    for n in sorted(buckets):
        print(f"  {n} tokens: {buckets[n]}")

    print()
    print("Candidate uniform sets (>= 5 markers, all same width):")
    for n, group in sorted(buckets.items()):
        if len(group) >= 5:
            print(f"  width {n}: {group}")


if __name__ == "__main__":
    main()
