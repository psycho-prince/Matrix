"""Run a repository validation task through an installed Hermes skill.

Example::

    python scripts/run_agent_skill.py --skill gal-qwen-val
    python scripts/run_agent_skill.py --skill gal-qwen-val --dry-run

The model/provider come from Hermes configuration unless explicitly overridden.
This wrapper does not configure credentials or bypass Hermes approvals.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


DEFAULT_QUERY = (
    "Validate this GAL x Qwen repository using the loaded validation skill. "
    "Run the deterministic checks and leakage audit, report failures and "
    "whether live inference is feasible. Do not edit files or start a "
    "multi-seed experiment."
)


def build_command(args: argparse.Namespace, project_root: Path, hermes_bin: str) -> list[str]:
    command = [
        hermes_bin,
        "chat",
        "--query",
        args.query,
        "--skills",
        args.skill,
        "--in",
        str(project_root),
    ]
    if args.model:
        command.extend(("--model", args.model))
    if args.provider:
        command.extend(("--provider", args.provider))
    return command


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill", default="gal-qwen-val", help="installed Hermes skill to preload")
    parser.add_argument("--query", default=DEFAULT_QUERY, help="task to give the skill-enabled agent")
    parser.add_argument("--model", help="optional Hermes model override")
    parser.add_argument("--provider", help="optional Hermes provider override")
    parser.add_argument("--dry-run", action="store_true", help="print the command without calling the model")
    args = parser.parse_args(argv)

    hermes_bin = shutil.which("hermes")
    if hermes_bin is None:
        print("Hermes CLI is not installed or is missing from PATH.", file=sys.stderr)
        return 2

    project_root = Path(__file__).resolve().parents[1]
    command = build_command(args, project_root, hermes_bin)
    if args.dry_run:
        print("Hermes skill command:")
        print(" ".join(command))
        return 0

    return subprocess.run(command, cwd=project_root, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
