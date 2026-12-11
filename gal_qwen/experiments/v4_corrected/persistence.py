"""GAL Protocol 2.2 corrected — immutable result persistence.

Result files are written with an exclusive create (``x`` mode) so a run can
never silently overwrite an earlier run's evidence. Each file carries the
seed and the run ID, and the run ID is a fresh UUID4 hex.
"""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any, Dict, Optional, Union


class ResultWriteError(RuntimeError):
    """Raised when a result file cannot be written without clobbering."""


def allocate_run_id() -> str:
    """Return a fresh, filesystem-safe run identifier."""
    return uuid.uuid4().hex


def _default_filename(prefix: str, payload: Dict[str, Any], run_id: str) -> str:
    seed = payload.get("seed", "noseed")
    return f"{prefix}_seed{seed}_{run_id}.json"


def write_result(
    output_dir: Union[str, Path],
    prefix: str,
    payload: Dict[str, Any],
    filename: Optional[str] = None,
) -> Path:
    """Write ``payload`` as JSON into ``output_dir``.

    The file is created exclusively: if the target already exists, a
    ``ResultWriteError`` is raised and the existing file is left untouched.
    """
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    run_id = str(payload.get("run_id") or allocate_run_id())
    payload = dict(payload)
    payload.setdefault("run_id", run_id)

    name = filename or _default_filename(prefix, payload, run_id)
    path = directory / name

    try:
        with path.open("x", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False, sort_keys=True)
            handle.write("\n")
    except FileExistsError as exc:
        raise ResultWriteError(
            f"refusing to overwrite existing result file: {path}"
        ) from exc

    return path
