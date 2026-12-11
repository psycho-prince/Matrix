"""GAL Protocol 2.2 corrected — isolated implementation.

This package is a clean-room implementation of the five-arm GAL protocol.
It does NOT import from or modify ``gal_qwen.experiments.five_arm_runner*``
or ``gal_qwen.datasets.generator_v3`` — those remain as audit artifacts.

Design contract (see ``PROTOCOL.md``):

* One independent generator produces acquisition / verification /
  successor-environment splits plus held-out tasks.
* Model-facing tasks never contain answers; the private oracle is joined
  by ``task_id`` only, at scoring time.
* Five arms differ *only* in the memory context they receive.
* Every arm receives identical model, temperature, token limits and task list.
* Metrics separate model performance from system reliability.
"""

PROTOCOL_VERSION = "2.2-corrected"

__all__ = ["PROTOCOL_VERSION"]
