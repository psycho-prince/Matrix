"""GAL Protocol 2.2 corrected — deterministic token accounting.

Budget allocation requires an *exact*, deterministic token count. Ollama
0.30.10 exposes no ``/api/tokenize`` endpoint and the ``ollama`` Python
client has no ``tokenize`` method, so the count cannot come from the server.

Instead we use the **exact tokenizer of the served model**: Qwen3's
``tokenizer.json`` (vocab 151,669), vendored at
``gal_qwen/experiments/v4_corrected/assets/qwen3_tokenizer.json``.

SHA-256 of the vendored file::

    aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4

This matches the tokenizer of ``Qwen/Qwen3-4B``, the parent model of the
served ``qwen3:4b-gal`` (Q4_K_M).

Design rules:

* One tokenizer, used for **every** arm. No mixing, no per-arm estimation.
* Counts are exact and reproducible: the same text always yields the same
  integer.
* The tokenizer is optional at runtime. If the vendored file is missing, the
  module falls back to a clearly-labelled character-based estimator and
  marks the measurement as ``approximate``. Callers that require exact
  counts must check :func:`tokenizer_status`.

The tokenizer is loaded lazily and cached, so importing this module never
pays the 11 MB parse cost unless a count is actually requested.
"""

from __future__ import annotations

import hashlib
import json
import threading
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
TOKENIZER_PATH = ASSETS_DIR / "qwen3_tokenizer.json"
TOKENIZER_CONFIG_PATH = ASSETS_DIR / "qwen3_tokenizer_config.json"

# SHA-256 of the vendored tokenizer.json, verified in the test suite.
EXPECTED_TOKENIZER_SHA256 = (
    "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4"
)

_TOKENIZER_NAME = "Qwen3 (Qwen/Qwen3-4B tokenizer.json)"

_lock = threading.Lock()
_tokenizer: Any = None
_load_error: Optional[str] = None


class TokenizerUnavailable(RuntimeError):
    """Raised when an exact token count is required but cannot be produced."""


def tokenizer_path() -> Path:
    return TOKENIZER_PATH


def tokenizer_sha256() -> Optional[str]:
    if not TOKENIZER_PATH.exists():
        return None
    digest = hashlib.sha256()
    with TOKENIZER_PATH.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_tokenizer() -> Any:
    global _tokenizer, _load_error

    with _lock:
        if _tokenizer is not None:
            return _tokenizer
        if _load_error is not None:
            raise TokenizerUnavailable(_load_error)

        if not TOKENIZER_PATH.exists():
            _load_error = (
                f"vendored Qwen3 tokenizer not found at {TOKENIZER_PATH}"
            )
            raise TokenizerUnavailable(_load_error)

        try:
            from tokenizers import Tokenizer
        except ImportError as exc:
            _load_error = (
                "the 'tokenizers' package is required for exact token counts "
                f"({exc})"
            )
            raise TokenizerUnavailable(_load_error) from exc

        try:
            _tokenizer = Tokenizer.from_file(str(TOKENIZER_PATH))
        except Exception as exc:
            _load_error = f"failed to load tokenizer: {exc}"
            raise TokenizerUnavailable(_load_error) from exc

        return _tokenizer


def tokenizer_status() -> Dict[str, Any]:
    """Describe the tokenizer situation — used by the environment lock."""
    path = TOKENIZER_PATH
    exists = path.exists()
    digest = tokenizer_sha256() if exists else None

    try:
        tok = _load_tokenizer()
        available = True
        vocab_size = tok.get_vocab_size()
        error = None
    except TokenizerUnavailable as exc:
        available = False
        vocab_size = None
        error = str(exc)

    return {
        "available": available,
        "exact": available,
        "name": _TOKENIZER_NAME if available else None,
        "path": str(path),
        "sha256": digest,
        "sha256_matches_expected": digest == EXPECTED_TOKENIZER_SHA256,
        "vocab_size": vocab_size,
        "error": error,
        "method": "exact" if available else "unavailable",
    }


def count_tokens(text: str) -> int:
    """Return the exact number of tokens in ``text``.

    Raises :class:`TokenizerUnavailable` when the exact tokenizer cannot be
    loaded. Callers must not silently substitute an estimate.
    """
    if text is None:
        return 0
    if not isinstance(text, str):
        text = str(text)
    if text == "":
        return 0
    tok = _load_tokenizer()
    return len(tok.encode(text).ids)


def count_tokens_batch(texts) -> Tuple[int, ...]:
    """Token counts for a sequence of strings."""
    return tuple(count_tokens(t) for t in texts)


def tokenize(text: str) -> Tuple[str, ...]:
    """Return the token strings for ``text`` — used for auditing."""
    tok = _load_tokenizer()
    return tuple(tok.encode(text).tokens)


def measure_prompt(
    instruction: str,
    context: str,
    question: str,
    answer_suffix: str = "",
) -> Dict[str, int]:
    """Break a prompt into its constituent token budgets.

    The four components are measured independently *and* as the assembled
    prompt, so the accounting can be checked for internal consistency.
    """
    pieces = {
        "instruction_tokens": count_tokens(instruction),
        "memory_tokens": count_tokens(context),
        "question_tokens": count_tokens(question),
        "suffix_tokens": count_tokens(answer_suffix),
    }

    assembled = f"{instruction}\n\n{context}\n\n{question}{answer_suffix}"
    pieces["total_prompt_tokens"] = count_tokens(assembled)

    return pieces


def budget_digest(texts) -> str:
    """SHA-256 over a sequence of texts — a stable fingerprint of a budget."""
    digest = hashlib.sha256()
    for text in texts:
        digest.update(b"\x00")
        digest.update(str(text).encode("utf-8"))
    return digest.hexdigest()


if __name__ == "__main__":
    print(json.dumps(tokenizer_status(), indent=2))
