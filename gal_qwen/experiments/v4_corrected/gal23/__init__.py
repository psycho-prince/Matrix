"""GAL Protocol 2.3 — mechanism-isolation experiment package.

A continuation of GAL Protocol 2.2 Corrected, not a replacement. The
GAL 2.2 implementation is **not modified** by this package; GAL 2.3
owns its own dataset, budget, arms and analysis modules and imports
only read-only helpers from GAL 2.2.

Modules
-------

``dataset``    the seven-task-type generator with opaque identifiers
``arms``       the seven arms, including the content-matched F/G pair
``budget``     the ``2.3-governance-matched-v1`` information-budget policy
``analysis``   the preregistered statistics (exact DP permutation, Holm)
``runner``     execution with resume, immutable writes and retries
"""

from gal_qwen.experiments.v4_corrected.gal23.analysis import (
    HYPOTHESIS_SPECS,
    PRIMARY_HYPOTHESES,
    analysis_fingerprint,
    apply_holm,
    exact_signflip_p,
    holm_bonferroni,
    run_hypothesis,
)
from gal_qwen.experiments.v4_corrected.gal23.arms import (
    ARM_NAMES,
    ARM_SPECS,
    GOVERNANCE_PAIR,
    build_arm_context,
    build_prompt,
)
from gal_qwen.experiments.v4_corrected.gal23.budget import (
    BUDGET_POLICY_VERSION,
    FG_GAP_TOLERANCE,
    FG_PAIR,
)
from gal_qwen.experiments.v4_corrected.gal23.dataset import (
    PROTOCOL_VERSION,
    TASK_TYPES,
    generate_dataset,
    join_oracle,
    validate_dataset,
)
from gal_qwen.experiments.v4_corrected.gal23.runner import (
    InferenceConfig,
    run_seed,
)

__all__ = [
    "PROTOCOL_VERSION", "TASK_TYPES", "BUDGET_POLICY_VERSION",
    "FG_GAP_TOLERANCE", "FG_PAIR", "GOVERNANCE_PAIR",
    "ARM_NAMES", "ARM_SPECS", "PRIMARY_HYPOTHESES", "HYPOTHESIS_SPECS",
    "generate_dataset", "validate_dataset", "join_oracle",
    "build_arm_context", "build_prompt",
    "exact_signflip_p", "holm_bonferroni", "run_hypothesis", "apply_holm",
    "analysis_fingerprint",
    "InferenceConfig", "run_seed",
]
