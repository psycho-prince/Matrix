"""Tests for Amendment A1 and the confirmatory-extension machinery.

Covers:
* the Monte Carlo permutation test agrees with the exact test;
* the dispatch between exact and Monte Carlo;
* the amended (WDR) phrasing produces a scorable abstention;
* the amended phrasing preserves the D/E budget match;
* the primary outcome is INVARIANT to the amendment (this is what makes the
  pooled 40-seed analysis valid);
* the confirmatory seed list is correct and all seeds validate.
"""

import pytest

from gal_qwen.experiments.v4_corrected import budget_arms
from gal_qwen.experiments.v4_corrected.analysis import (
    exact_paired_permutation_p,
    monte_carlo_paired_permutation_p,
    paired_permutation_p,
)
from gal_qwen.experiments.v4_corrected.budget import (
    BUDGET_POLICY_AMENDMENT,
    MARKER_WITHDRAWN,
    WITHDRAWN_VALUE,
    WITHDRAWN_VALUE_LEGACY,
)
from gal_qwen.experiments.v4_corrected.dataset import generate_dataset
from gal_qwen.experiments.v4_corrected.leakage import audit_leakage
from gal_qwen.experiments.v4_corrected.memory import (
    adapt_to_successor_environment,
    inherit_verified,
)
from gal_qwen.experiments.v4_corrected.tokenization import count_tokens

CONFIRMATORY_SEEDS = tuple(range(7311, 7341))
PILOT_SEEDS = tuple(range(7301, 7311))
ALL_SEEDS = tuple(range(7300, 7341))

D = "D_gal_verified_inheritance"
E = "E_gal_adaptive_inheritance"
DPLUS = "Dplus_raw_successor_observations"

ABSTENTION_TOKENS = {
    "unknown", "unanswerable", "insufficient information",
    "cannot be determined", "not determinable", "no answer",
}


# ---------------------------------------------------------------- Monte Carlo

def test_monte_carlo_agrees_with_exact_on_n10():
    """The Monte Carlo test must approximate the exact test closely."""
    diffs = [0.2, 0.1, 0.0, -0.1, 0.3, 0.2, 0.1, 0.15, 0.05, 0.25]
    p_exact, _, _ = exact_paired_permutation_p(diffs)
    p_mc, total, _ = monte_carlo_paired_permutation_p(
        diffs, n_permutations=200000, seed=20261118
    )
    assert total == 200000
    assert abs(p_mc - p_exact) < 0.02, f"{p_mc} vs {p_exact}"


def test_monte_carlo_is_deterministic():
    diffs = [0.3, -0.1, 0.2, 0.05, 0.4, 0.15] * 5
    a = monte_carlo_paired_permutation_p(diffs, n_permutations=10000)
    b = monte_carlo_paired_permutation_p(diffs, n_permutations=10000)
    assert a == b


def test_monte_carlo_never_returns_zero():
    p, _, _ = monte_carlo_paired_permutation_p([1.0] * 20, n_permutations=1000)
    assert p > 0.0


def test_monte_carlo_null_case_gives_p_near_one():
    p, _, _ = monte_carlo_paired_permutation_p(
        [0.0] * 20, n_permutations=10000
    )
    assert p == pytest.approx(1.0, abs=0.01)


def test_dispatch_uses_exact_for_small_n():
    p, total, extreme, method = paired_permutation_p([0.5] * 10)
    assert method == "exact"
    assert total == 1024


def test_dispatch_uses_monte_carlo_for_large_n():
    p, total, extreme, method = paired_permutation_p(
        [0.5] * 30, n_permutations=10000
    )
    assert method == "monte_carlo"
    assert total == 10000


def test_dispatch_method_is_recorded_for_n30():
    diffs = [0.2] * 30
    _, _, _, method = paired_permutation_p(diffs)
    assert method == "monte_carlo"


def test_monte_carlo_matches_scipy_wilcoxon_where_equivalent():
    scipy_stats = pytest.importorskip("scipy.stats")
    diffs = [0.2, 0.1, 0.0, -0.1, 0.3, 0.2, 0.1, 0.15, 0.05, 0.25]
    p_mc, _, _ = monte_carlo_paired_permutation_p(
        diffs, n_permutations=200000, seed=20261118
    )
    p_scipy = float(
        scipy_stats.wilcoxon(diffs, alternative="two-sided",
                             method="exact").pvalue
    )
    assert abs(p_mc - p_scipy) < 0.02, f"{p_mc} vs {p_scipy}"


# ---------------------------------------------------------------- Amendment A1

def test_amendment_is_declared():
    assert BUDGET_POLICY_AMENDMENT == "A1-wdr-abstention-protocol-v1"
    assert WITHDRAWN_VALUE == "UNKNOWN (withdrawn)"
    assert WITHDRAWN_VALUE_LEGACY == "no value recorded"


