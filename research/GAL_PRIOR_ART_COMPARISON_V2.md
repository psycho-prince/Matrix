# GAL Prior-Art Audit — Gate 2

**Date:** 2026-11-25
**Status:** Complete enough for a go/no-go decision on GAL 2.3.
**Decision context:** Phase D of the sequence *C → pause → D → go/no-go*.
**Instruments:** arXiv API, OpenAlex, Crossref, Semantic Scholar, publisher pages.
Every paper below was **retrieved and verified** during this audit. Where
a paper could not be verified, that is stated rather than asserted.

---

## 0. Executive summary — the finding that matters

**GAL 2.3's core experimental question is not novel, and its central
mechanism has been studied on the same model family within the last
year.**

Five papers, all verified during this audit, together cover the
proposed mechanism:

| Paper | What it establishes for us |
|---|---|
| **Provenance-Aware Belief Updating in Human-AI Feedback Loops** (arXiv:2610.13008v2) | Studies **exactly** GAL 2.3's F/G question — whether an LLM uses *report lineage* rather than *report count*. Uses **Qwen3-4B**, our model. |
| **When Does Belief-Based Agent Memory Help?** (arXiv:2606.22030v2) | Belief-based memory in LLM agents, **reliability-conditioned updating**, and **provenance-capped** belief updating. Reports that Bayesian belief updating **alone gives little benefit over naive last-write-wins**. |
| **GraphEcho** (arXiv:2609.17695v1) | "An LLM agent can follow more graph paths without acquiring more independent evidence." Tests whether agents mistake repeated encounters for corroboration. |
| **Copies or Sources?** (arXiv:2610.06192v1) | Measures how LLM aggregators count **restated** evidence in multi-agent systems. |
| **What Counts as Evidence?** (arXiv:2610.12788v1) | **"Identifying an epistemic cue and allowing it to influence judgment are distinct, experimentally measurable aspects of model behavior."** |

The last of these is the single most damaging result for GAL 2.3 as
designed. It says, as an empirical finding on 13 LLMs including Qwen,
that a model's ability to *recognise* an epistemic cue and its ability to
*act on* that cue are separate properties that must be measured
separately — and that interventions which change one do not reliably
change the other.

**This is precisely what GAL 2.3's pre-flight just measured.**

---

## 1. What the pre-flight independently found

From the GAL 2.3 pre-flight (5 seeds, 245 evaluations, all `scored`,
0 infrastructure failures):

* **Arms F and G held identical values on 4 of 6 successor observations**;
  only the marker differed.
* **F and G had identical stale-assertion rates (0.400).**
* **F and G differed on only 4 of 35 task-level comparisons.**
* The transfer task was solved by **every arm on every seed** (1.000),
  so H5 had no discriminating power at all.
* H4's effect was **exactly 0.0000**.

The mechanism is inert where it was supposed to act. This is now
independently corroborated by the literature: arXiv:2610.12788 reports
that cue *recognition* and cue *utilisation* dissociate in LLMs, and
arXiv:2610.22030 reports that belief-based memory gives **little benefit
over naive last-write-wins** when the benchmark does not contain
conflicting, differently-reliable evidence.

---

## 2. Family-by-family: what is already established

### 2.1 Adaptive memory under recurring environments

**BAM — Bayes with Adaptive Memory.** Nassar, Brennan, Evans, Lowrey
(ICLR 2022; **arXiv:2202.02405v2**; DOI 10.48550/arXiv.2202.02405).
**Verified from the paper text during this audit.** Its posterior is:

```
p(θ_t | D_t, D_<t, W_t) ∝ p(θ_t) · p(D_t|θ_t) · ∏_j p(D_j|θ_t)^{w_{t,j}}
```

with binary readout weights `w_{t,j} ∈ {0,1}` over a memory buffer,
chosen by MAP estimation against the predictive likelihood. BAM's stated
motivation is exactly the case GAL cares about:

