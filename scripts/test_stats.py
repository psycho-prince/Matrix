"""Command-line analysis of paired legacy GAL result files.

This is a script, not a pytest test module.  Keep I/O and argument handling
inside ``main`` so importing it during test discovery has no side effects.
"""

import glob
import json
import os
import sys

import numpy as np
from scipy import stats


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    data_dir = argv[0] if argv else os.path.join(os.path.dirname(__file__), "../data/results")
    raw_dir = os.path.join(data_dir, "raw") if not data_dir.endswith("raw") else data_dir

    b_files = sorted(glob.glob(os.path.join(raw_dir, "mode_B-copy_seed_*.json")))
    c_files = sorted(glob.glob(os.path.join(raw_dir, "mode_C-full_seed_*.json")))

    if not b_files or not c_files:
        b_files = sorted(glob.glob("results/raw/mode_B-copy_seed_*.json"))
        c_files = sorted(glob.glob("results/raw/mode_C-full_seed_*.json"))

    if not b_files or not c_files:
        print(f"Error: No data files found in {raw_dir} or results/raw/", file=sys.stderr)
        return 1
    if len(b_files) != len(c_files):
        print(
            f"Error: paired result counts differ (B={len(b_files)}, C={len(c_files)})",
            file=sys.stderr,
        )
        return 1

    try:
        b_values = np.asarray([
            json.load(open(path, encoding="utf-8"))["task_success_rates"][-1]
            for path in b_files
        ], dtype=float)
        c_values = np.asarray([
            json.load(open(path, encoding="utf-8"))["task_success_rates"][-1]
            for path in c_files
        ], dtype=float)
    except (OSError, KeyError, IndexError, TypeError, ValueError) as exc:
        print(f"Error: invalid result data: {exc}", file=sys.stderr)
        return 1

    if not len(b_values) or not np.all(np.isfinite(b_values)) or not np.all(np.isfinite(c_values)):
        print("Error: result data must contain finite paired scores", file=sys.stderr)
        return 1

    differences = b_values - c_values
    t_stat, p_val = stats.ttest_rel(b_values, c_values)
    mean_diff = float(np.mean(differences))
    std_diff = float(np.std(differences, ddof=1)) if len(differences) > 1 else 0.0
    if len(differences) > 1 and std_diff > 0:
        se = std_diff / np.sqrt(len(differences))
        margin = stats.t.ppf(0.975, len(differences) - 1) * se
        ci_lower, ci_upper = mean_diff - margin, mean_diff + margin
        d_z = mean_diff / std_diff
    else:
        ci_lower = ci_upper = mean_diff
        d_z = float("nan") if std_diff == 0 else mean_diff / std_diff

    print(f"N: {len(differences)}")
    print(f"B mean: {np.mean(b_values):.4f}")
    print(f"C mean: {np.mean(c_values):.4f}")
    print(f"t-stat: {t_stat:.4f}")
    print(f"p-value: {p_val:.4e}")
    print(f"Mean diff: {mean_diff:.4f}")
    print(f"95% CI: [{ci_lower:.4f}, {ci_upper:.4f}]")
    print(f"Cohen's dz: {d_z:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