def test_amended_value_is_shorter_than_it_looks_but_longer_than_legacy():
    """The amendment costs more tokens; that must be measured, not assumed."""
    legacy_tokens = count_tokens(WITHDRAWN_VALUE_LEGACY)
    amended_tokens = count_tokens(WITHDRAWN_VALUE)
    assert amended_tokens > legacy_tokens
    assert amended_tokens == 5
    assert legacy_tokens == 3


def test_marker_width_is_unchanged_by_the_amendment():
    """Only the VALUE changed; the marker token width must stay uniform."""
    from gal_qwen.experiments.v4_corrected.budget import ALL_MARKERS

    widths = {count_tokens(m) for m in ALL_MARKERS}
    assert len(widths) == 1, f"markers no longer uniform: {widths}"


def test_amended_value_contains_an_abstention_token():
    """The amended wording must actually name the required response."""
    assert "UNKNOWN" in WITHDRAWN_VALUE


def test_amendment_preserves_the_de_budget_match():
    """Max |E - D| must stay within the 5-token tolerance for all seeds."""
    worst = 0
    for seed in ALL_SEEDS:
        data = generate_dataset(seed)
        store = inherit_verified(data["verification"])
        tr = adapt_to_successor_environment(store, data["successor_environment"])
        tokens = {}
        for arm in (D, E):
            recs = budget_arms.render_arm_records(arm, data, store, tr)
            tokens[arm] = budget_arms.measure_records(recs)["memory_tokens"]
        worst = max(worst, abs(tokens[E] - tokens[D]))
    assert worst <= 5, f"amendment widened the D/E gap to {worst} tokens"


def test_amendment_does_not_change_arms_a_b_c_d():
    """Only E and D+ render a withdrawn claim; A/B/C/D must be untouched."""
    for seed in (7301, 7311, 7340):
        data = generate_dataset(seed)
        store = inherit_verified(data["verification"])
        tr = adapt_to_successor_environment(store, data["successor_environment"])

        for arm in ("A_no_persistence", "B_static_retrieval",
                    "C_naive_copying", D):
            legacy = _records_with(arm, data, store, tr, WITHDRAWN_VALUE_LEGACY)
            amended = _records_with(arm, data, store, tr, WITHDRAWN_VALUE)
            assert legacy == amended, (
                f"amendment changed arm {arm} at seed {seed}"
            )


def _records_with(arm, data, store, transition, withdrawn_value):
    original = budget_arms.WITHDRAWN_VALUE
    budget_arms.WITHDRAWN_VALUE = withdrawn_value
    try:
        return budget_arms.render_arm_records(arm, data, store, transition)
    finally:
        budget_arms.WITHDRAWN_VALUE = original


def test_primary_outcome_is_invariant_to_the_amendment():
    """THE VALIDITY CONDITION for pooling pilot and confirmatory seeds.

    The primary outcome covers the four ANSWERABLE task types only. The
    amendment changes the wording of the withdrawn-claim VALUE, which
    appears in exactly one memory record: the record describing the
    withdrawn entity.

    The invariance condition is therefore:

      for every ANSWERABLE task, the arm's memory must not contain the
      withdrawn entity's property at all.

    If that holds, the amended wording cannot influence any answerable
    task's answer, and the pooled primary outcome is identical under both
    phrasings.

    Note D+ renders the withdrawn observation as a (REC) record rather than
    a (WDR) record, so both phrasings do appear in D+'s context — but
    always as the withdrawn entity's property, which no answerable task
    asks about.
    """
    for seed in PILOT_SEEDS:
        data = generate_dataset(seed)
        store = inherit_verified(data["verification"])
        tr = adapt_to_successor_environment(store, data["successor_environment"])

        invalidated = next(
            f for f in data["successor_environment"]["facts"]
            if f["change_type"] == "invalidates"
        )
        withdrawn_subject = invalidated["subject"]
        withdrawn_attribute = invalidated["attribute"]

        # The amendment changes the wording of the WITHDRAWN record only.
        # D+ legitimately holds TWO records about the withdrawn entity —
        # the stale (VER) value and the raw (REC) withdrawal — because that
        # is exactly the ungoverned-state contrast it exists to provide.
        # What must hold is that the withdrawn WORDING occurs in exactly
        # one record per arm.
        for arm in (E, DPLUS):
            for value, wording in (
                (WITHDRAWN_VALUE_LEGACY, WITHDRAWN_VALUE_LEGACY),
                (WITHDRAWN_VALUE, WITHDRAWN_VALUE),
            ):
                records = _records_with(arm, data, store, tr, value)
                carriers = [r for r in records if wording in r]
                assert len(carriers) == 1, (
                    f"{arm}: the withdrawn wording appears in "
                    f"{len(carriers)} records: {carriers}"
                )
                assert withdrawn_subject in carriers[0]

        # Every ANSWERABLE task must not ask about the withdrawn entity's
        # property. If it did, the amendment could move that task's answer
        # and the pooled analysis would be invalid.
        for task in data["tasks"]:
            if task["task_type"] == "unanswerable":
                continue
            assert not (
                task["subject"] == withdrawn_subject
                and task["attribute"] == withdrawn_attribute
            ), (
                f"answerable task {task['task_id']} asks about the "
                f"withdrawn claim — the amendment would affect it"
            )