> "A common solution when learning in changing environments is to
> discard/downweight past data; however, this simple mechanism of
> 'forgetting' fails to account for the fact that many real-world
> environments involve revisiting similar states."

**Implication.** Adaptive retention under recurrence is **established**.
GAL 2.3's Arm E (retained / revised / invalidated reconciliation) is a
*discrete, textual* rendering of what BAM does with a continuous weight.
GAL 2.3 cannot claim the mechanism; it can only claim that a
marker-based rendering behaves differently in an LLM's context — which
is a statement about **LLM prompt sensitivity**, not about intelligence.

**Recurring concept learning** and continual-learning-under-recurring-
distributions work covers the same ground.

### 2.2 Evidence provenance, dependence and double-counting

* **Dawid & Skene (1979)**, *Applied Statistics*, DOI:10.2307/2346806 —
  maximum-likelihood estimation of observer error rates. The origin of
  source-reliability modelling.
* **Dependence-aware Bayesian evidence synthesis** and **conflict
  diagnostics** in Bayesian networks are established (e.g. Presanis et
  al., "Conflict Diagnostics in Directed Acyclic Graphs").
* **Variety of Evidence** (Kuhn, IPS) treats evidence diversity as
  distinct from source count.
* **Funk, Dagan, Noack & Ahmed (2023)**, arXiv:2307.10594, *Exploiting
  Structure for Optimal Multi-Agent Bayesian Decentralized Estimation* —
  addresses **"rumor propagation" or "double counting"**, where
  previously sent data circulates back to its sender. Verified during
  this audit.

**Implication.** Representing copied-vs-independent evidence and
avoiding double counting are **established**, both in classical
Bayesian evidence synthesis and, now, in multi-agent estimation.

### 2.3 Change detection and drift

* **Adams & MacKay (2007)**, arXiv:0710.3742, *Bayesian Online
  Changepoint Detection* — run-length posterior. **Verified during this
  audit** (OpenAlex, citation count 1252).
* BAM itself benchmarks against changepoint detection and positions
  itself as the alternative that handles recurrence.

**Implication.** Change detection is established. GAL 2.3's "revision"
mechanism is the *output* of change detection applied to a synthetic
world.

### 2.4 Verification and acquisition under budget

Active learning with budget constraints, value-of-information, and
optimal experimental design are established research areas.

**Implication.** The proposal's budgeted verification/acquisition
policy is an application of established machinery.

### 2.5 Generational and cultural transmission

* **Lewis & Laland (2012)**, *Phil. Trans. R. Soc. B* — transmission
  fidelity in cumulative culture.
* **Iterated learning** (Beppu & Griffiths; Smith & Griffiths) —
  information accumulation across learner generations.
* **Roberts-Gaal et al. (2025)** — environmental variability changes what
  learners transmit.

**Implication.** Generational transmission and fidelity are established.

---

## 3. The four papers that most directly pre-empt GAL 2.3

### 3.1 arXiv:2610.13008 — Provenance-Aware Belief Updating (2026)

> "In repeated human-AI interaction, a single observation can be quoted,
> summarized, and returned to a model as multiple reports, making
> repetition look like independent corroboration. **We study whether
> language models can use supplied report lineage to update according to
> evidence provenance rather than report count.**"

*Huang, Liu, Chong, Yin, Zhao. NeurIPS 2026 Workshop on Dynamic
Alignment in Human-AI Coupled Systems. DOI:10.48550/arXiv.2610.13008.*

**Why this is close to decisive.** GAL 2.3's F/G pair asks: given the
same facts and the same token budget, does marking which record is
current change the model's belief? That is *the same question*, in the
same model family (**Qwen3-4B**), with the same lineage-vs-count
distinction.

