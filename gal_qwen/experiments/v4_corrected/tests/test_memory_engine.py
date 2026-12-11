"""Stage 2 — memory engine tests.

The memory engine is what makes D and E different arms. It must implement
real decisions (retain / revise / reject / abstain), not prompt wording.
"""

import pytest

from gal_qwen.experiments.v4_corrected.dataset import generate_dataset
from gal_qwen.experiments.v4_corrected.memory import (
    InheritanceStore,
    inherit_verified,
    adapt_to_successor_environment,
)


@pytest.fixture(scope="module")
def dataset():
    return generate_dataset(7300)


@pytest.fixture(scope="module")
def store(dataset):
    return inherit_verified(dataset["verification"])


def test_inheritance_only_accepts_verified_claims(store, dataset):
    accepted = {c["fact_id"] for c in store.claims if c["status"] == "retained"}
    rejected = {c["fact_id"] for c in store.claims if c["status"] == "rejected"}
    verified = {c["fact_id"] for c in dataset["verification"]["facts"] if c["verified"]}
    unverified = {c["fact_id"] for c in dataset["verification"]["facts"] if not c["verified"]}

    assert accepted == verified
    assert unverified <= rejected
    assert not (accepted & rejected)


def test_rejected_claims_carry_a_reason(dataset):
    result = inherit_verified(dataset["verification"])
    rejected = [c for c in result.claims if c["status"] == "rejected"]
    assert rejected, "expected at least one rejected claim"
    for claim in rejected:
        assert claim["reason"], "a rejection must state why"


def test_inheritance_records_lineage(store):
    for claim in store.claims:
        assert claim["source_generation"] == 0
        assert claim["lineage"], "every inherited claim must record its lineage"
        assert claim["custodian_generation"] == 1


def test_adaptation_revises_superseded_claims(store, dataset):
    env = dataset["successor_environment"]["facts"]
    superseded_ids = {
        f["target_claim_id"] for f in env if f["change_type"] == "supersedes"
    }
    assert superseded_ids, "dataset must contain a supersession"

    transition = adapt_to_successor_environment(store, env)
    revised = {c["fact_id"] for c in transition.claims if c["status"] == "revised"}
    assert superseded_ids <= revised, "superseded claims must be revised"
    assert transition.n_revised >= 1


def test_adaptation_invalidates_without_replacement(store, dataset):
    env = dataset["successor_environment"]["facts"]
    invalidated_ids = {
        f["target_claim_id"] for f in env if f["change_type"] == "invalidates"
    }
    assert invalidated_ids, "dataset must contain an invalidation"

    transition = adapt_to_successor_environment(store, env)
    invalidated = {
        c["fact_id"] for c in transition.claims if c["status"] == "invalidated"
    }
    assert invalidated_ids <= invalidated


def test_adaptation_retains_unaffected_claims(store, dataset):
    env = dataset["successor_environment"]["facts"]
    affected = {
        f["target_claim_id"]
        for f in env
        if f["change_type"] in ("supersedes", "invalidates")
    }
    transition = adapt_to_successor_environment(store, env)
    retained = {c["fact_id"] for c in transition.claims if c["status"] == "retained"}
    expected_retained = {
        c["fact_id"] for c in store.claims
        if c["status"] == "retained" and c["fact_id"] not in affected
    }
    assert expected_retained <= retained


def test_adaptation_records_a_full_decision_log(store, dataset):
    env = dataset["successor_environment"]["facts"]
    transition = adapt_to_successor_environment(store, env)

    assert transition.log, "adaptation must produce a decision log"
    for entry in transition.log:
        assert entry["decision"] in {"retained", "revised", "invalidated", "rejected"}
        assert entry["fact_id"]
        assert entry["reason"], "every decision needs a reason"
        assert "source_generation" in entry
        assert "custodian_generation" in entry


def test_adaptation_is_deterministic(store, dataset):
    env = dataset["successor_environment"]["facts"]
    a = adapt_to_successor_environment(store, env)
    b = adapt_to_successor_environment(store, env)
    assert [c["status"] for c in a.claims] == [c["status"] for c in b.claims]
    assert [c["value"] for c in a.claims] == [c["value"] for c in b.claims]


def test_adaptation_does_not_mutate_the_source_store(store, dataset):
    env = dataset["successor_environment"]["facts"]
    before = [(c["fact_id"], c["status"], c["value"]) for c in store.claims]
    adapt_to_successor_environment(store, env)
    after = [(c["fact_id"], c["status"], c["value"]) for c in store.claims]
    assert before == after, "adaptation must not mutate generation-0 memory"


def test_revised_claim_carries_the_new_value(store, dataset):
    env = dataset["successor_environment"]["facts"]
    supersession = next(f for f in env if f["change_type"] == "supersedes")
    transition = adapt_to_successor_environment(store, env)
    revised = next(
        c for c in transition.claims if c["fact_id"] == supersession["target_claim_id"]
    )
    assert revised["value"] == supersession["new_value"]
    assert revised["previous_value"] != revised["value"]


def test_invalidated_claim_has_no_value(store, dataset):
    env = dataset["successor_environment"]["facts"]
    invalidation = next(f for f in env if f["change_type"] == "invalidates")
    transition = adapt_to_successor_environment(store, env)
    invalidated = next(
        c for c in transition.claims if c["fact_id"] == invalidation["target_claim_id"]
    )
    assert invalidated["value"] is None