def test_amendment_changes_only_the_withdrawn_record():
    """Exactly one record differs between the two phrasings, for E and D+."""
    for seed in (7301, 7311):
        data = generate_dataset(seed)
        store = inherit_verified(data["verification"])
        tr = adapt_to_successor_environment(store, data["successor_environment"])

        for arm in (E, DPLUS):
            legacy = _records_with(arm, data, store, tr, WITHDRAWN_VALUE_LEGACY)
            amended = _records_with(arm, data, store, tr, WITHDRAWN_VALUE)
            assert len(legacy) == len(amended)

            differing = [
                (a, b) for a, b in zip(legacy, amended) if a != b
            ]
            assert len(differing) == 1, (
                f"{arm} at seed {seed}: {len(differing)} records changed, "
                f"expected exactly 1"
            )
            old, new = differing[0]
            assert WITHDRAWN_VALUE_LEGACY in old
            assert WITHDRAWN_VALUE in new


# ---------------------------------------------------------------- seeds

def test_confirmatory_seed_list_is_exactly_30_new_seeds():
    assert len(CONFIRMATORY_SEEDS) == 30
    assert CONFIRMATORY_SEEDS[0] == 7311
    assert CONFIRMATORY_SEEDS[-1] == 7340
    assert not set(CONFIRMATORY_SEEDS) & set(PILOT_SEEDS)
    assert 7300 not in CONFIRMATORY_SEEDS


def test_all_confirmatory_seeds_validate():
    for seed in CONFIRMATORY_SEEDS:
        data = generate_dataset(seed)
        from gal_qwen.experiments.v4_corrected.dataset import validate_dataset
        assert validate_dataset(data) == [], f"seed {seed} failed validation"
        actual = [
            f for f in audit_leakage(data) if f["leakage_type"] == "actual"
        ]
        assert actual == [], f"seed {seed} has actual leakage"


def test_abstention_outcome_is_aggregated_across_seeds():
    """REGRESSION TEST for a real bug in the confirmatory analysis.

    ``compute_secondary`` originally took the FIRST seed's
    ``unanswerable`` stats instead of aggregating across seeds. Whenever
    any seed differed from the first, the reported rate was wrong (D+
    reported 30/30 when the ledger said 29/30).

    This test constructs a synthetic seed set where the second seed
    differs, and asserts the aggregate reflects the true total.
    """
    from gal_qwen.experiments.v4_corrected.analysis import SeedArmResult
    from gal_qwen.experiments.v4_corrected.report_confirmatory import (
        compute_secondary,
    )

    def make(seed, unanswerable_correct):
        stats = {
            "unanswerable": {
                "n_tasks": 1,
                "total_correct": unanswerable_correct,
                "exact_match_accuracy": float(unanswerable_correct),
                "valid_responses": 1,
            },
        }
        return SeedArmResult(
            seed=seed,
            arm="Dplus_raw_successor_observations",
            exact_match_accuracy=0.5,
            semantic_containment_accuracy=0.0,
            valid_responses=1,
            correct_responses=unanswerable_correct,
            empty_responses=0,
            unparseable_responses=0,
            infrastructure_failures=0,
            intended_tasks=1,
            by_task_type=stats,
        )

    by_seed = {
        7311: {"Dplus_raw_successor_observations": make(7311, 1)},
        7312: {"Dplus_raw_successor_observations": make(7312, 0)},
        7313: {"Dplus_raw_successor_observations": make(7313, 1)},
    }
    secondary = compute_secondary(
        by_seed, ["Dplus_raw_successor_observations"]
    )
    stats = secondary["Dplus_raw_successor_observations"]
    assert stats["unanswerable_task_correct"] == 2, stats
    assert stats["unanswerable_task_total"] == 3, stats
    assert abs(stats["unanswerable_task_accuracy"] - 2 / 3) < 1e-9, stats

    # The first seed alone would have given 1/1 == 1.0 — the bug.
    assert stats["unanswerable_task_accuracy"] != 1.0


def test_confirmatory_seeds_are_reproducible():
    a = generate_dataset(7311)
    b = generate_dataset(7311)
    c = generate_dataset(7312)
    import json
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    assert json.dumps(a, sort_keys=True) != json.dumps(c, sort_keys=True)