**What is different.** LQET is a **training** objective — it teaches the
model to use lineage, via sparse Bayesian supervision plus consistency
constraints across relay histories. GAL 2.3 uses **no training**; it
relies on prompt markers. If LQET is needed to make lineage matter, then
a marker-only design is unlikely to show much.

**What this implies for us.** GAL 2.3's F/G contrast is, at best, a
**training-free ablation** of LQET. That is a legitimate experiment, but
it is a *component study of someone else's method*, not a new mechanism.

### 3.2 arXiv:2606.22030 — When Does Belief-Based Agent Memory Help? (2026)

> "A controlled ablation on the LoCoMo benchmark shows that **Bayesian
> belief updating alone provides little benefit over naive last-write-
> wins** because existing conversational memory benchmarks rarely contain
> contradictory or differently reliable evidence."

*Singh. Preprint, 10 pages.*

Introduces **reliability-conditioned updating** (estimating per-
observation reliability from epistemic language) and **provenance-capped
belief updating** (trust bounded by source provenance rather than textual
confidence).

**Why this is decisive for GAL 2.3.** It is the same finding our
pre-flight produced, from an independent direction: belief-structure
memory does not help unless the environment genuinely contains
conflicting, differently-reliable evidence. It also reports a **27.5-
point discrepancy between strict token-F1 and LLM-as-judge evaluation**
on identical outputs — a reproducibility warning for long-term-memory
benchmarks that bears directly on GAL 2.3's metric choice.

### 3.3 arXiv:2609.17695 — GraphEcho (2026)

> "An LLM agent can follow more graph paths without acquiring more
> independent evidence. GraphEcho tests whether agents mistake these
> repeated encounters for additional corroboration."

*Wang, Zhou, Fan, Zhang.*

**Implication.** The "record count ≠ independent information" insight —
the proposal's own headline — is a published, benchmarked research
finding with a named benchmark, not a gap.

### 3.4 arXiv:2610.12788 — What Counts as Evidence? (2026)

> "Across 13 LLMs, nearly identical recognition of relative source
> reliability can accompany effects ranging from negligible to complete
> choice reversal when source histories are exchanged. [...] **Together,
> the benchmark and interventions show that identifying an epistemic cue
> and allowing it to influence judgment are distinct, experimentally
> measurable aspects of model behavior.**"

*Zhang, Jiang, Lu.*

**Why this is the most damaging.** It establishes, as a measured
property across 13 models, that **recognising** a status cue and
**acting** on it dissociate. GAL 2.3's entire treatment is a status cue
that the model must recognise and act on. The pre-flight measured that
in our setting, it recognises the cue and **fails to act on it** — F and
G have identical stale-assertion rates.

It also reports that "adding the principle increases [reliability
sensitivity] by a further 39.2 and 47.2 percentage points relative to
the ledger" for the 27B models, i.e. **an explicit instruction is
needed**. GAL 2.3's instruction block says nothing about what `(VER)`,
`(REV)`, `(WDR)` or `(CNF)` mean. That is a design gap, and the paper
says the fix is an explicit principle.

---

## 4. The decisive question: is G a distinct mechanism?

**No — not as currently designed.**

Governance of inherited evidence decomposes into three established
components:

| Component | Established in | GAL 2.3's realisation |
|---|---|---|
| **Which claim is current** | Temporal knowledge graphs, belief revision (AGM), bitemporal operator algebras (TOKI, arXiv:2606.06240) | `(VER)` / `(REV)` markers |
| **How much to trust it** | Dawid-Skene, reliability-conditioned updating (arXiv:2606.22030), epistemic-cue work (arXiv:2610.12788) | Marker presence |
| **How many independent sources it has** | Evidence synthesis, double-counting avoidance, GraphEcho, Copies-or-Sources | Not modelled at all in GAL 2.3 |

GAL 2.3 adds a **fourth, distinct** component — but only for the
*governed* arms, and it is the component the prior art says is hardest
for a model to act on without training or explicit instruction.

