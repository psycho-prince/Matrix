"""GAL Protocol 2.2 corrected — build the environment lock.

Records the exact model, generation configuration, runtime, package
versions and source hashes that the pilot will run under.

Run with::

    .venv/bin/python -m gal_qwen.experiments.v4_corrected.preregistration.build_environment_lock

This performs no model inference. It reads the *source* configuration and
queries the local Ollama server for the served model's digest.
"""

from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

PKG = Path(__file__).resolve().parents[1]
REPO_ROOT = PKG.parents[2]

SOURCE_FILES = [
    "gal_qwen/experiments/v4_corrected/__init__.py",
    "gal_qwen/experiments/v4_corrected/arms.py",
    "gal_qwen/experiments/v4_corrected/analysis.py",
    "gal_qwen/experiments/v4_corrected/budget.py",
    "gal_qwen/experiments/v4_corrected/budget_arms.py",
    "gal_qwen/experiments/v4_corrected/dataset.py",
    "gal_qwen/experiments/v4_corrected/leakage.py",
    "gal_qwen/experiments/v4_corrected/memory.py",
    "gal_qwen/experiments/v4_corrected/metrics.py",
    "gal_qwen/experiments/v4_corrected/persistence.py",
    "gal_qwen/experiments/v4_corrected/pilot.py",
    "gal_qwen/experiments/v4_corrected/runner.py",
    "gal_qwen/experiments/v4_corrected/tokenization.py",
    "gal_qwen/experiments/v4_corrected/assets/qwen3_tokenizer.json",
    "gal_qwen/experiments/v4_corrected/assets/qwen3_tokenizer_config.json",
    "run_experiment_v4_corrected.py",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git(*args: str) -> str:
    try:
        out = subprocess.run(
            ["git", *args],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        return out.stdout.strip()
    except Exception:
        return ""


def ollama_version() -> str:
    import urllib.request

    try:
        with urllib.request.urlopen(
            "http://127.0.0.1:11434/api/version", timeout=10
        ) as response:
            return json.loads(response.read().decode()).get("version", "unknown")
    except Exception as exc:
        return f"unavailable: {exc}"


def model_info(model_name: str) -> Dict[str, Any]:
    import urllib.request

    try:
        with urllib.request.urlopen(
            "http://127.0.0.1:11434/api/tags", timeout=15
        ) as response:
            payload = json.loads(response.read().decode())
    except Exception as exc:
        return {"error": str(exc)}

    for entry in payload.get("models", []):
        if entry.get("name") == model_name:
            return {
                "name": entry.get("name"),
                "digest": entry.get("digest"),
                "size_bytes": entry.get("size"),
                "modified_at": entry.get("modified_at"),
            }
    return {"error": f"model {model_name} not found"}


def model_parameters(model_name: str) -> Dict[str, Any]:
    """Read the Modelfile parameters actually baked into the served model."""
    import urllib.request

    try:
        request = urllib.request.Request(
            "http://127.0.0.1:11434/api/show",
            data=json.dumps({"model": model_name}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode())
    except Exception as exc:
        return {"error": str(exc)}

    details = payload.get("details", {}) or {}
    return {
        "family": details.get("family"),
        "parameter_size": details.get("parameter_size"),
        "quantization_level": details.get("quantization_level"),
        "parent_model": details.get("parent_model"),
        "capabilities": payload.get("capabilities"),
        "parameters_raw": payload.get("parameters"),
    }


def package_versions() -> Dict[str, Any]:
    import importlib.metadata as md

    versions = {}
    for name in ("ollama", "pytest", "scipy", "tokenizers", "numpy", "pandas"):
        try:
            versions[name] = md.version(name)
        except Exception:
            versions[name] = None
    return versions


def build_lock(model_name: str = "qwen3:4b-gal") -> Dict[str, Any]:
    from gal_qwen.experiments.v4_corrected.analysis import (
        ANALYSIS_VERSION,
        analysis_fingerprint,
    )
    from gal_qwen.experiments.v4_corrected.budget import BUDGET_POLICY_VERSION
    from gal_qwen.experiments.v4_corrected.dataset import PROTOCOL_VERSION
    from gal_qwen.experiments.v4_corrected.pilot import RetryPolicy
    from gal_qwen.experiments.v4_corrected.runner import (
        ANSWER_SCHEMA,
        InferenceConfig,
    )
    from gal_qwen.experiments.v4_corrected.tokenization import tokenizer_status

    config = InferenceConfig(model=model_name)
    retry = RetryPolicy()

    source_hashes = {}
    for relative in SOURCE_FILES:
        path = REPO_ROOT / relative
        if path.exists():
            source_hashes[relative] = sha256_file(path)
        else:
            source_hashes[relative] = "MISSING"

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "protocol_version": PROTOCOL_VERSION,
        "budget_policy_version": BUDGET_POLICY_VERSION,
        "analysis_version": ANALYSIS_VERSION,
        "analysis_source_sha256": analysis_fingerprint(),

        "model": {
            "requested_name": model_name,
            **model_info(model_name),
            **model_parameters(model_name),
        },

        "generation_settings": {
            **config.as_dict(),
            "answer_schema": ANSWER_SCHEMA,
            "options": config.ollama_options(),
        },

        "retry_policy": retry.as_dict(),

        "tokenizer": tokenizer_status(),

        "environment": {
            "python_version": sys.version,
            "python_version_info": list(sys.version_info[:3]),
            "python_executable": sys.executable,
            "platform": platform.platform(),
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "ollama_version": ollama_version(),
            "packages": package_versions(),
        },

        "git": {
            "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
            "head_commit": git("rev-parse", "HEAD"),
            "head_subject": git("log", "-1", "--pretty=%s"),
            "status_short": git("status", "--short").splitlines(),
            "working_tree_dirty": bool(git("status", "--short")),
        },

        "source_sha256": source_hashes,

        "notes": [
            "This lock records the configuration the pilot MUST run under.",
            "Any deviation during execution must be recorded as a deviation "
            "and reported; it invalidates the affected evaluations.",
            "The working tree is intentionally dirty: it contains the "
            "uncommitted corrected implementation and all pre-existing "
            "uncommitted work. No commit was made and no history was "
            "rewritten.",
        ],
    }


def main() -> int:
    lock = build_lock()
    out_dir = Path(__file__).resolve().parent
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "ENVIRONMENT_LOCK.json"
    with path.open("w", encoding="utf-8") as handle:
        json.dump(lock, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps({
        "model": lock["model"].get("name"),
        "digest": lock["model"].get("digest"),
        "ollama": lock["environment"]["ollama_version"],
        "tokenizer_sha256": lock["tokenizer"].get("sha256"),
        "source_files_hashed": len(lock["source_sha256"]),
        "written": str(path),
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
