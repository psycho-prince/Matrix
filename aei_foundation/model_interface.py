"""Provider-independent runtime model interface.

The knowledge engine must be usable with any model provider, so the
research programme can compare models without rewriting the engine. This
module defines the seam.

**No provider is wired up in this foundation phase.** The interface
exists so that the boundary is explicit and testable, and so that a
future runtime stage has a stable contract.

Model separation for the research programme
-------------------------------------------

* **Qwen** is the development model. It may be used to write and test
  software.
* **MiniMax** is reserved for future runtime experiments.

Nothing in this module calls either. Adding a provider is a separate,
approved stage.

**No secrets.** There is no credential handling here at all: a provider
adapter is responsible for obtaining its own credentials from the
environment, and this module neither reads nor stores them.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional, Sequence

from aei_foundation.schemas import ValidationError


@dataclass(frozen=True)
class ModelRequest:
    """A provider-independent request to a language model."""

    prompt: str
    system_prompt: Optional[str] = None
    max_output_tokens: int = 128
    temperature: float = 0.0
    top_p: float = 1.0
    repeat_penalty: float = 1.0
    seed: Optional[int] = None
    stop: Sequence[str] = field(default_factory=tuple)
    response_schema: Optional[Mapping[str, Any]] = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.prompt or not str(self.prompt).strip():
            raise ValidationError("prompt must be non-empty")
        if self.max_output_tokens <= 0:
            raise ValidationError("max_output_tokens must be positive")
        if not (0.0 <= self.temperature <= 2.0):
            raise ValidationError("temperature must be within [0, 2]")
        if not (0.0 <= self.top_p <= 1.0):
            raise ValidationError("top_p must be within [0, 1]")
        if self.repeat_penalty <= 0:
            raise ValidationError("repeat_penalty must be positive")


@dataclass(frozen=True)
class ModelResponse:
    """A provider-independent response from a language model."""

    text: str
    model_id: str
    model_digest: Optional[str] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    latency_ms: Optional[int] = None
    finish_reason: Optional[str] = None
    provider: Optional[str] = None
    raw: Optional[Mapping[str, Any]] = None

    @property
    def is_empty(self) -> bool:
        return not self.text or not self.text.strip()


class ModelAdapter(abc.ABC):
    """The provider-independent model seam.

    Any provider adapter must:

    * report a stable ``model_id`` and, where available, a ``model_digest``
      that pins the exact weights;
    * never raise on an empty completion — return a response with empty
      text so the caller can classify it;
    * never swallow a genuine infrastructure failure silently; the
      distinction between "the model returned nothing" and "the call
      failed" is a core measurement requirement.
    """

    #: Human-readable provider name, e.g. "ollama" or "minimax".
    provider: str = "abstract"

    @property
    @abc.abstractmethod
    def model_id(self) -> str:
        """The model's identifier."""

    @property
    def model_digest(self) -> Optional[str]:
        """A digest pinning the exact weights, where the provider has one."""
        return None

    @abc.abstractmethod
    def complete(self, request: ModelRequest) -> ModelResponse:
        """Perform one completion."""

    def describe(self) -> Dict[str, Any]:
        return {
            "provider": self.provider,
            "model_id": self.model_id,
            "model_digest": self.model_digest,
        }


class ModelAdapterRegistry:
    """Registry of available adapters, keyed by provider name.

    Adapters are registered explicitly. There is no auto-discovery and no
    default adapter, so a provider can never be invoked accidentally.
    """

    def __init__(self) -> None:
        self._adapters: Dict[str, ModelAdapter] = {}

    def register(self, adapter: ModelAdapter) -> None:
        key = adapter.provider
        if key in self._adapters:
            raise ValidationError(
                f"an adapter for provider {key!r} is already registered"
            )
        self._adapters[key] = adapter

    def get(self, provider: str) -> ModelAdapter:
        if provider not in self._adapters:
            raise ValidationError(
                f"no adapter registered for provider {provider!r}; "
                f"registered: {sorted(self._adapters)}"
            )
        return self._adapters[provider]

    def providers(self) -> List[str]:
        return sorted(self._adapters)

    def __len__(self) -> int:
        return len(self._adapters)


__all__ = [
    "ModelRequest", "ModelResponse", "ModelAdapter",
    "ModelAdapterRegistry",
]
