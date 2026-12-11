# GAL 2.3 — Go/No-Go Decision on the 60-Seed Confirmatory Run

**Date:** 2026-11-25
**Decision requested:** Authorise (or not) the 60-seed, 2,940-evaluation
GAL 2.3 confirmatory run (~13 hours).
**Decision:** **NO-GO on the run as designed.**

**Consolidated reassessment:**
`research/GAL_2.3_LINEAGE_CLAIM_REASSESSMENT.md` — the five reasons,
the corrected BAM citation, the direct competitor, the unresolved
Boutilier reference, the claim-by-claim prior-art matrix, the redesigned
ancestry manipulation, and the new Gate 1 specification.

*(BAM = Nassar, Brennan, Evans & Lowrey, "BAM: Bayes with Adaptive
Memory", ICLR 2022, **arXiv:2202.02405v2** — the corrected identifier;
see the reassessment document, section 2.)*

---

## 1. Summary of the decision

| | |
|---|---|
| **Phase C (pre-flight)** | **Complete.** 245/245 evaluations, all `scored`, 0 infrastructure failures, 0 retries, F/G token gap exactly 0 on every seed. |
| **Phase D (prior-art audit)** | **Complete.** 9 papers verified directly; 3 from October 2026 the plan did not know about. |
| **Go/no-go on 13 h** | **NO-GO as designed.** |
| **Cost to reach this decision** | **~1.5 h of compute, not 13 h.** |
| **Independent audit** | Two auditors on separate search paths; **converged** on the pre-empting paper and on the open 4-way conjunction; **caught a wrong arXiv ID in my own citation** and added a stronger design finding (§2.5) |

---

## 2. Why: five independent reasons, each sufficient

### 2.1 The treatment is inert — measured

From the pre-flight (`PREFLIGHT_5_SEED_REPORT.md`):

| Quantity | Value |
|---|---|
| F and G holding **identical values** on successor observations | **4 of 6** |
| F vs G stale-assertion rate | **0.400 vs 0.400** |
| F vs G task-level disagreements | **4 of 35** |
| **H4 effect** | **exactly 0.0000** |
| **H5 effect** | **exactly 0.0000** (both arms 1.000 on every seed) |

A 60-seed run of an inert treatment measures noise at 60× the cost.

### 2.2 The question is preempted — on our model

**arXiv:2610.13008v2**, *Provenance-Aware Belief Updating in Human-AI
Feedback Loops* (Huang, Liu, Chong, Yin, Zhao; NeurIPS 2026 Workshop on
Dynamic Alignment), verified during the audit:

> "We study whether **language models can use supplied report lineage to
> update according to evidence provenance rather than report count**."

Same question. **Qwen3-4B** — our model. Their solution is a *training*
objective (LQET); ours is a prompt marker. If lineage requires training
to become actionable, a marker-only design has little to show.

### 2.3 The finding is preempted — independently

**arXiv:2606.22030v2**, *When Does Belief-Based Agent Memory Help?*
(Singh):

> "Bayesian belief updating alone provides **little benefit over naive
> last-write-wins** because existing conversational memory benchmarks
> rarely contain contradictory or differently reliable evidence."

This is the same result our pre-flight produced, from an independent
direction, on a different benchmark. It also reports a **27.5-point
metric discrepancy** (token-F1 vs LLM-as-judge) — a reproducibility
warning that bears on GAL 2.3's metric choice.

### 2.4 The known fix is absent — and the literature names it

**arXiv:2610.12788v1**, *What Counts as Evidence?* (Zhang, Jiang, Lu),
across 13 LLMs:

> "**identifying an epistemic cue and allowing it to influence judgment
> are distinct, experimentally measurable aspects of model behavior**"

and, on intervention:

> "adding the principle increases [reliability sensitivity] by a further
> **39.2 and 47.2 percentage points** relative to the ledger"

**GAL 2.3's instruction block never explains what `(VER)`, `(REV)`,
`(WDR)` or `(CNF)` mean.** The literature says that is precisely why a
cue is not acted upon. This is a known, cheap fix that GAL 2.3 does not
apply — and applying it would change the experiment into a different,
more useful one.

---

## 2.5 A fifth, structural reason: the contrast does not test the claim

