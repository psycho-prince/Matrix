# Collective Intelligence Design

**Version:** 1.0
**Status:** Proposed specification, **not yet implemented and not part of
GAL 2.3**.
**Scope:** A future three-agent research condition — Alpha (exploration),
Beta (independent problem-solving), Gamma (verification and adversarial
review) — for testing whether collaboration produces capabilities no
individual agent had.

**Companions:** `KNOWLEDGE_LIFECYCLE.md`, `CAPABILITY_LIFECYCLE.md`,
`GENERATION_MODEL.md`.

> **Status warning.** This document describes a **future, separately
> approved** research condition. It must **not** be introduced into the
> GAL 2.3 mechanism-isolation experiment. GAL 2.3's question is whether
> evidence governance beats raw information; adding a three-agent
> condition would confound that comparison with a change in agent count,
> communication topology and compute allocation simultaneously.

---

## 0. The central question

> Does collaboration among independent agents produce a capability that
> none of them possessed individually?

This is strictly stronger than "does the group score higher than the best
individual". Three agents can produce a better *aggregate answer* by
pooling independent guesses — that is not emergent capability. The
research programme needs the stronger claim, and the design must be able
to **fail** it.

---

## 1. Why majority voting is not verification

**Majority voting is a consensus heuristic, not a verification method.**
It fails in at least four ways that matter here:

| Failure | Mechanism |
|---------|-----------|
| **Shared bias** | Three agents with the same model, the same prompt template and the same training data produce *correlated* errors. Agreement then measures shared bias, not truth. |
| **Correlated evidence** | If all three saw the same source, they are three copies of one evidence item. Under `KNOWLEDGE_LIFECYCLE.md` §4.1 this is **one** piece of evidence. GAL 2.2's v3 generator made exactly this mistake by counting copies of one model output as agreement. |
| **Sycophancy** | Once agents see each other's answers, later agents tend to converge on the first visible answer, destroying the independence the design depends on. |
| **Amplified error** | A confidently wrong majority is *more* harmful than one agent's error, because it suppresses the dissenting signal. |

**Therefore, in this design:**

* Vote counts are recorded as an **observation**, never as a verification.
* Verification requires the independence rules: distinct
  `origin_artifact`, and — for adversarial review — a distinct agent.
* A claim that reaches `Verified` through collective review must cite
  evidence satisfying §4, not a vote tally.
* A majority that fails the independence check is recorded as
  `corroboration_without_independence` and **cannot** advance a claim.

---

## 2. Agent roles

| Agent | Role | Behaviour |
|-------|------|-----------|
| **Alpha** | Exploration | Seeks novel approaches, unorthodox hypotheses, and candidate discoveries that the others have not considered |
| **Beta** | Independent problem-solving | Solves the task directly and thoroughly, without reference to the others' approaches |
| **Gamma** | Verification and adversarial review | Attempts to **refute** candidate claims and solutions; reports contradictions and failure modes rather than agreement |

**The roles must not degenerate into stages of a pipeline.** If Gamma
only ever confirms, the design has degenerated into a two-agent system
with an echo. Gamma's mandate explicitly includes *refuting*.

---

## 3. Protocol

### 3.1 Stage 1 — Independent task exposure

Each agent receives the task **independently**, with no visibility of the
others' work. Same task, same prompt template, same model, same
generation settings, same token budget.

Each agent's response is recorded as an **independent response record**
with its own prompt hash, memory hash and provenance.

### 3.2 Stage 2 — Independent responses

All three agents produce a complete response **before** any exchange.
This ordering is enforced by the engine, not by convention: the exchange
stage refuses to run if any agent's independent response is missing.

### 3.3 Stage 3 — Knowledge exchange

Agents may share **claims and evidence**, not answers.

| Shared | Not shared |
|--------|-----------|
| Candidate claims with their evidence references | The other agent's final answer |
| Retrieved records | The other agent's reasoning trace |
| Proposed relations | Confidence scores without evidence |

**Why claims and not answers:** sharing answers invites anchoring and
convergence, which destroys independence and inflates apparent agreement.
Sharing claims with provenance preserves divergent reasoning while
enabling genuine knowledge integration.

### 3.4 Stage 4 — Evidence evaluation

