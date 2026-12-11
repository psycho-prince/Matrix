# GAL 2.3 — Lineage Claim Reassessment

**Date:** 2026-11-25
**Status:** Consolidated reassessment. Supersedes the framing of
`PROPOSED_GAL_23_PREREGISTRATION.md` for the decisive contrast.
**Decision:** **NO-GO on the 60-seed confirmatory run as preregistered.**
**Superseded by this document:** the claim that GAL 2.3's F/G contrast
tests the programme's stated contribution.
**Artefacts:** `research/GAL_PRIOR_ART_COMPARISON_V2.md`,
`research/GAL_NOVELTY_ASSESSMENT_V1.md`,
`research/GAL_23_GO_NO_GO_DECISION.md`,
`gal_qwen/experiments/v4_corrected/gal23/reports/PREFLIGHT_5_SEED_REPORT.md`.

---

## 1. The five independent reasons for the no-go

Each reason is sufficient on its own. Reason 5 is the only one that
would survive even if every implementation defect were fixed.

### Reason 1 — The treatment is inert (measured)

The GAL 2.3 pre-flight (5 seeds, 245 evaluations, all `scored`, 0
infrastructure failures, 0 retries) found F and G nearly identical:

| Quantity | Value |
|---|---|
| Successor observations where F and G hold **identical values** | **4 of 6** |
| F vs G stale-assertion rate | **0.400 vs 0.400** |
| F vs G task-level outcome disagreements | **4 of 35** |
| H3 effect (G − F, primary outcome) | **+0.0667** |
| H4 effect (G − F, stale-assertion) | **exactly 0.0000** |
| H5 effect (G − F, transfer) | **exactly 0.0000** — both arms 1.000 on every seed, so the metric has **no discriminating power** |

Two independent causes, neither fixed:
* **Design** — F's ungoverned records still carry the value text
  `UNKNOWN (withdrawn)`, which *is* the governance conclusion. The
  `(WDR)` marker labels a record whose content already gives the answer.
* **Model** — the instruction block never explains what `(VER)`,
  `(REV)`, `(WDR)` or `(CNF)` mean.

### Reason 2 — The question is preempted, on our model

**arXiv:2610.13008v2**, *Provenance-Aware Belief Updating in Human-AI
Feedback Loops* (Huang, Liu, Chong, Yin, Zhao; NeurIPS 2026 Workshop on
Dynamic Alignment in Human-AI Coupled Systems). Verified directly via
the arXiv API.

> "We study whether **language models can use supplied report lineage to
> update according to evidence provenance rather than report count**."

Same question. **Qwen3-4B** — our model. Their solution (LQET) is a
**training** objective; ours is a prompt marker. If lineage requires
training to become actionable, a marker-only design has little to show.

### Reason 3 — The finding is preempted, independently

**arXiv:2606.22030v2**, *When Does Belief-Based Agent Memory Help?*
(Singh):

> "Bayesian belief updating alone provides **little benefit over naive
> last-write-wins** because existing conversational memory benchmarks
> rarely contain contradictory or differently reliable evidence."

This is the same result our pre-flight produced, from an independent
direction, on a different benchmark. The same paper reports a
**27.5-point metric discrepancy** (strict token-F1 vs LLM-as-judge) —
a reproducibility warning bearing directly on GAL 2.3's metric choice.

### Reason 4 — The known fix is absent, and the literature names it

**arXiv:2610.12788v1**, *What Counts as Evidence?* (Zhang, Jiang, Lu),
across 13 LLMs:

> "**identifying an epistemic cue and allowing it to influence judgment
> are distinct, experimentally measurable aspects of model behavior**"

and, on intervention:

> "adding the principle increases [reliability sensitivity] by a further
> **39.2 and 47.2 percentage points** relative to the ledger"

**GAL 2.3's instruction block never explains what its markers mean.** The
literature says that is precisely why a cue is not acted upon. This is a
known, cheap fix that GAL 2.3 does not apply — and applying it would
change the experiment into a different, more useful one.

### Reason 5 — The contrast does not test the stated contribution

This reason was found by an **independent delegated auditor** and is
**structural**: it applies even if the mechanism worked perfectly.

> "**The decisive experiment (Arm G vs Arm F) is a governance-marker
> ablation, not a lineage method.** Arm G/F differ only in whether
> records carry markers indicating which value is current — that is a
> *staleness/recency marker*, not an *ancestry/dependence structure*.
> The experiment as described does not test the stated candidate
> contribution (ancestry-aware joint decisions). **This is the single
> most important design finding for the Go/No-Go: the proposed decisive
> contrast cannot, even if won, establish the claimed contribution.**"