An independent prior-art auditor, working from a separate search path,
found a problem deeper than inertness:

> **"The decisive experiment (Arm G vs Arm F) is a governance-marker
> ablation, not a lineage method.** […] **the proposed decisive contrast
> cannot, even if won, establish the claimed contribution.**"

GAL 2.3 claims **lineage-aware** evidence management. But F and G hold
the **same records with the same provenance** — only the status label
differs. Ancestry would require varying the **copy structure itself**
(are these claims copies of one another, or independent observations?).

**So the 13 hours would buy a result about staleness labelling, not
about ancestry** — and staleness labelling is already covered by BAM
plus changepoint-scaled-prior work and by temporal knowledge graphs.

This is a *design* mismatch, not a bug. It cannot be fixed by an
amendment; it requires a different arm set, a different budget-matching
rule (copy structure must be token-identical), and a new
preregistration.

**What the auditor proposes instead:**

> **"To make it a research contribution, the decisive manipulation must
> be ancestry/dependence**, e.g. identical token budgets and identical
> underlying facts, with records either (i) carrying ancestry markers or
> (ii) *not* carrying them, with the copy structure held identical."

---

## 3. What is *not* a reason for the no-go

For completeness, and to avoid overstating the case:

* **The pre-flight did not fail.** 245/245 evaluations, zero failures,
  zero retries, exact budget match, oracle isolated, accounting identity
  holds. The implementation is sound.
* **The pre-flight found two real defects** (Amendments A2 and A3) that
  would each have invalidated the confirmatory result. A2 would have
  **inflated** H3 and H4; A3 would have **silently disabled** H4 and H5.
  Both were caught in 1.5 h instead of 13.
* **The infrastructure is ready.** 109 tests pass; the lock is valid; the
  preregistration hash is unchanged; resume works; the aggregate
  computes at every intermediate run state.
* **GAL 2.3's arm structure is sound.** A–G with the content-matched
  F/G pair is a good design, and the F/G token gap of 0 is a genuinely
  clean control.

The problem is not that the experiment is badly built. It is that **the
mechanism it measures does not act, and the question it asks has
already been asked on the same model.**

---

## 4. Recommended next actions

### 4.1 Immediate — a 2-hour mechanism test (recommended, BUT REVISED)

*Revised after the independent auditor's finding in §2.5: the F/G
contrast manipulates staleness, not ancestry, so even a win would not
establish the claimed contribution. The test below is therefore worth
running for a **different reason** than originally stated — not as a
precondition for the 60-seed run, but as a cheap measurement of **how
much LLM belief behaviour is steerable by prompt-level status
annotation**. That question is live regardless of which arm set is
eventually used.*

Before any larger commitment, test whether the mechanism can be made to
act at all:

1. **Add an explicit epistemic principle to the instruction block**,
   defining what `(VER)`, `(REV)`, `(WDR)` and `(CNF)` mean and how to
   act on them. This is the arXiv:2610.12788 intervention.
2. **Make F's withdrawal records state the observation, not the
   conclusion** — so G's marker carries information F does not have.
   This removes the design cause of inertness.
3. Run **10 seeds × arms F and G only** = 140 evaluations, ~2 hours.
4. **Decision rule, fixed in advance:** if F and G remain statistically
   indistinguishable, the marker-based governance approach is dead and
   the compute should go to the proposal's Experiment 01 instead. If they
   separate, the finding is *"prompt-level status annotation steers LLM
   belief"* — a real and citable result, but **not** a lineage result,
   and the 60-seed run still does not follow.

**What would actually justify a 60-seed run** is an **ancestry**
manipulation: identical facts, identical token budget, and records that
are either marked with their ancestry or not, **with the copy structure
held identical**. That is a different experiment — new arms, new
budget-matching rule, new preregistration — and it should be designed
after the proposal's Gate 1 (the mathematical specification) is
complete, because the ancestry manipulation must be defined in terms of
that model.

### 4.1a A cheaper, sharper alternative: manipulate the copy structure

The auditor's point has an experimental counterpart that does not
require new arms — it requires a **different manipulation within the
existing arms**. Currently F and G hold the same *records*. Instead:

* **Arm F'**: the successor receives the same **facts** but the records
  are presented as **independent observations** (each with its own
  source), token-matched to
* **Arm G'**: the successor receives records marked as **one copied from
  another** (ancestry markers), with the same facts and the same token
  budget.

This directly manipulates **ancestry** while holding facts and budget
fixed. It is the same cost per evaluation as F/G, and it tests the
claimed contribution rather than a proxy for it.

The catch, which must be handled honestly: the token budget must stay
matched, and ancestry markers cost tokens. The GAL 2.3 budget module
already solves this kind of problem for the F/G pair (it matched the gap
to **exactly 0** on every seed), so the machinery exists — but the
matching rule would need to be re-derived for ancestry markers, and that
is a protocol amendment requiring a new lock.

### 4.2 Reframe — a component study of a published method

Position GAL 2.3 as a **training-free ablation of arXiv:2610.13008**:
does prompt-level lineage annotation substitute for LQET's training
objective? This requires adding an LQET-style training arm. It is a
larger change, but it produces a *comparable* result against a
*published* baseline, which is worth much more than a self-contained
effect size.

### 4.3 Pivot — the proposal's Experiment 01

The plan's binary-regime A→B→A design is cheap, has 200-seed sample
sizes, uses **real** baselines (BAM, BOCPD, dependency-aware inference),
and directly tests the joint decision problem the audit found genuinely
open. It also has a **falsification criterion** built in, including:

> "If BAM combined with a standard dependency-aware Bayesian model
> achieves equivalent performance" → the hypothesis is rejected.

That is the experiment most likely to produce a defensible result.

### 4.4 Publish the negative result

The pre-flight is a clean, small, *real* finding: *prompt-level status
markers, with identical content and identical token budgets, do not
change LLM belief behaviour in a controlled synthetic setting.* It is
corroborated by three independent 2026 papers. It is worth writing up
**as a negative result**, not discarding.

---

## 5. What would change this decision

| Condition | Effect |
|---|---|
| The instruction block gains an explicit epistemic principle **and** F's records stop stating the governance conclusion | The mechanism may become actionable → the 10-seed F/G test becomes worth running → the 60-seed run may be justified |
| The programme decides to add LQET-style training as an arm | GAL 2.3 becomes a component study of arXiv:2610.13008 → **a different, better-specified experiment** |
| The programme completes Gate 1 (the mathematical specification) and Gate 4 (Experiment 01 preregistration) | The proposal's own sequence proceeds → GAL 2.3's synthetic-world experiment becomes unnecessary |
| Nothing changes | **No-go stands.** Do not spend 13 hours on an inert treatment |

---

## 6. Preserved state

Everything needed to resume, restart, or abandon is on disk and
hash-pinned in
`gal_qwen/experiments/v4_corrected/gal23/results/PAUSED_STATE_SNAPSHOT.json`:

| Artefact | State |
|---|---|
| Live pre-flight ledger | 245 records, all `scored`, 0 retries |
| Quarantined pre-A2 ledger | 63 records, excluded by quarantine not deletion |
| Preregistration | SHA-256 `7ef94e35…1251b`, **unchanged** |
| Lock | SHA-256 `1108883a…c891`, APPROVED |
| Amendments | A2 (task-question leakage), A3 (metric-router defect) |
| Hypotheses and scoring definitions | **Unmodified** |
| Pre-flight / confirmatory separation | **Maintained** |
| 60-seed confirmatory run | **Not started** |

---

## 7. The principle, applied

> The standard of evidence must be higher than the ambition of the
> claim.

The claim here is not "GAL 2.3 shows that governance helps". The claim
is "we established whether evidence-governed knowledge adaptation
produces a reproducible benefit independently of information quantity".
**The pre-flight answers that question: no effect was observed, because
the mechanism did not act.** Spending 13 hours to confirm an inert
treatment at higher precision would not raise the standard of evidence;
it would only raise the precision of a null.

And the plan's own framing anticipated exactly this:

> "A useful result is not necessarily a winning result. If we discover
> that dependency-aware Bayesian inference plus BAM already handles the
> problem, that is a valuable scientific conclusion. It prevents us from
> spending months building a redundant system."

We have spent 1.5 hours instead of 13, and learned something.
