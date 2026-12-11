# GAL Novelty Assessment — Gate 3

**Date:** 2026-11-25
**Status:** Complete enough for a go/no-go decision.
**Instruments:** `research/GAL_PRIOR_ART_COMPARISON_V2.md` (verified
papers), the GAL 2.3 pre-flight report
(`gal_qwen/experiments/v4_corrected/gal23/reports/PREFLIGHT_5_SEED_REPORT.md`),
and Amendments A2/A3.

**These are research judgements based on the evidence gathered, not
certified novelty findings.**

---

## 1. The claim under assessment

> Using the ancestry and dependence structure of inherited evidence to
> make joint decisions about belief updating, context-specific retention,
> verification and new evidence acquisition across generations, under
> explicit resource constraints.

And, for GAL 2.3 specifically:

> Does evidence-governed knowledge adaptation improve successor
> capability beyond the benefit obtained from access to raw successor
> observations?

---

## 2. Component-level novelty: already established

| Proposed ingredient | Established? | Verified source |
|---|---|---|
| Adaptive retention under recurrence | **Yes** | BAM (arXiv:2202.02405), read in full during the audit |
| Change / regime detection | **Yes** | Adams & MacKay (arXiv:0710.3742) |
| Source reliability modelling | **Yes** | Dawid & Skene (1979), DOI:10.2307/2346806 |
| Avoiding double-counting correlated evidence | **Yes** | Bayesian evidence synthesis; Funk et al. (arXiv:2307.10594) on "rumor propagation" |
| Evidence diversity as distinct from source count | **Yes** | Variety of Evidence; arXiv:2610.12788 |
| Budgeted acquisition / verification | **Yes** | Active learning, value-of-information, active sensing |
| Generational transmission and fidelity | **Yes** | Lewis & Laland (2012); iterated learning; Roberts-Gaal et al. (2025) |
| Provenance in LLM-agent memory | **Yes** | arXiv:2606.22030 (provenance-capped updating); arXiv:2606.06240 (TOKI); arXiv:2609.17695 (GraphEcho); arXiv:2610.06192 (Copies or Sources?) |
| **Lineage-aware belief updating in LLMs** | **Yes — and on our model** | **arXiv:2610.13008, Qwen3-4B** |

**Verdict:** GAL 2.3 cannot claim novelty for any ingredient. The
proposal's own assessment (novelty risk "High" for every individual
ingredient, "Unresolved" for the joint combination) is **confirmed and
strengthened**.

---

## 3. Combination-level novelty: the honest position

### 3.1 What remains genuinely open

**The joint allocation problem** — deciding, at once, *which inherited
evidence to retain, which to verify, which to acquire, and what to
discount*, under **separate** memory and verification budgets, **across**
an inheritance boundary, when the environment **recurs**.

The audit found **no paper covering all four axes simultaneously**. Each
found paper covers one or two:

* BAM covers retention × recurrence — no ancestry, no budget.
* arXiv:2610.13008 covers ancestry × LLM updating — no recurrence, no
  budget, and it needs training.
* arXiv:2606.22030 covers reliability × provenance — no recurrence, no
  budget.
* arXiv:2609.17695 covers redundancy × provenance — no recurrence, no
  budget.
* Active learning covers budget × acquisition — no ancestry, no
  recurrence.

**This is a real gap.** It is narrow, and it is a *decision-policy* gap
rather than a *mechanism* gap.

### 3.2 What is no longer open

**The specific claim that "record count ≠ independent information" is a
research contribution.** It is a **published finding with a named
benchmark** (GraphEcho, arXiv:2609.17695) and a second measurement
(Copies or Sources?, arXiv:2610.06192).

**The specific claim that "LLMs can be made to use lineage" is open.**
arXiv:2610.13008 demonstrates it via training on Qwen3-4B. The open
question is only whether *prompt-level* annotation can substitute.

**The specific claim that "belief-based memory helps LLM agents" is
open in the affirmative.** arXiv:2606.22030 reports it **does not**, in
the absence of genuinely conflicting, differently-reliable evidence.

---

## 4. The GAL 2.3-specific assessment

### 4.1 What the pre-flight measured

| Observation | Value |
|---|---|
| F and G: identical values on successor observations | **4 of 6** |
| F and G: identical stale-assertion rate | **0.400 vs 0.400** |
| F and G: task-level outcome disagreements | **4 of 35** |
| H4 effect | **exactly 0.0000** |
| H5 effect | **exactly 0.0000** (both arms 1.000 on every seed) |
| F/G token-budget gap | **0 on every seed** (exact match) |

### 4.2 Why the mechanism is inert — two independent causes

**Cause 1 (design).** F's ungoverned records still carry the value text
`UNKNOWN (withdrawn)`, which *is* the governance conclusion. The
`(WDR)` marker labels a record whose content already gives the answer.

**Cause 2 (model).** The instruction block never explains what `(VER)`,
`(REV)`, `(WDR)` or `(CNF)` mean. arXiv:2610.12788 establishes that
recognising an epistemic cue and acting on it are **distinct,
separately measurable properties**, and that an explicit principle is
needed to close the gap — reporting +39.2 and +47.2 percentage point
increases in reliability sensitivity for 27B models when such a
principle is added.

**GAL 2.3 has neither cause fixed.** Its governance treatment is
inert for a *design* reason *and* a *model* reason, and the literature
says the model reason is the hard one.