GAL 2.3's stated contribution is **lineage-aware** evidence management
across generations under recurrence with budgeted verification. But the
F/G manipulation is: same facts, same token budget, records marked
`(VER)` / `(REV)` / `(WDR)` / `(CNF)` or not.

That manipulation varies **recency/staleness labelling**, not
**ancestry or dependence structure**. Ancestry would require varying
whether claims are *copies of one another* or *independent observations*
— the copy structure itself. GAL 2.3's F and G arms hold the same
records with the same provenance; only the status label differs.

**Consequence.** Even if F and G separated cleanly, the result would
support *"marking which value is current improves decisions under
drift"* — already covered by BAM plus changepoint-scaled-prior work (Li
et al. 2021, as characterised by BAM itself) and by temporal knowledge
graphs. It would be an integration-engineering result.

**This is not a bug. It cannot be fixed by an amendment.** It requires a
different manipulation — see §6.

---

## 2. The corrected BAM citation, with the original error recorded

### The error

The prior-art comparison originally cited BAM as:

> ~~BAM — Bayesian Adaptive Memory. Nassar, Modayil, Abdul-Majid,
> Latham, Dail, *et al.* (NeurIPS 2021; arXiv:2103.04440).~~

**arXiv:2103.04440 resolves to *"Introduction to Tidal Streams"* by
Heidi Jo Newberg — an astrophysics paper on dwarf galaxies, not BAM.**
Verified directly against the arXiv API after an independent delegated
auditor flagged it.

The title, venue and posterior form in my document were correct; **the
identifier was invented.** A wrong arXiv ID survives a proofread and is
caught only by resolving it. This is recorded rather than silently
corrected, because the failure mode — asserting a plausible identifier
without resolving it — is the generalisable lesson.

### The corrected citation

**Nassar, J., Brennan, J., Evans, B., & Lowrey, K. (2022). *BAM: Bayes
with Adaptive Memory.* International Conference on Learning
Representations (ICLR) 2022. arXiv:2202.02405v2.
DOI:10.48550/arXiv.2202.02405.**

Verified by resolving the identifier against the arXiv API, which
returns:

> Title: *BAM: Bayes with Adaptive Memory*
> Authors: Josue Nassar, Jennifer Brennan, Ben Evans, Kendall Lowrey
> Submitted: 2022-02-04
> Comment: *International Conference on Learning Representations (ICLR),
> 2022*

### The posterior form (verified verbatim from the paper text)

```
p(θ_t | D_t, D_<t, W_t) ∝ p(θ_t) · p(D_t|θ_t) · ∏_{j=1}^{t-1} p(D_j|θ_t)^{w_{t,j}}
```

with `w_{t,j} ∈ {0,1}` over a memory buffer of previous observations,
chosen by MAP estimation against the predictive likelihood. BAM's stated
motivation is exactly GAL's case:

> "A common solution when learning in changing environments is to
> discard/downweight past data; however, this simple mechanism of
> 'forgetting' fails to account for the fact that many real-world
> environments involve **revisiting similar states**."

### Two papers the original citation section also missed

| Paper | Why it matters |
|---|---|
| **BONE** — arXiv:2411.10153v3, *Transactions on Machine Learning Research* 03/2025, Duran-Martin, Sánchez-Betancourt, Shestopaloff, Murphy | The closest verified treatment of *environment regime* as an explicitly modelled variable (an auxiliary non-stationarity process). It **unifies** methods rather than proposing a new joint decision problem. |
| **Altamirano, Briol & Knoblauch** — arXiv:2302.04759, ICML 2023, *Robust and Scalable Bayesian Online Changepoint Detection* | Changepoint detection that **retains** sufficient statistics across changepoints — so "changepoint + selective retention" is already partly established. |

---

## 3. The provenance-aware LLM paper as a direct competitor

### Full verified record

**Huang, T., Liu, E., Chong, J., Yin, E., & Zhao, W. (2026). *Provenance-Aware
Belief Updating in Human-AI Feedback Loops.* arXiv:2610.13008v2.
DOI:10.48550/arXiv.2610.13008. Accepted Oral at the NeurIPS 2026
Workshop on Dynamic Alignment in Human-AI Coupled Systems.
Submitted 2026-10-09; revised 2026-10-27.**

Retrieved and read from the arXiv API and abstract page during this
reassessment.

### Why it is a direct competitor, not adjacent prior art

