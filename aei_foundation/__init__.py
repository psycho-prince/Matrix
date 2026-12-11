"""AEI foundation — knowledge and capability lifecycle engine.

A minimal, provider-independent foundation for the AEI research
programme. This package implements the specifications in:

* ``docs/KNOWLEDGE_LIFECYCLE.md``
* ``docs/CAPABILITY_LIFECYCLE.md``
* ``docs/GENERATION_MODEL.md``

Design constraints honoured here:

* **No model inference.** Nothing in this package calls a model.
* **No provider coupling.** The knowledge engine has no knowledge of any
  model provider. Runtime model access is a separate concern (see
  ``model_interface.py``).
* **Provider independence.** A capability or knowledge claim's origin is
  an opaque ``agent_id``; it may be any provider's model.
* **Everything is auditable.** Every state change is recorded in a
  hash-chained audit log.
* **Nothing is deleted.** Claims and capabilities are archived, never
  removed.

The engine is deliberately small. It has no orchestration, no agent
loop, and no weight adaptation.
"""

from __future__ import annotations

__version__ = "1.0.0"

__all__ = [
    "__version__",
]