For each candidate claim that has been raised by any agent:

1. **Gamma** attempts refutation, recording each attempt as an evidence
   item with a distinct `origin_artifact`.
2. The claim's evidence set is checked for **independence** (§4.1 of the
   knowledge lifecycle).
3. The claim advances only if the verification rules are satisfied.

**A claim proposed by Gamma is not verified by Gamma.** Self-verification
is refused, exactly as for any other agent.

### 3.5 Stage 5 — Conflict resolution

When two claims conflict:

1. Both are marked `Disputed`; neither is silently preferred.
2. Gamma attempts refutation of both.
3. If evidence resolves the conflict, the losing claim is `Superseded` or
   `Invalidated` with a recorded reason; the winner may become `Verified`.
4. If the conflict is **not** resolvable, it is carried forward as
   `Disputed` — and the affected task is recorded as unresolved rather
   than forced to a consensus answer.

**Unresolved conflicts are a legitimate outcome.** A design that always
produces a consensus answer is not measuring truth.

### 3.6 Stage 6 — Joint discoveries

Claims that no single agent proposed, but that emerge from combining
claims from two or more agents, are recorded with **joint provenance**:

| Field | Meaning |
|-------|---------|
| `origin_agent_ids` | All contributing agents |
| `contribution_weights` | Recorded per agent, from evidence references |
| `derivation` | The combination that produced the claim |

**Attribution rule:** a joint discovery's contribution is assigned by
*evidence reference*, not by confidence or by a self-report. An agent
that contributed one supporting evidence item and nothing else has a
small contribution weight, regardless of what it claims.

### 3.7 Stage 7 — Consolidation

Consolidated knowledge enters the shared knowledge store under the
normal lifecycle rules. Only claims that reach `Verified` or
`Disputed` with a recorded reason are consolidated. `Candidate` claims
remain candidates.

### 3.8 Stage 8 — Evaluation

The group answer is evaluated on the **evaluation split**, with the
private oracle held outside all model-facing components.

---

## 4. Measuring whether collaboration helps

### 4.1 The comparison that matters

| Condition | Description |
|-----------|-------------|
| **Best individual** | The highest-scoring single agent's score on the same task set |
| **Group** | The consolidated group's score on the same task set |
| **Random baseline** | A matched-compute single agent with the same token budget |
| **Oracle-free consensus** | Majority vote among the three, recorded as an observation |

The headline quantity is:

```
collaboration_gain = group_score − max(alpha_score, beta_score, gamma_score)
```

**A positive gain on the aggregate is necessary but not sufficient.** It
could come from pooling independent guesses. The stronger question is
whether the group produced a **capability** that no individual had.

### 4.2 The capability-level test

Under `CAPABILITY_LIFECYCLE.md` §5.5, a candidate emergent capability
requires all five conditions. For the collective case, condition 4 —
**reproduction** — has a specific meaning:

> The joint capability must be reproducible by a **different agent
> configuration** (or a different trio) working from the consolidated
> snapshot alone, without access to the collaboration transcript.

If the capability only exists because of the collaboration transcript, it
was not consolidated — it was a conversational artifact, and it does not
transfer.

### 4.3 Matched compute

Every condition must receive the same total budget:

| Budget element | Rule |
|----------------|------|
| Total inference calls | Equal across group and individual conditions |
| Total input tokens | Equal (measured, not estimated) |
| Total output tokens | Equal (measured, not estimated) |
| Per-call settings | Identical |
| Wall-clock | Recorded, but not equalised — the group condition is inherently serial in some phases and that is a real cost, not a confound to hide |

**The group condition is inherently more expensive in wall-clock time**
because of its serial phases. That cost must be reported, not
normalised away.

---

## 5. Controls

| Control | Mechanism |
|---------|-----------|
| Independent exposure | Enforced ordering: no agent sees another's work before Stage 2 completes |
| Separate initial responses | Each recorded with its own prompt/memory hashes |
| Evidence, not answers, exchanged | Exchange stage filters answer-shaped payloads |
| Adversarial mandate for Gamma | Gamma's record must include refutation attempts, not only confirmations |
| Independence check on evidence | Duplicate `origin_artifact` blocks verification |
| No self-verification | Refused by the engine, including for Gamma |
| Unresolved conflicts preserved | Forced consensus is prohibited |
| Contribution by evidence reference | Not by self-report or confidence |
| Matched compute and token budgets | Measured and reported |
| Oracle isolation | The private oracle never enters any prompt |
| Immutable transcripts | Every stage's records are immutable once written |