| Dimension | arXiv:2610.13008 | GAL 2.3 as preregistered |
|---|---|---|
| **Core question** | "whether language models can use supplied report lineage to update according to evidence provenance **rather than report count**" | H3: whether governance produces benefit **independent of information quantity** |
| **Model** | **Qwen3-4B** | Qwen3-4B (`qwen3:4b-gal`) |
| **Information control** | Report **count** vs **lineage** | F/G **token-budget** matched, same facts |
| **Mechanism** | **LQET** — a relational **training** objective (sparse Bayesian supervision + consistency constraints across relay histories) | **Prompt markers only** — no training |
| **Setting** | Repeated human-AI interaction; relayed reports re-entering context | Synthetic world; generation-0 → generation-1 inheritance |
| **Outcomes** | New-evidence update RMSE −41–44%; log-odds drift after 8 relay steps −89–91%; 3 paired training seeds per backbone | Primary accuracy; stale-assertion rate; transfer accuracy |
| **Absent from it** | Environmental regime; retention policy; **verification budget**; generational transmission chain | Training-based lineage grounding |

### The precise relationship

**GAL 2.3's F/G pair is a *training-free ablation* of LQET.** That is a
legitimate experiment — but it is a component study of someone else's
method, not a new mechanism. And the ablation's direction is informative
either way:

* If prompt-level lineage annotation **does** work, GAL 2.3 has found a
  cheaper substitute for LQET's training — a genuinely useful result
  that should be framed as such, and explicitly compared against
  arXiv:2610.13008.
* If it **does not** work, GAL 2.3 has established that lineage must be
  *trained* to be actionable, which is a real finding that sharpens
  arXiv:2610.13008's contribution.

**Either way the paper must cite and differentiate from
arXiv:2610.13008 explicitly.** Its own limitations — no regime, no
budget, no retention — are GAL 2.3's opening, but only if the framing
does not claim the lineage-aware-belief-update idea itself.

### The three 2026 papers that jointly settle the question

| Paper | Finding | Bearing on GAL 2.3 |
|---|---|---|
| **arXiv:2610.13008** | Lineage-grounded belief updating requires **training** (LQET) | Our marker-only design has no training |
| **arXiv:2606.22030** | Belief-based memory gives **little benefit over last-write-wins** without genuinely conflicting, differently-reliable evidence | Our world must contain such conflicts, or the contrast is inert |
| **arXiv:2610.12788** | Cue **recognition** and cue **utilisation** dissociate; an explicit principle is required (+39.2/+47.2 points at 27B) | Our instruction block explains no marker semantics |
| **arXiv:2609.17695** | "an LLM agent can follow more graph paths without acquiring more independent evidence" | Our headline insight is a published, benchmarked finding |

**A reviewer who knows these four papers will read GAL 2.3 as a
synthetic re-test of a published question.** The framing must change.

---

## 4. The unresolved Boutilier reference — explicitly marked UNRESOLVED

### Status: **UNRESOLVED — NOT VERIFIED. NOT ASSERTED TO EXIST.**

> **Boutilier, J., Wu, H., & Zhang, W. *Combining Uncertain Beliefs with
> Disparate Dependencies.* Artificial Intelligence, 2010.**

This is the canonical dependency-aware Bayesian evidence-combination
paper, and it is **the paper the central question hinges on**: the
programme's "standard dependency-aware Bayesian inference model"
baseline. The entire "would BAM + dependency-aware inference already
solve it?" analysis depends on its contents.

### Verification attempts, all failed

| Method | Outcome |
|---|---|
| Crossref bibliographic search | **Failed** to resolve the title |
| OpenAlex `title.search:` filter | **No results** (requires all tokens to match) |
| OpenAlex general `search=` | **No matching work surfaced** in the top results |
| Semantic Scholar title search | **Rate-limited** (~HTTP 429) |
| DOI content negotiation | **Failed** |
| DuckDuckGo / Bing / Google HTML | **Blocked by anti-bot measures** |

### Why it matters and what is *not* being claimed

**Nothing in this document asserts that this paper exists, or what it
contains.** It is recorded as an **open verification obligation**.

The consequences are stated plainly:

1. The "BAM + dependency-aware inference" baseline analysis in §5 is
   therefore **provisional**. If the paper does not exist in the form
   remembered, the baseline is something else and the residual-gap
   argument must be redone.
2. The claim that "the four-way conjunction is genuinely open" rests on
   the **absence** of a verified paper — and absence of evidence from
   degraded searches is **not** evidence of absence. The honest
   statement, and the one this document makes, is:

> *"No such paper surfaced in the searches I could run — not that none exists."*

### The four other items that remain unresolved after two independent audits