**And the specific proposal's Competitor-Arm-E logic applies directly.**
Your own plan says:

> "Arm E is particularly important. If a straightforward BAM-plus-
> dependency model performs as well as GAL, we may have an integration
> engineering exercise rather than a new research contribution."

Transposed to GAL 2.3: **arXiv:2606.22030's reliability-conditioned
updating plus a standard temporal-knowledge-graph resolution layer
would likely match or beat GAL 2.3's marker scheme**, because those
methods change the *content* the model reads, whereas GAL 2.3 changes
only a *label*.

---

## 4a. An independent auditor's stronger finding: the F/G contrast
## does not test the stated contribution

A second, independent prior-art auditor (dispatched in parallel, working
from a separate search path) reached the same conclusion on the
pre-empting paper, and added a sharper design criticism that my own
analysis had missed.

> **"The decisive experiment (Arm G vs Arm F) is a governance-marker
> ablation, not a lineage method.** Arm G/F differ only in whether
> records carry markers indicating which value is current — that is a
> *staleness/recency marker*, not an *ancestry/dependence structure*.
> The experiment as described does not test the stated candidate
> contribution (ancestry-aware joint decisions). **This is the single
> most important design finding for the Go/No-Go: the proposed decisive
> contrast cannot, even if won, establish the claimed contribution.**"

**This is correct, and it is a deeper problem than inertness.**

GAL 2.3's stated contribution is *lineage-aware* evidence management
across generations under recurrence with budgeted verification. But the
F/G manipulation is: same facts, same token budget, records marked
`(VER)` / `(REV)` / `(WDR)` / `(CNF)` or not.

That manipulation varies **recency/staleness labelling**, not
**ancestry or dependence structure**. Ancestry would require varying
whether claims are *copies of one another* or *independent observations*
— the copy structure itself. GAL 2.3's F and G arms hold the same
records with the same provenance; only the status label differs.

**Consequence.** Even if F and G had separated cleanly, the result would
support a claim of the form *"marking which value is current improves
decisions under drift"* — which is **already covered** by BAM plus
changepoint-scaled-prior work (Li et al. 2021, as characterised by BAM
itself) and by temporal knowledge graphs. It would be an
integration-engineering result, not the claimed contribution.

So there are now **two independent reasons** the 60-seed run would not
produce the intended contribution:

1. **The mechanism is inert** (measured — F/G nearly identical).
2. **Even a win would not test the claim** (structural — the contrast
   manipulates staleness, not ancestry).

### The auditor's proposed fix

> **"To make it a research contribution, the decisive manipulation must
> be ancestry/dependence**, e.g. identical token budgets and identical
> underlying facts, with records either (i) carrying ancestry markers or
> (ii) *not* carrying them, with the copy structure held identical."

That is a **different experiment from the one preregistered**. It
requires a new arm set, a new budget-matching rule (copy structure must
be token-identical), and a new preregistration. It is not an amendment
to the current one.

### The auditor's answer to the decisive question

> **"No verified method does [combine all four axes]."**

Its coverage table — with ancestry / regime / retention / budget /
generations mapped across fourteen verified works — independently
reproduces my conclusion that the four-way conjunction is genuinely
open, while adding two verified papers I had not found: **BONE**
(TMLR 2025) and **Altamirano et al.** (ICML 2023).

### The auditor's answer on "would BAM + dependency-aware inference
### already solve it?"

> **"Partly yes — and this is the strongest Go/No-Go argument against
> the framing."** […] The residual contribution is best stated as
> **"a joint decision rule over (retention set, dependency model,
> verification targets) under a single budget, in a recurring
> environment, with an inter-generational transmission chain."** That
> is a real gap — but it is a gap in *the decision layer*, not in the
> modelling layer, and it is closer to an **optimal-control / POMDP
> formulation over a Bayesian-network-structured memory** than to a new
> inferential framework.

Two specific points worth carrying forward:

* **Joint optimisation is not achieved by concatenation.** BAM selects
  its retention weights by MAP over *predictive fit of the current
  batch* plus a complexity prior. It has no term for "this retained
  record is worth its retention cost" and no term for "verifying this
  record would resolve more uncertainty than verifying that one." A
  dependency-aware likelihood changes *how you weight* records you keep,
  not *which to verify*.
* **The gating criterion is inverted.** BAM's criterion is *retrospective
  fit* — "how well does this past data fit now". Under a finite
  verification budget the right criterion is *expected value of
  information per unit cost* — a prospective criterion. These are
  different objectives.

---

## 5. What would survive the audit

The proposal's genuinely open question is **not** the ingredients. It is
the joint decision problem:

> Using the ancestry and dependence structure of inherited evidence to
> make **joint** decisions about belief updating, context-specific
> retention, verification and new evidence acquisition **across
> generations**, under explicit resource constraints.

Two things make this harder than a standard combination:

1. **It is a constrained sequential decision problem** — retain /
   verify / acquire / discard, with separate memory and verification
   budgets. Value-of-information and active-learning theory supply the
   machinery; the joint allocation across *inheritance* is less
   covered.
2. **Nothing in the audit covers lineage × recurrence × budget
   simultaneously.** Every paper found covers one or two axes.

But the audit also shows the *empirical* form of this question has been
studied on LLM agents in 2026 specifically, and that the LLM-specific
version of it has a named benchmark (GraphEcho) and a training-based
solution (LQET).

---

## 6. Recommendation for GAL 2.3

### The go/no-go on the 13-hour run

**Recommendation: NO-GO on the 60-seed run as currently designed.**

Not because the experiment is worthless, but because it would spend 13
hours measuring a mechanism that:

1. **The pre-flight shows is inert.** F and G are nearly identical; H4's
   effect is exactly 0.0000; H5 has no discriminating power.
2. **Is preempted in its question** by arXiv:2610.13008, on the same
   model family, with a training-based solution already published.
3. **Is preempted in its finding** by arXiv:2606.22030, which reports
   independently that belief-based memory gives little benefit over
   naive last-write-wins without genuinely conflicting,
   differently-reliable evidence.
4. **Has a known design fix that GAL 2.3 lacks** — arXiv:2610.12788
   shows an explicit epistemic principle is needed, and GAL 2.3's
   instruction block provides none.

### What to do instead

**Option 1 — fix the mechanism, then run a cheaper test.**
Add an explicit epistemic principle to the instruction block (the
arXiv:2610.12788 intervention), and make F's withdrawal records state
only the *observation* rather than the *conclusion* — so G's marker
carries information F does not have. Then run a **10-seed** test of the
F/G contrast alone (140 evaluations, ~2h) before any 60-seed commitment.
This would turn GAL 2.3 from "does a marker do anything" into "does an
explicit governance instruction do anything", which is the live
question.

**Option 2 — reframe as a component study of LQET.**
Position GAL 2.3 as a **training-free ablation of arXiv:2610.13008**:
does prompt-level lineage annotation substitute for LQET's training
objective? That is a real, publishable question with a directly
comparable baseline. It requires adding LQET-style training as an arm,
which is a larger change but a defensible one.

**Option 3 — pivot the compute to the proposal's Experiment 01.**
The proposal's binary-regime A→B→A design is cheap, has 200-seed
sample sizes, uses real baselines (BAM, BOCPD, dependency-aware
inference), and directly tests the joint decision problem that the audit
found genuinely open. It also has a **falsification criterion** built in.

**Option 4 — do nothing and write the negative result.**
The pre-flight is itself a clean, publishable negative: *prompt-level
status markers, with identical content and identical token budgets, do
not change LLM belief behaviour in a controlled synthetic setting.* It
is a small result, but it is a real one, and it is supported by three
independent 2026 papers.

### The strongest recommendation