### 4.3 A second, structural problem: the contrast does not test the claim

An independent prior-art auditor (dispatched in parallel) identified a
deeper issue than inertness, and I judge it correct:

> **"The decisive experiment (Arm G vs Arm F) is a governance-marker
> ablation, not a lineage method.** Arm G/F differ only in whether
> records carry markers indicating which value is current — that is a
> *staleness/recency marker*, not an *ancestry/dependence structure*.
> The experiment as described does not test the stated candidate
> contribution (ancestry-aware joint decisions)."

GAL 2.3's stated contribution is **lineage-aware** management across
generations. Its decisive manipulation varies **staleness labelling**,
not **copy structure**. Ancestry would require varying whether claims
are copies of one another or independent observations.

**So even a clean F/G win would not establish the claimed
contribution.** It would establish *"marking which value is current
improves decisions under drift"* — already covered by BAM plus
changepoint-scaled-prior work and by temporal knowledge graphs.

### 4.4 Novelty verdict for GAL 2.3

**Not novel as a mechanism.** It is a training-free, marker-based
rendering of belief-structure memory, tested on a contrast that
arXiv:2610.13008 has already posed on the same model family.

**And the contrast is misaligned with the claimed contribution.** It
manipulates recency, not ancestry, so it cannot establish the
lineage-aware claim even if it wins.

**The residual open gap, stated precisely** (independently reproduced
by both audits): *a joint decision rule over (retention set, dependency
model, verification targets) under a single budget, in a recurring
environment, with an inter-generational transmission chain.* This is a
gap in the **decision layer**, not the modelling layer — closer to an
optimal-control / POMDP formulation over a Bayesian-network-structured
memory than to a new inferential framework.

**Potentially valuable as a component study**, but only if reframed to
answer the question the literature leaves open: *what makes lineage
actionable for an LLM without training?*

**Currently uninformative as designed**, because the treatment is inert
and the contrast therefore cannot discriminate.

---

## 5. What would change these verdicts

| Change | Would make it | Would make it |
|---|---|---|
| Add an explicit epistemic principle to the instruction block | — | Addresses cause 2; tests the live question |
| Make F's records state the *observation*, not the *conclusion* | — | Addresses cause 1; makes the marker carry information F lacks |
| Add an LQET-style training arm | Turns GAL 2.3 into a component study of a published method | — |
| Reframe as "does prompt-level annotation substitute for provenance training?" | A defensible, comparable research question | — |
| Narrow to the joint allocation problem under budgets | — | — |
| Leave as-is and run 60 seeds | — | Measures an inert treatment across 60 seeds |

---

## 6. Final novelty judgement

**We have a plausible research intersection, not a demonstrated original
contribution — and the intersection is narrower than when the plan was
drafted.**

The plan's honest conclusion stands, and the audit sharpens it:

1. **Every ingredient is established.** The plan said so; the audit
   confirms it with verified citations, including three papers from
   October 2026 that the plan did not know about. **The independent
   auditor additionally found five more the plan did not know about**
   (BONE, Altamirano et al., Bias Amplification in LM Evolution, Zhu &
   Griffiths' iterated in-context learning, and Prystawski et al.'s
   lossy-communication model) — **and caught a wrong arXiv identifier
   in my own BAM citation**, which I have corrected.
2. **The LLM-specific version of the idea is also established** —
   arXiv:2610.13008 posed exactly GAL 2.3's question on Qwen3-4B. The
   plan did not know this. **This is the single most important update
   from the audit.**
3. **What remains open is the joint decision policy**, across
   inheritance, under recurrence, with separate budgets. Narrow, real,
   and not yet attacked by any paper found.
4. **The plan's own risk assessment was correct and should be acted on.**
   The largest risk it named — that BAM plus dependency-aware inference
   would solve most of the problem — is now supported by an independent
   empirical result (arXiv:2606.22030) and by our own pre-flight.

**The most valuable thing this programme now has is a negative result
that cost 1.5 hours instead of 13.**

---

## 7. Gate status

| Gate | Requirement | Status |
|---|---|---|
| **1 — Mathematical consistency** | Define the evidence graph, generative process, posterior, memory constraints, action policy; verify copied evidence is not double-counted | **Outstanding.** The plan's §3 formalisation is a good start and should be completed before any implementation |
| **2 — Prior-art comparison** | Compare exact mechanisms against BAM, evidence-synthesis models, active learning, recurring-concept learning | **Substantially complete** (`GAL_PRIOR_ART_COMPARISON_V2.md`), now corroborated by **two independent delegated auditors** on separate search paths. **Outstanding:** Family 4 (budgeted verification/acquisition) was not systematically verified, and the cross-cutting multi-terminology sweep is incomplete because Google/Bing/DDG were anti-bot blocked. The audit's honest bottom line: *"no such paper surfaced in the searches I could run — not that none exists."* |
| **3 — Novelty decision** | Document the precise difference from the closest existing method; stop if none remains | **Complete.** The difference is: the joint allocation policy across inheritance under recurrence with separate budgets. That is narrow but real |
| **4 — Preregistered experiment** | Lock baselines, seed design, budgets, metrics, falsification criteria | **Outstanding.** The proposal's Experiment 01 is the right vehicle |
| **5 — Implementation authorisation** | Only after 1–4 | **Blocked** |