| Item | Status |
|---|---|
| Yin, Jiang & Karger, *Truth Discovery with Temporal Dynamics*, KDD 2008 | **UNRESOLVED** (the *TKDE* 2008 version by Yin, Han & Yu IS verified, DOI:10.1109/TKDE.2007.190745) |
| Michael, *Moral Uncertainty and the Double Counting Problem*, 2014 | **UNRESOLVED** — canonical double-counting prior art |
| Beppu & Griffiths, *Iterated learning reveals the strength of cultural transmission* | **UNRESOLVED** exact record |
| Smith & Griffiths as a separate iterated-learning pair | **UNRESOLVED** |
| Altamirano et al. (ICML'23) method details | Existence + ID verified; **method not read** |
| Li et al. (2021) changepoint-scaled-prior paper | Verified **only** via BAM §3's characterisation; **the paper itself was not retrieved** |
| **Family 4 (budgeted verification / acquisition) entirely** | **NOT COMPLETED** — no verified papers. The audit relies on the programme's own concession that this area is mature. |
| Cross-cutting sweep (lineage × recurrence) | **INCOMPLETE** — arXiv's boolean index is coarse, and the strongest search path was unavailable |

### The obligation this creates

**A targeted Google/Scholar sweep with a real browser is required before
Gate 3 can be closed**, and specifically:

1. Resolve the Boutilier reference or determine it is misremembered.
2. Complete Family 4 — budgeted verification/acquisition. This is one of
   the four axes of the claimed contribution, and it is the axis with
   **zero** verified prior art in this audit.
3. Run the cross-cutting conjunction search with a working search engine.

**This is a Gate 2 blocker, not a formality.** The decision to no-go is
safe without it — Reasons 1–5 stand on measured and verified grounds
regardless. But the decision to *proceed* with a redesigned experiment
requires it.

---

## 5. Claim-by-claim prior-art matrix

Each row is a claim the programme could make. **Status** is one of
**ESTABLISHED** (cannot claim), **PREEMPTED** (published directly, on
our model), **OPEN** (no verified work found), or **OPEN-NARROW** (open
only in a specific, narrower form).

### 5.1 Component claims

| # | Claim a paper might make | Status | Verified prior art | What GAL 2.3 may still say |
|---|---|---|---|---|
| C1 | Adaptive retention under recurring environments | **ESTABLISHED** | BAM, arXiv:2202.02405 (ICLR'22) — read in full | Nothing |
| C2 | Unifying online learning under non-stationarity | **ESTABLISHED** | BONE, arXiv:2411.10153 (TMLR 03/2025) | Nothing |
| C3 | Run-length posterior for change detection | **ESTABLISHED** | Adams & MacKay, arXiv:0710.3742 | Nothing |
| C4 | Changepoint detection *with* retention | **ESTABLISHED** | Altamirano et al., arXiv:2302.04759 (ICML'23); Li et al. 2021 (via BAM §3) | Nothing |
| C5 | Source-reliability modelling | **ESTABLISHED** | Dawid & Skene, DOI:10.2307/2346806; Yin et al., DOI:10.1109/TKDE.2007.190745 | Nothing |
| C6 | Lineage as an algebraic object | **ESTABLISHED** | Green, Karvounarakis & Tannen, *Provenance semirings*, DOI:10.1145/1265530.1265535 | Nothing |
| C7 | Evidence diversity as distinct from source count | **ESTABLISHED** | Claveau, DOI:10.1086/668877; Osimani & Landes, DOI:10.1086/714803 | Nothing |
| C8 | Double-counting avoidance in probabilistic fusion | **ESTABLISHED** | Funk, Dagan, Noack & Ahmed, arXiv:2307.10594 | Nothing |
| C9 | Old evidence should not change belief | **ESTABLISHED** | Eells, DOI:10.1111/j.1468-0114.1985.tb00254.x | Nothing |
| C10 | Transmission fidelity vs variability | **ESTABLISHED** | Lewis & Laland, DOI:10.1098/rstb.2012.0119 | Nothing |
| C11 | Iterated learning as a Bayesian chain | **ESTABLISHED** | Griffiths & Kalish 2007; Kalish et al. 2007; **Zhu & Griffiths, arXiv:2406.01860** (iterated *in-context* learning — structurally GAL's G0→G1→G2) | Nothing |
| C12 | Fidelity × environmental variability | **ESTABLISHED** | Navarro et al., DOI:10.1111/cogs.12667; Roberts-Gaal et al., DOI:10.1073/pnas.2505283122 | Nothing |
| C13 | Faithful transmission enables cumulative culture | **ESTABLISHED** | Nakata & Takezawa, DOI:10.1038/s41598-023-47018-7 | Nothing |
| C14 | Communication capacity limits generational learning | **ESTABLISHED** | Prystawski, Arumugam & Goodman, arXiv:2511.18220 | Nothing |
| C15 | Iterated learning applied to LLM systems | **ESTABLISHED** | Ren et al., arXiv:2404.04286 (NeurIPS'24); Zheng et al., arXiv:2404.02145 (CVPR'24) | Nothing |
| C16 | Budgeted acquisition / verification | **ESTABLISHED** (by the programme's own concession) | **Family 4 NOT VERIFIED** — see §4 | Nothing, but the audit of *this* axis is incomplete |

### 5.2 The claims that are actually at issue

| # | Claim | Status | Basis | What may still be said |
|---|---|---|---|---|
| **C17** | **LLMs can use supplied report lineage to update by provenance rather than count** | **PREEMPTED** | arXiv:2610.13008 (Qwen3-4B, training-based) | Only as a *training-free ablation* of that method, explicitly framed as such |
| **C18** | **Belief-structure memory helps LLM agents** | **PREEMPTED (negatively)** | arXiv:2606.22030 — "little benefit over naive last-write-wins" without genuinely conflicting, differently-reliable evidence | Only with a world containing such conflicts, which GAL 2.3's synthetic world may not |
| **C19** | **Cue recognition and cue utilisation are separable** | **PREEMPTED** | arXiv:2610.12788 (13 LLMs) | Nothing — and this is the mechanism GAL 2.3 found inert |
| **C20** | **Record count ≠ independent information** | **PREEMPTED** | arXiv:2609.17695 (GraphEcho); arXiv:2610.06192 | Nothing |
| **C21** | **Contradiction resolution needs an explicit write-time contract** | **PREEMPTED** | TOKI, arXiv:2606.06240 | Nothing |
| **C22** | **Provenance-capped belief updating resists poisoning** | **PREEMPTED** | arXiv:2606.22030 | Nothing |
| **C23** | **Lineage-aware belief updating via prompt markers** | **OPEN** | No verified work. arXiv:2610.13008 solves it by training; arXiv:2610.12788 implies prompt-level alone is insufficient | **This is GAL 2.3's live niche** — but it must be *measured*, and it is the question the redesign in §6 targets |
| **C24** | **Joint decision rule over (retention set, dependency model, verification targets) under one budget, in a recurring environment, across a transmission chain** | **OPEN-NARROW** | No verified paper covers all four axes. 14 verified works each cover ≤2 | **This is the genuine residual** — a gap in the *decision layer*, not the modelling layer. Closest to an optimal-control / POMDP formulation over a Bayesian-network-structured memory |
| **C25** | **Marking which value is current improves decisions under drift** (what GAL 2.3's F/G actually measures) | **PREEMPTED** | BAM + Li et al. 2021; temporal knowledge graphs | **Nothing.** This is Reason 5 |

### 5.3 What BAM + a standard dependency-aware model would and would not capture

The programme's own Competitor-Arm-E logic asks this directly. The
answer, sharpened by the delegated audit:

**Would capture:**
* **Selective retention under recurrence** — BAM's binary readout
  weights *are* a retention mechanism, explicitly motivated by
  "revisiting similar states."
* **Recurrence / context** — BAM's `θ_t` evolution plus BONE's auxiliary
  non-stationarity process.
* **Ancestry / dependence** — a dependency-aware likelihood (a Bayesian
  network over claims where copied claims share a parent, or a
  Dawid-Skene-style source-reliability latent class) would substitute for
  BAM's naive product-of-likelihoods. Since BAM already has a **Bayesian
  model-selection mechanism over `W`** (Eq. 17–21, with a KL-penalised
  prior), the dependency model could be selected by the same machinery.
* **Generations** — "generation" can be modelled as a time index with the
  memory buffer spanning it, or as a transmission chain à la
  Griffiths & Kalish.

**Would NOT capture — the genuine residual:**
1. **Joint optimisation is not achieved by concatenation.** BAM selects
   `W` by MAP over *predictive fit of the current batch* plus a
   complexity prior. It has no term for "this retained record is worth
   its retention cost", and none for "verifying this record would resolve
   more uncertainty than verifying that one." A dependency-aware
   likelihood changes *how you weight* records you keep, not *which to
   verify*.
2. **No mechanism couples lineage to retention.** In BAM + BN, ancestry
   affects the likelihood; whether to *keep* a record is still driven
   only by predictive fit.
3. **The gating constraint is inverted.** BAM's greedy/MAP weight search
   over `2^(t-1)` subsets is explicitly a *"how well does this past data
   fit now"* criterion — **retrospective fit**. Under a finite
   verification budget the right criterion is **expected value of
   information per unit cost** — a *prospective* criterion. Different
   objectives.
4. **Copy-vs-independent detection is not free.** A Bayesian network with
   shared parents *assumes* the dependence structure; it does not
   *infer* it from records whose ancestry is only partially marked.
   BAM's `W` would have to search over dependency structures too, and
   the two searches interact multiplicatively.
5. **Conflict is not modelled.** BAM assumes coherent evidence (a product
   of likelihoods); a dependency-aware model does not automatically add
   conflict diagnostics.

> **Caveat on this whole subsection:** it depends on the **unresolved**
> Boutilier reference (§4). It is provisional until that is settled.

---

## 6. A redesigned ancestry manipulation with controls

### 6.1 The design principle

**Manipulate the variable named in the claim.** The claim is about
*ancestry / dependence structure*. So the manipulation must vary **whether
claims are copies of one another or independent observations** — not
whether they carry a status label.

### 6.2 The new arm pair

Replace the current F/G pair. Both arms receive **the same facts** and
**the same token budget**. They differ in **how the same facts are
presented with respect to ancestry**.

| | **Arm P** — *ancestry-marked* | **Arm Q** — *ancestry-flattened* |
|---|---|---|
| Underlying facts | identical | identical |
| Copy structure in the world | identical | identical |
| Records presented as | copies of a common ancestor, with ancestry markers | independent observations, with no ancestry markers |
| Token budget | **identical to the token** | **identical to the token** |
| What the model can learn | that these reports are **not** independent corroboration | that these reports **are** independent corroboration |

**The predicted effect.** If lineage-grounded updating is available
without training, Arm P should show **less** inflation from repeated
reports than Arm Q — i.e. Arm P should update *less* on repeated
evidence, and should be more robust when the same fact arrives through
several relay paths.

**This is the arXiv:2610.13008 question, asked training-free.** It is
directly comparable to LQET's reported numbers, which is exactly what a
reviewer would want.

### 6.3 The budget control — verified achievable

**Measured with the vendored Qwen3 tokenizer**
(`assets/qwen3_tokenizer.json`, SHA-256
`aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4`,
vocab 151,669, `sha256_matches_expected: True`):

| Marker | Meaning | Tokens | Tokenised as |
|---|---|---:|---|
| `(CPY)` | copy of another record | **3** | `('(C', 'PY', ')')` |
| `(CFR)` | copied from record | **3** | `('(C', 'FR', ')')` |
| `(COP)` | copied | **3** | `('(C', 'OP', ')')` |
| `(DRV)` | derived | **3** | `('(D', 'RV', ')')` |
| `(FRM)` | from record | **3** | `('(F', 'RM', ')')` |
| `(SRC)` | same source | **3** | `('(S', 'RC', ')')` |
| `(IND)` | independent | **3** | `('(', 'IND', ')')` |
| `(TRN)` | transmitted | **3** | `('(TR', 'N', ')')` |
| `(RLY)` | relayed | **3** | `('(R', 'LY', ')')` |

**Nine candidates, all exactly 3 tokens** — the same width as the
existing GAL 2.3 marker family `(REC) (CLM) (VER) (REV) (WDR) (CNF)`,
all of which also measure 3 tokens.

**Full-record cost, measured:**

```
'(CPY) Corvane property: vitreous'  ->  11 tokens
'(IND) Corvane property: vitreous'  ->  11 tokens
'(VER) Corvane property: vitreous'  ->  11 tokens
'(REC) Corvane property: vitreous'  ->  11 tokens
```

**Therefore an ancestry marker and its control can be swapped at ZERO
token-budget cost.** This is not an estimate — it is measured with the
exact tokenizer that produced the existing F/G gap of 0 on every seed.

Note the one marker that **fails**: `'(-)'` costs **2** tokens. It is
excluded from the swap set for exactly the reason GAL 2.2's skill
records: marker widths must be measured with the real tokenizer, never
assumed.

### 6.4 The full control set

The redesign must control for every confound the current F/G pair got
right, plus the ones it missed:

| Control | Requirement | Status in current F/G | Status in redesign |
|---|---|---|---|
| **Identical facts** | same underlying claims | ✅ | ✅ retained |
| **Identical token budget** | exact match | ✅ gap = 0 on every seed | ✅ retained, and **ancestry markers themselves cost 0 extra** |
| **Identical instruction block** | byte-identical across arms | ✅ | ✅ retained |
| **Identical copy structure in the world** | the *facts* really are copies | ❌ **not applicable** (F/G varied labels) | ✅ **NEW — this is the manipulation** |
| **Identical arm count / seed count / task set** | paired | ✅ | ✅ retained |
| **Marker semantics explained in the instruction block** | arXiv:2610.12788 intervention | ❌ **missing** | ✅ **NEW — mandatory** |
| **No task question names a candidate value** | A2 fix | ✅ after A2 | ✅ retained, regression-tested |
| **Oracle isolation** | no oracle in any model-facing string | ✅ | ✅ retained |
| **Response protocol for each marker state** | A1 lesson (GAL 2.2) | ⚠️ partial | ✅ **NEW — each marker states its response protocol** |
| **A metric with a non-zero range** | H5's failure | ❌ transfer task saturated at 1.000 | ✅ **NEW — pre-flight must show a metric with discriminating power** |
| **A metric with verified polarity** | A3-b defect | ❌ was inverted | ✅ **NEW — polarity asserted in a regression test** |

### 6.5 The required new task types

The current transfer task is solved by every arm on every seed, so it has
**no discriminating power**. The redesign needs tasks where repeated
evidence *should* change belief differently under the two arms:

| Task | What it measures | Expected under a working lineage mechanism |
|---|---|---|
| **R1 — relay inflation** | The same fact arrives via *k* relay paths. Does belief scale with *k*? | Arm P should update **less** than Arm Q as *k* grows |
| **R2 — one independent source vs. *k* copies** | *k* reports of one observation vs. one report of *k* observations, same token budget | Arm P should treat these as equal; Arm Q should treat the *k* copies as stronger |
| **R3 — conflicting copies** | Two observations of the same entity, one copied from the other, conflicting in value | Arm P should recognise the conflict is not independent disagreement; Arm Q should treat it as two sources |

**R1 is the direct analogue of arXiv:2610.13008's relay-drift
measurement**, which makes the result comparable to LQET's reported
89–91% log-odds-drift reduction.

### 6.6 The honest limits of the redesign

* **It is still prompt-level.** If arXiv:2610.12788 is right, prompt-level
  markers may be insufficient, and the redesign may find the mechanism
  still inert — which is itself a publishable negative.
* **It still does not touch the budget axis (C24).** The redesigned
  manipulation tests C23, not C24. Testing C24 requires a verification-
  budget manipulation, which needs Gate 1's specification first.
* **It requires a new preregistration and a new lock.** The current
  `GAL_23_LOCK.json` and preregistration remain valid for the
  *completed* pre-flight, but a redesigned contrast is a new
  preregistered study, not an amendment. The old lock should be
  **retained and archived**, not overwritten — the GAL 2.2 audit found
  that overwriting superseded versions breaks reproducibility.
* **It is a different experiment, and must be named as one.** A reviewer
  reading the current GAL 2.3 preregistration alongside the redesigned
  one must be able to see that the pre-flight informed the redesign and
  that **no confirmatory data was collected under the old protocol**.

---

## 7. A new Gate 1 mathematical specification before any confirmatory
experiment

**Gate 1 is not optional and cannot be waived by a good pre-flight.**
The programme's own plan requires it: *"Define the evidence graph,
generative process, posterior, memory constraints and action policy.
Verify that the proposed probability model does not count copied evidence
twice. **Not yet complete.**"*

The prior-art audit raised the stakes: the claimed contribution (C24) is
a **decision-layer** claim, and a decision-layer claim cannot be
evaluated without a decision-layer model.

### 7.1 Gate 1 deliverables

| # | Deliverable | Acceptance criterion |
|---|---|---|
| **G1.1** | **Evidence graph** `G = (V, E)` with node types (observation, record, claim, copy) and edge types (derives-from, copies, supports, invalidates) | The graph must distinguish a **copy** of an observation from a **second independent observation** of the same fact. A DAG check must be implemented and tested. |
| **G1.2** | **Generative process** distinguishing `x_r ~ P(x_r | θ_z, q_r)` for a root observation from `x_i ~ Q(x_i | x_p, q_i)` for a copy | The likelihood must factorise so that a copy contributes **one** likelihood term, not one per representation. A symbolic or numerical test must show `k` copies of one observation yield the same posterior as one observation. |
| **G1.3** | **Posterior** `P(θ, Z, Q | X, G)` with regime `z`, source reliability `q`, transmission fidelity `Q` kept as **separate** uncertainties | A record may be faithfully copied but originally wrong; independently acquired but unreliable; reliable in one regime and stale in another. These must not collapse into one confidence score. |
| **G1.4** | **Memory constraint** `Σ_{i∈M_t} m_i ≤ B_M` where `m_i` counts **retained information including provenance cost**, not record count | A record whose ancestry is retained must cost more than one whose ancestry is discarded — otherwise the lineage model has no way to trade off fidelity against memory. |
| **G1.5** | **Action policy** `π(a_t | b_t, G_t, M_t, z_t)` over `a_t ∈ {retain, verify, acquire, discard}` | The policy must be able to **spend budget on verification** of a specific claim, and that choice must depend on the claim's **ancestry**, not only on its content. |
| **G1.6** | **The decision objective** `min_π E[Σ_t −log P(Y_t | H_t)]` subject to `Σ c(a_t) ≤ B` **and** `Σ m_i ≤ B_M` | The verification budget `B` and memory budget `B_M` must be **separate constraints**. A single blended budget cannot express the claim. |
| **G1.7** | **Explicit statement of the gap vs BAM** | BAM's criterion is *retrospective fit*; this objective requires *prospective value of information per unit cost*. The specification must show how the two differ **in the equations**, not in prose. |
| **G1.8** | **Falsification criteria, fixed in advance** | E.g. "if a dependency-aware likelihood inside BAM's existing machinery matches the proposed policy's performance on the same benchmark, the hypothesis is rejected." |

### 7.2 Gate 1 hard rules

1. **Gate 1 is completed and locked before any confirmatory evaluation.**
   No confirmatory evaluation is run against an underspecified model.
2. **Gate 1 is written as mathematics, not narrative.** Symbols, domains,
   assumptions, and at least one worked derivation.
3. **Every assumption is named.** In particular: is the regime `z_t`
   known to the learner? Is `q` observable? Is the transmission channel
   `Q` known? The GAL 2.3 synthetic world assumed a great deal; Gate 1
   must say so explicitly.
4. **G1.2's test is the keystone.** If *k* copies of one observation can
   be shown to change the posterior, then the whole lineage claim
   collapses — and that test is cheap. **Run it first.**
5. **Gate 1 must be falsifiable by its own criteria.** If the
   specification cannot say what would make it wrong, it is not a
   specification.
6. **Falsification criteria are frozen before data**, exactly as
   GAL 2.2's hypotheses were frozen before its pilot.

### 7.3 The revised gate sequence

| Gate | Requirement | Status |
|---|---|---|
| **1 — Mathematical consistency** | G1.1–G1.8 above | **OUTSTANDING — blocking.** |
| **2 — Prior-art comparison** | Verified against BAM, evidence-synthesis models, active learning, recurring-concept learning | **SUBSTANTIALLY COMPLETE**, with §4 obligations outstanding: Boutilier unresolved, Family 4 never verified, cross-cutting sweep incomplete. **Blocked on a browser-based sweep.** |
| **3 — Novelty decision** | Precise difference from the closest existing method | **COMPLETE.** The difference is C24: the joint decision rule over retention, dependency model and verification targets, under one budget, in a recurring environment, across a transmission chain. Narrow but real. |
| **4 — Preregistered experiment** | Lock baselines, seed design, budgets, metrics, falsification criteria | **OUTSTANDING.** The redesigned ancestry manipulation (§6) is the candidate, but it must follow Gate 1 and Gate 2. |
| **5 — Implementation authorisation** | Only after 1–4 | **BLOCKED** |

### 7.4 What is authorised now

| Action | Authorised? |
|---|---|
| Completing Gate 1 (G1.1–G1.8) | **Yes** — no model inference |
| The browser-based prior-art sweep (§4 obligations) | **Yes** — no model inference |
| The 2-hour F/G mechanism test with an explicit epistemic principle | **Yes** — cheap, and it measures *prompt-level steerability*, a live question independent of the redesign |
| The redesigned ancestry experiment (§6) | **No** — requires Gate 1 + Gate 2 + a new preregistration and lock |
| The 60-seed confirmatory run as preregistered | **No** — superseded by this document |

---

## 8. Preserved state

Everything needed to resume, restart, or abandon is on disk and
hash-pinned in
`gal_qwen/experiments/v4_corrected/gal23/results/PAUSED_STATE_SNAPSHOT.json`:

| Artefact | State |
|---|---|
| Live pre-flight ledger | 245 records, all `scored`, 0 retries, 0 duplicates |
| Quarantined pre-A2 ledger | 63 records, excluded by quarantine not deletion |
| Preregistration | SHA-256 `7ef94e35d4550503a129f0411f298bcf376d7aa5bf4b8ae07ea4aaa565d1251b`, **unchanged** |
| Lock | SHA-256 `1108883ad6143f39579855d28e2ad24117e44d26a63ba0ef77de4b3070388c91`, APPROVED |
| Amendments | A2 (task-question leakage), A3-a/b/c (metric router, polarity, print crash) |
| Hypotheses and scoring definitions | **Unmodified** |
| Pre-flight / confirmatory separation | **Maintained** |
| 60-seed confirmatory run | **Not started** |
| GAL 2.2 | Preserved — 123/123 artefacts, 1 changed (the audit's own JSON) |
| Tests | 383 passing across three packages |
| Ad-hoc verification | 92/92 |

**No claim of a breakthrough is made or implied.**

---

## 9. The principle, applied

> The standard of evidence must exceed the ambition of the claim.

The claim here is not "GAL 2.3 shows that governance helps". The claim
is *"we established whether evidence-governed knowledge adaptation
produces a reproducible benefit independently of information quantity"*.

**The pre-flight answers that question: no effect was observed, because
the mechanism did not act.** Spending 13 hours to confirm an inert
treatment at higher precision would not raise the standard of evidence;
it would only raise the precision of a null.

And the plan's own framing anticipated exactly this:

> "A useful result is not necessarily a winning result. If we discover
> that dependency-aware Bayesian inference plus BAM already handles the
> problem, that is a valuable scientific conclusion. It prevents us from
> spending months building a redundant system."

We spent 1.5 hours instead of 13, and learned something.