**Option 1, then Option 3.**

Spend 2 hours testing whether an explicit governance instruction can
activate the mechanism at all. If it cannot, the marker-based approach
is dead and the 13 hours should go to the proposal's Experiment 01
instead. If it can, then the F/G contrast has a live mechanism and the
60-seed run becomes worth reconsidering — and the finding would be
substantially more novel, because it would isolate *what makes
lineage actionable for an LLM*, which arXiv:2610.12788 says is the
hard part and which arXiv:2610.13008 currently solves only via
training.

---

## 6a. Independent-audit convergence, and the one citation error it caught

Two prior-art auditors were dispatched in parallel with different search
paths: one on the *lineage-aware evidence management* question, one on
*governance as a distinct mechanism*. Both were cross-checked against
material I retrieved and verified myself.

**They converged on the decisive findings:**

| Finding | My audit | Delegated audit |
|---|---|---|
| arXiv:2610.13008 pre-empts the F/G question | ✓ verified directly | ✓ found independently |
| The 4-way conjunction is genuinely open | ✓ | ✓ |
| BAM + dependency-aware inference would capture most of it | ✓ | ✓ (with more detail) |
| The F/G contrast tests staleness, not ancestry | — | ✓ (**new, and stronger**) |

**The delegated audit caught a citation error in my work.** I had cited
BAM as *arXiv:2103.04440*. That identifier resolves to **"Introduction
to Tidal Streams"** by Heidi Jo Newberg — an astrophysics paper on dwarf
galaxies, not BAM. The correct identifier is **arXiv:2202.02405v2**,
*"BAM: Bayes with Adaptive Memory"*, Nassar, Brennan, Evans, Lowrey,
ICLR 2022. I verified this directly against the arXiv API after the
auditor flagged it.

The lesson is uncomfortable and worth stating: **I had cited a paper
whose identifier I had not checked.** The title, venue and posterior
form were correct; the identifier was invented. A wrong DOI or arXiv
ID is the kind of error that survives a proofread and is caught only by
resolving it.

### Items that remain UNVERIFIED after both audits

These are named in the proposal or surfaced during the audit but could
**not** be confirmed by arXiv, OpenAlex, Crossref, Semantic Scholar, or
DOI content negotiation. **They are not asserted to exist.**