---

## 6. Required records

| Record | Contents |
|--------|----------|
| `task_exposure` | Which agent saw which task, when, under which prompt hash |
| `independent_response` | Each agent's pre-exchange response, immutable |
| `exchange_record` | What was shared, between which agents, under which rules |
| `evidence_item` | Every evidence item with its `origin_artifact` |
| `refutation_attempt` | Gamma's attempts, including failures |
| `conflict_record` | The conflicting claims and the resolution or its absence |
| `joint_claim` | A joint discovery with contribution attribution |
| `consolidation_record` | What entered the shared store and under which state |
| `phase_transition` | The ordering evidence proving independence was preserved |

**`phase_transition` is the structural guard.** It records that Stage 2
completed for all three agents before Stage 3 began, making the
independence claim auditable rather than asserted.

---

## 7. Adverse cases the design must handle

| Case | Required behaviour |
|------|-------------------|
| All three agents agree on a **wrong** answer | Recorded as a failed collective outcome; the disagreement with the oracle is measured. Agreement is not verification, so the claim must not reach `Verified` without independent evidence. |
| All three agents cite the **same** evidence item | The evidence set fails the independence check → `corroboration_without_independence`; the claim cannot advance. |
| Gamma refutes **every** claim | Valid outcome. Refutation attempts are recorded; claims that cannot be verified stay `Disputed` or `Rejected`. Gamma's success is measured by the quality of its refutations, not by a confirmation count. |
| One agent produces an empty or unparseable response | Recorded in its own status category; it does not inherit the others' answers, and the group proceeds with the remaining evidence, with the degradation recorded. |
| A conflict cannot be resolved | Carried as `Disputed`; the task is recorded as unresolved. No forced consensus. |
| The group scores **below** the best individual | Recorded as such. The condition is designed so this can happen and is reported. |
| An agent attempts to verify its own claim | Refused by the engine; the attempt is logged. |
| A joint claim is proposed but only one agent actually contributed evidence | Contribution attribution reflects the evidence, not the proposal. |

---

## 8. Relationship to the generation model

The collective condition composes with the generation model as follows:

| Generation | Role of the collective condition |
|------------|-------------------------------|
| G0 | Establishes the individual-agent baseline that "best individual" is measured against |
| G1 | Tests whether a joint discovery survives into a single-agent successor |
| G2 | Tests whether joint discoveries can be composed by a later generation |
| G3 | Tests whether collective capability persists across three transitions |

**The critical test** is at G1: a joint discovery that Gamma verified but
that Alpha alone could not have produced, **and that a successor agent
can reproduce from the consolidated snapshot alone**, is a candidate
emergent capability. If the successor cannot reproduce it, the joint
discovery was a conversational artifact and did not become knowledge.

---

## 9. What this design cannot establish

1. **Not emergent intelligence.** Even a reproduced joint capability is a
   *candidate*. The label requires a separate, stronger stage of evidence.
2. **Not collective consciousness.** Three prompt configurations over one
   model are not three minds.
3. **Not human-scale collaboration dynamics.** No communication cost
   modelling, no social structure, no negotiation.
4. **Not generalisation beyond the task distribution.**
5. **Not causal claims about agent count.** One trio is not a scaling
   study; adding agents changes topology and compute together.

---

## 10. Sequencing and gating

| Step | Requires |
|------|----------|
| Implementation of the phase-ordering guard | Complete, tested |
| Single-agent baselines across all three roles | Complete, measured |
| Matched-compute verification | Complete, measured |
| Independent preregistration of the collective hypotheses | Yes |
| **Separate user approval for the collective condition** | **Yes — it must not ride along with a mechanism-isolation experiment** |

**The collective condition is not in GAL 2.3.** It is specified here so
the design work is done, and it will be proposed as a separately
preregistered stage after the generation model has produced at least one
fully audited lineage.