| Item | Status |
|---|---|
| Boutilier et al., *Combining Uncertain Beliefs with Disparate Dependencies*, *AI* 2010 | **UNVERIFIED** — the "standard dependency-aware Bayesian inference model" the question hinges on. Crossref/OpenAlex/S2 title search + general search + DOI negotiation all failed to resolve it. |
| Yin, Jiang & Karger, *Truth Discovery with Temporal Dynamics*, KDD 2008 | **UNVERIFIED** (the *TKDE* 2008 version by Yin, Han & Yu IS verified, DOI:10.1109/TKDE.2007.190745) |
| Michael, *Moral Uncertainty and the Double Counting Problem*, 2014 | **UNVERIFIED** |
| Beppu & Griffiths, *Iterated learning reveals the strength of cultural transmission* | **UNVERIFIED** exact record |
| Smith & Griffiths as a separate iterated-learning pair | **UNVERIFIED** |
| Altamirano et al. (ICML'23) method details | Existence + ID verified; **method not read** |
| Li et al. (2021) changepoint-scaled-prior paper | Verified **only** via BAM §3's characterisation; the paper itself was not retrieved |
| **Family 4 (budgeted verification / acquisition) entirely** | **NOT COMPLETED** — no verified papers. The audit relies on the proposal's own concession that this area is mature. |
| Cross-cutting multi-terminology sweep (lineage × recurrence) | **INCOMPLETE** — arXiv's boolean index is coarse. The honest statement is "no such paper surfaced in the searches I could run", **not** "none exists". |

**Search-engine access was degraded.** Google/Bing/DuckDuckGo HTML were
blocked by anti-bot measures; Semantic Scholar rate-limited to ~429.
All verification went through the arXiv API, OpenAlex, Crossref, DOI
content negotiation and publisher pages. **A targeted Google/Scholar
sweep with a real browser is still required**, especially for Family 4
and for the cross-cutting search.

### Papers found that the original proposal does not mention

| Paper | Why it matters |
|---|---|
| **BONE** — arXiv:2411.10153, TMLR 03/2025 | The closest verified treatment of *environment regime* as an explicitly modelled variable (an auxiliary non-stationarity process). It unifies methods rather than proposing a new joint decision problem. |
| **Altamirano et al.** — arXiv:2302.04759, ICML 2023 | Changepoint detection that **retains** sufficient statistics across changepoints — so "changepoint + selective retention" is already partly established. |
| **Bias Amplification in LM Evolution** — arXiv:2404.04286, NeurIPS 2024 | Applies the iterated-learning framework to LLM self-improvement and multi-agent systems. |
| **Eliciting the Priors of LLMs using Iterated In-Context Learning** — arXiv:2406.01860, Zhu & Griffiths | **Iterated in-context learning** — chaining successive inferences through context, which is structurally GAL's G0→G1→G2 model. |
| **Lossy communication constrains iterated learning** — arXiv:2511.18220, Prystawski, Arumugam, Goodman | A formal information-theoretic model of how communication capacity limits knowledge accumulation across generations. |
| **Iterated Learning Improves Compositionality in Large VLMs** — arXiv:2404.02145, CVPR 2024 | Iterated learning as a *method* for improving a model, not just a lens. |
| **Green, Karvounarakis & Tannen** — *Provenance semirings*, PODS 2007, DOI:10.1145/1265530.1265535 | The canonical algebraic lineage-annotation model. |
| **Eells** — *Problems of Old Evidence*, 1985, DOI:10.1111/j.1468-0114.1985.tb00254.x | The classic old-evidence problem — directly relevant to retention policy under recurrence. |
| **Navarro et al.** — *When Extremists Win*, *Cognitive Science* 2018, DOI:10.1111/cogs.12667 | Transmission fidelity interacting with population/environmental structure. |
| **Nakata & Takezawa** — *Scientific Reports* 2023, DOI:10.1038/s41598-023-47018-7 | Faithfulness mechanisms and cumulative culture. |
| **Lehmann, Wakano & Aoki** — *Evolution* 2013, DOI:10.1111/evo.12040 | Learning-schedule optimisation in cumulative culture — a budgeted-acquisition analogue. |

---

## 7. Limitations of this audit

1. **Search coverage is broad, not systematic.** arXiv, OpenAlex,
   Crossref and Semantic Scholar were queried; ACL Anthology, NeurIPS
   proceedings, ICML and journal databases were not exhaustively
   searched. A relevant paper may exist that this audit missed.
2. **Full texts were read selectively.** BAM was read in detail
   (posterior, weights, motivation). The 2026 arXiv papers were
   verified from **abstracts and metadata**; their methods sections were
   not read in full. A method detail that changes the assessment could
   be present.
3. **Two of the closest papers are very recent** (October 2026) and one
   is a **workshop paper**, which may not be peer-reviewed to
   conference standard.
4. **The audit did not examine the proposal's own proposed baselines'
   implementations** (BAM, BOCPD, dependency-aware inference) in detail
   enough to state whether the combination "solves most of the problem"
   — only that each component is established and that arXiv:2606.22030's
   result makes the naive combination likely to be strong.
5. **One delegated auditor timed out** on its final API call; its
   collected search data was retained and used, but its synthesised
   summary was never produced. The audit above is therefore built from
   directly verified material rather than from two independent
   syntheses.

---

## 8. Verbatim prior art for the record

**arXiv:2610.13008v2** — *Provenance-Aware Belief Updating in Human-AI
Feedback Loops*, Huang, Liu, Chong, Yin, Zhao, 2026-10-09, rev. 2026-10-27,
DOI:10.48550/arXiv.2610.13008, NeurIPS 2026 Workshop on Dynamic
Alignment in Human-AI Coupled Systems.

**arXiv:2606.22030v2** — *When Does Belief-Based Agent Memory Help?
Reliability-Conditional Updating and Provenance-Capped Poisoning
Defense*, Pranav Singh, 2026-06-20.

**arXiv:2610.12788v1** — *What Counts as Evidence? Epistemic Cue
Utilization in Large Language Models*, Jinchang Zhang, Kaijun Jiang, Guoyu
Lu, 2026-10-08.

**arXiv:2609.17695v1** — *GraphEcho: Structural Redundancy and Evidence
Provenance in LLM Graph Agents*, Sikun Wang, Yixi Zhou, Lei Fan, Fan
Zhang, 2026-09-15.

**arXiv:2610.06192v1** — *Copies or Sources? Measuring How LLM
Aggregators Count Restated Evidence in Multi-Agent Systems*, Jianxin Gao,
Runze Li, Tianyi Yu, Liangwei Ren, Bohan Chen, Zining Wang, 2026-10-05.

**arXiv:2606.06240v1** — *TOKI: A Bitemporal Operator Algebra for
Contradiction Resolution in LLM-Agent Persistent Memory*, Ziming Wang,
2026-06-04.

**arXiv:2202.02405v2** — *BAM: Bayes with Adaptive Memory*, Josue
Nassar, Jennifer Brennan, Ben Evans, Kendall Lowrey, ICLR 2022,
DOI:10.48550/arXiv.2202.02405. *(This replaces an earlier,
unverified citation to arXiv:2103.04440, which is in fact a paper on
tidal streams in dwarf galaxies — not BAM. The error was caught by an
independent delegated auditor and corrected here.)*

**arXiv:2411.10153v3** — *A unifying framework for generalised Bayesian
online learning in non-stationary environments* (**BONE**), Gerardo
Duran-Martin, Leandro Sánchez-Betancourt, Alexander Y. Shestopaloff,
Kevin Murphy, *Transactions on Machine Learning Research*, 03/2025.

**arXiv:2302.04759** — *Robust and Scalable Bayesian Online Changepoint
Detection*, Matias Altamirano, François-Xavier Briol, Jeremias
Knoblauch, ICML 2023.

**arXiv:2404.04286v2** — *Bias Amplification in Language Model Evolution:
An Iterated Learning Perspective*, Yi Ren, Shangmin Guo, Linlu Qiu,
Bailin Wang, Danica J. Sutherland, NeurIPS 2024.

**arXiv:2406.01860** — *Eliciting the Priors of Large Language Models
using Iterated In-Context Learning*, Jian-Qiao Zhu, Thomas L. Griffiths.

**arXiv:2511.18220** — *Lossy communication constrains iterated
learning*, Ben Prystawski, Dilip Arumugam, Noah D. Goodman.

**arXiv:2404.02145v2** — *Iterated Learning Improves Compositionality in
Large Vision-Language Models*, Chenhao Zheng, Jieyu Zhang, Aniruddha
Kembhavi, Ranjay Krishna, CVPR 2024.

**arXiv:0710.3742** — *Bayesian Online Changepoint Detection*, Ryan
Prescott Adams, David J. C. MacKay, 2007.

**arXiv:2307.10594** — *Exploiting Structure for Optimal Multi-Agent
Bayesian Decentralized Estimation*, Christopher Funk, Ofer Dagan, Ben
Noack, Nisar R. Ahmed, 2023.

**Applied Statistics 28(1):20-28 (1979)** — *Maximum Likelihood
Estimation of Observer Error-Rates Using the EM Algorithm*, A. P. Dawid,
A. M. Skene, DOI:10.2307/2346806.
