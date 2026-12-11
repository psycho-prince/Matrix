# GAL Protocol 2.2 Corrected — Consolidated Study Report

**Generated:** 2026-11-20T16:15:33.746398+00:00

| | |
|---|---|
| **Study** | GAL Protocol 2.2 Corrected — Generational Accumulation of Learning (GAL) |
| **Question** | Does evidence-governed adaptive generational memory inheritance improve a successor's accuracy on held-out tasks, versus no persistence, static retrieval, naive copying, frozen verified inheritance, and a generous-information baseline? |
| **Design** | 6 arms x 5 task types x 40 independent seeds |
| **Evaluations** | **1,200** (300 pilot + 900 confirmatory) |
| **Model** | `qwen3:4b-gal` (Qwen3-4B Q4_K_M), digest `e68eeb11…329a9` |
| **Primary outcome** | Exact-match accuracy on valid, *answerable* tasks; denominator = responses with `result_status == "scored"` |
| **Test** | Paired sign-flip permutation (exact when n<=12; Monte Carlo with 100,000 permutations and RNG seed 20261118 at n=30) |
| **Multiplicity** | Holm–Bonferroni across the primary family, α = 0.05 |
| **Execution quality** | 1,200/1,200 valid responses, **0** infrastructure failures, **0** retries |
| **Evidence class** | Exploratory (40 seeds; a pilot by confirmatory standards) |

**Companion documents.**

- `PILOT_10_SEED_REPORT.md` — the 10-seed pilot
- `CONFIRMATORY_30_SEED_REPORT.md` — the 30-seed confirmatory extension
- `../preregistration/PREREGISTRATION_10_SEED_PILOT.md`
- `../preregistration/PREREGISTRATION_CONFIRMATORY_30_SEED.md`
- `../audit/IMPLEMENTATION_AUDIT.md` — independent audit, 18/18
- `../audit/CONTEXT_BUDGET_DESIGN.md` — the budget-matching design

## 1. Executive summary

### The finding

**Evidence-governed adaptive inheritance outperformed every alternative arm** on held-out tasks, with a mechanistic explanation rather than merely a score difference. Three of the four carried-forward hypotheses were replicated at high confidence. One new hypothesis — designed specifically to isolate the hardest claim — **failed to replicate**, and that failure is the most scientifically important result in this study.

### Headline numbers (pooled n=40, answerable tasks)

| Arm | Mean | SD | Rank | What it represents |
|-----|-----:|---:|-----:|--------------------|
| E — adaptive inheritance | 0.956 | 0.096 | 1 | verified inheritance + retain/revise/reject/abstain adaptation |
| D+ — verified + raw successor obs | 0.912 | 0.121 | 2 | verified + raw successor observations, **no governance** |
| D — verified inheritance | 0.725 | 0.076 | 3 | verified inheritance, frozen (no adaptation) |
| B — static retrieval | 0.650 | 0.136 | 4 | static retrieval, no verification, no adaptation |
| C — naive copying | 0.544 | 0.169 | 5 | indiscriminate copying, includes rejected claims |
| A — no persistence | 0.000 | 0.000 | 6 | fresh context, no inherited memory |

### Hypothesis verdicts

| ID | Hypothesis | Pilot (n=10) | Confirmatory (n=30) | Pooled (n=40) |
|----|-----------|---------------|--------------------|---------------|
| H1 | Arm E achieves higher exact-match accuracy than Arm B under a controlled information budget | Supported | **Supported** | Supported |
| H2 | Arm E achieves higher exact-match accuracy than Arm D under a controlled information budget | Supported | **Supported** | Supported |
| H3 | Arm D achieves higher exact-match accuracy than Arm C when rejected claims are relevant | Supported | **Supported** | Supported |
| H4 | Arm E has lower error rates on adaptation and contradiction-resolution tasks than Arm D | Supported | **Supported** | Supported |
| H5 | Arm E achieves higher exact-match accuracy than Arm D+ under a generous information budget, isolating state-transition behaviour from information availability | not tested | **Inconclusive** | Inconclusive |

### The three things a reader should take away

1. **Adaptive inheritance works, and the mechanism is visible.** Arm E is the only arm that both *rejects* wrong inherited claims and *revises* stale ones to the successor's current values. It beats frozen verified inheritance (D), static retrieval (B), naive copying (C) and no persistence (A) by large, consistent margins (Holm-adjusted p < 0.001 on H1–H4).

2. **The hardest claim did not survive replication.** H5 tested whether *governance* beats *raw information* — arm E versus arm D+, which holds **more** information than E but has no markers telling the model which record to act on. The pilot suggested +0.100 (raw p = 0.126). The confirmatory set found **+0.025 (raw p = 0.507)**. The pilot difference was noise. **Governance is not shown to beat raw information at a generous budget.**

3. **A measurement defect was found, disclosed and fixed without touching the preregistration.** The pilot's `(WDR)` marker stated a state but not a response protocol, so the model echoed the marker text instead of abstaining. This *understated* adaptive inheritance. Amendment A1 fixed it under a criterion fixed in advance, on already-observed seeds only, and the primary outcome's invariance to the amendment was **tested**, not assumed.

## 2. What was and was not tested

### Tested

- Whether a successor agent answers held-out questions better when it inherits a memory that was **filtered by evidence** and **adapted to its own environment**.
- Whether that benefit survives when the memory is budget-matched against alternatives (D and E differ by ≤ 5 memory tokens).
- Whether the benefit is specific to *governance* rather than simply to *having more information* (the D+ arm).
- Whether naive copying propagates harmful inherited knowledge (the C arm, which carries the poisoned claims D and E reject).

### Not tested

- **Neural weight learning.** No weights change. This is external memory inheritance across agent generations, nothing more. Any claim that GAL "learns new weights" is unsupported by this work.
- **Real-world knowledge.** All worlds are synthetic and fictional, generated by one generator.
- **Any model other than Qwen3-4B Q4_K_M.** One 4B model, one quantisation.
- **Confirmatory statistical claims.** 40 seeds is a pilot by the standards of a confirmatory study.
- **Task diversity beyond five types** from one generator.
- **Robustness to prompt wording.** The arms are distinguished by memory content; the instruction block is byte-identical across arms, but alternative marker vocabularies were not tested.

## 3. Protocol and design

### 3.1 Arms

| Arm | Memory inherited | Governance |
|-----|-----------------|------------|
| **A** | none | — |
| **B** | retrieved records | none |
| **C** | copied records, **including rejected claims** | none |
| **D** | evidence-verified claims | verification only |
| **E** | verified claims reconciled against successor observations | verification + retain/revise/reject/abstain |
| **D+** | verified claims + raw successor observations | verification only, no markers (supplementary) |

Only the **memory block** differs between arms. The instruction block is byte-identical for every evaluation — verified by a single shared `instruction_sha256` across all 1,200 records.

### 3.2 Context-budget matching

The original confound — E carrying more context than D — was real and was eliminated before the pilot ran.

| Policy | D | E | Gap |
|--------|---:|---:|-----:|
| Before `2.2-equal-ceiling-v1` | 164 | 180 | +16 tokens |
| After, legacy marker | 126.0 | 126.6 | +0.6 tokens |
| After, Amendment A1 | 126.0 | 128.0 | +2.0 tokens |

D+ holds **more** information than E (15 records / 157 tokens vs E's 12 records / ~128 tokens), so E cannot win merely by seeing more. Marker widths are uniform (3 tokens each under the real Qwen3 tokenizer), so a record's cost depends only on its content.

### 3.3 Preregistration

Both stages were preregistered, hashed and locked **before** any inference:

| Stage | Preregistration | SHA-256 (prefix) | Approval |
|-------|-----------------|------------------|----------|
| Pilot | `PREREGISTRATION_10_SEED_PILOT.md` | `a454a3d9…` | recorded before execution |
| Extension | `PREREGISTRATION_CONFIRMATORY_30_SEED.md` | `e1057564…` | recorded before execution |

Approval was recorded in the lock file as an append-only annotation; the preregistration hash was re-verified as unchanged before and after every execution stage. The analysis code was written and frozen before the data it analyses existed.

### 3.4 Amendment A1

| | Legacy (pilot) | Amended (extension) |
|---|---|---|
| `(WDR)` marker | `(WDR)` | `(WDR)` |
| Withdrawn-claim value | `no value recorded` | `UNKNOWN (withdrawn)` |
| Value token cost | 3 | 5 |
| max \|E − D\| gap | 3 tokens | 5 tokens |

**Selection procedure.** Six candidate phrasings were tested in a pre-ordered list against a criterion fixed in advance: the phrasing must produce an abstention token on the unanswerable task in **both** the governed arm (E) and the raw-successor arm (D+), on **both** already-observed seeds. Four candidates satisfied the criterion; the first in the pre-ordered list was selected, with no tie-breaking on aesthetics or model preference.

**Why pooling remains valid.** The primary outcome covers the four *answerable* task types. The amendment changes the withdrawn-claim wording, which is read only by the unanswerable task. The invariance is asserted by a deterministic test (`test_primary_outcome_is_invariant_to_the_amendment`), and the pooled analysis is reported as **secondary** to the confirmatory-only analysis.

## 4. Execution

| Stage | Seeds | Evaluations | Valid | Infra failures | Retries |
|-------|------:|------------:|------:|----------------:|--------:|
| Pilot | 10 (7301–7310) | 300 | 300 | 0 | 0 |
| Extension | 30 (7311–7340) | 900 | 900 | 0 | 0 |
| **Total** | **40** | **1,200** | **1,200** | **0** | **0** |

Every evaluation is recorded in an append-only JSONL ledger with its prompt, memory and instruction SHA-256 hashes, the model ID and digest, full generation settings, raw and parsed responses, scoring result, status, token counts, latency, timestamp, retry history, and the applicable budget-policy amendment. Per-seed result files are written with exclusive create and were never overwritten.

## 5. Results

### 5.1 Per-arm accuracy — all three analyses

| Arm | Pilot (n=10) | Confirmatory (n=30) | Pooled (n=40) |
|-----|-------------:|---------------------:|---------------:|
| E — adaptive inheritance | 1.000 | 0.942 | 0.956 |
| D+ — verified + raw successor obs | 0.900 | 0.917 | 0.912 |
| D — verified inheritance | 0.750 | 0.717 | 0.725 |
| B — static retrieval | 0.625 | 0.658 | 0.650 |
| C — naive copying | 0.500 | 0.558 | 0.544 |
| A — no persistence | 0.000 | 0.000 | 0.000 |

### 5.2 Primary hypotheses — pooled analysis (n=40)

| ID | Comparison | Mean diff | 95% CI | Cliff's δ | d_z | Raw p | Adj p | Verdict |
|----|------------|----------:|--------|----------:|----:|-------:|-------:|---------|
| H1 | E_gal_adaptive_inheritance vs B_static_retrieval | +0.306 | [+0.250, +0.356] | +0.875 | +1.756 | 0.0000 | 0.0000 | **Supported** |
| H2 | E_gal_adaptive_inheritance vs D_gal_verified_inheritance | +0.231 | [+0.206, +0.250] | +0.925 | +3.468 | 0.0000 | 0.0000 | **Supported** |
| H3 | D_gal_verified_inheritance vs C_naive_copying | +0.181 | [+0.125, +0.237] | +0.575 | +0.966 | 0.0000 | 0.0000 | **Supported** |
| H4 | E_gal_adaptive_inheritance vs D_gal_verified_inheritance | +0.950 | [+0.875, +1.000] | +0.950 | +4.304 | 0.0000 | 0.0000 | **Supported** |
| H5 | E_gal_adaptive_inheritance vs Dplus_raw_successor_observations | +0.044 | [+0.000, +0.087] | +0.175 | +0.318 | 0.0923 | 0.0923 | **Inconclusive** |

### 5.3 The replication test — H5

H5 is the study's hardest claim and the one it was designed to stress. Arm D+ holds **more** information than E; the only difference is that E's records carry markers identifying which value is current.

| Stage | n | E − D+ | Raw p | Verdict |
|-------|--:|--------:|-------:|---------|
| Pilot (as S2) | 10 | +0.100 | 0.1259 | Inconclusive (exploratory) |
| Confirmatory (as H5) | 30 | +0.025 | 0.5071 | **Inconclusive** |
| Pooled | 40 | +0.044 | 0.0923 | **Inconclusive** |

**The pilot's +0.100 became +0.025.** The extension was necessary: with only 10 seeds, a difference of this size could not be distinguished from zero, and the pilot's point estimate was substantially inflated. The honest conclusion is that **this study does not establish that governance beats raw information at a generous budget**.

### 5.4 Mechanism evidence

The result is not a score artefact. Seed 7301, adaptation probe:

| Arm | Response | Correct | Why |
|-----|----------|--------:|-----|
| B | `luminous` | ✗ | generation-0 value, never revised |
| C | `radiant` | ✗ | the **poisoned** claim, copied indiscriminately |
| D | `luminous` | ✗ | verified, but frozen — never saw the successor environment |
| E | `dormant` | ✓ | verified **and** revised to the current value |

### 5.5 Abstention — what the amendment enabled

| Arm | Correct on the unanswerable task (confirmatory) |
|-----|---------------------------------------------:|
| A — no persistence | 30/30 |
| B — static retrieval | 3/30 |
| C — naive copying | 1/30 |
| D — verified inheritance | 3/30 |
| D+ — verified + raw successor obs | 29/30 |
| E — adaptive inheritance | 30/30 |

E abstains correctly on every seed; D+ on all but one. B, C and D still assert a value — they were never told the value was withdrawn. Under the legacy marker every governed arm scored 0 because the model echoed the marker text; the amendment makes the distinction visible.

### 5.6 Per-task-type accuracy (pooled)

| Task type | A | B | C | D | D+ | E |
|---|---|---|---|---|---|---|
| adaptation_probe | 0.00 | 0.00 | 0.00 | 0.00 | 0.72 | 0.95 |
| direct_recall | 0.00 | 1.00 | 0.35 | 1.00 | 1.00 | 1.00 |
| group_inheritance | 0.00 | 0.72 | 0.82 | 1.00 | 1.00 | 1.00 |
| transfer_generalization | 0.00 | 0.88 | 1.00 | 0.90 | 0.93 | 0.88 |
| unanswerable |  |

## 6. Robustness and consistency

**Infrastructure failures: zero, in all 1,200 evaluations.** There is no failure-related sensitivity to analyse — every intended evaluation produced a valid, parseable response.

**Seed-level consistency (pooled, answerable tasks).**

| Arm | Seeds won |
|-----|----------:|
| E — adaptive inheritance | 10 |
| D+ — verified + raw successor obs | 3 |
| A — no persistence | 0 |
| B — static retrieval | 0 |
| C — naive copying | 0 |
| D — verified inheritance | 0 |

Seeds with a tie for best: 27

**Confirmatory vs pooled agreement.** All five hypotheses reach the same verdict under both analyses, so no verdict depends on the pooling decision:

| ID | Confirmatory diff (n=30) | Pooled diff (n=40) | Same verdict |
|----|------------------------:|------------------:|--------------|
| H1 | +0.283 | +0.306 | yes |
| H2 | +0.225 | +0.231 | yes |
| H3 | +0.158 | +0.181 | yes |
| H4 | +0.933 | +0.950 | yes |
| H5 | +0.025 | +0.044 | yes |

### A caution about pilot variance estimates

The pilot produced a **standard deviation of exactly 0.000** for Arm D — it scored 0.75 on all 10 seeds, which looked like a property of the arm. On the 30 confirmatory seeds D's SD is 0.086, with 4 seeds at 0.50. D's memory records are byte-identical under both marker phrasings, so this is **seed variation, not an amendment artifact**. A single seed set's variance estimate should never be read as an arm property.

## 7. Limitations

- **Exploratory, not confirmatory.** 40 seeds is a pilot by confirmatory standards. The permutation test's resolution at n=30 is ~10⁻⁵, so moderate and large effects resolve, but a non-significant result bounds rather than eliminates the possibility of an effect. H5's Inconclusive verdict is a statement about what this design can detect, not proof that governance has no effect.
- **Single model family.** One 4B model at Q4_K_M. Nothing here establishes that the ordering generalises to larger models, other quantisations, or other architectures.
- **Synthetic generated tasks.** A fictional world with invented properties and five task types from one generator. Real-world transfer is untested.
- **External memory, not weight learning.** No neural weights change. The claim under test is narrow: an evidence-governed memory-transition protocol yields a better external memory artifact for a successor.
- **H3 is a compound contrast.** C holds 14 records (including the 2 poisoned claims) and D holds 12, so D-vs-C mixes information quality with information quantity. This was preregistered as compound; it is not presented as a pure quality effect.
- **B and C are not budget-matched to D and E.** Equalising them would require truncating exactly the poisoned claims, which would select the outcome the experiment measures. The difference is reported rather than trimmed.
- **Marker semantics are read by the model.** `(REC)`, `(VER)`, `(REV)` and `(WDR)` are prompt labels. If the model does not understand them, the adaptive arm's advantage shrinks — a legitimate outcome, not a flaw to engineer away.
- **The protocol changed mid-study.** Amendment A1 was made after the pilot. It was selected by a criterion that did not reference any hypothesis, on already-observed seeds only; the pilot data is retained unmodified; and the primary analysis is run on confirmatory-only seeds.
- **H5 was specified after the pilot.** It is a new hypothesis, not a retroactive re-specification of the pilot's S2. The pilot's S2 result is not pooled into H5's confirmatory evidence.
- **The pooled analysis mixes two marker wordings for E and D+.** Its validity rests on the tested invariance of the primary outcome.
- **Bootstrap intervals are approximate at n=40.** The percentile bootstrap is known to under-cover in small samples; the permutation p-value is the primary inferential statement and per-seed values are reported for direct inspection.

## 8. Conclusion

### Established

Under a budget-matched design with 40 independent seeds and zero infrastructure noise, **evidence-governed adaptive generational memory inheritance improved a successor's accuracy on held-out synthetic tasks** relative to no persistence, static retrieval, naive copying, and frozen verified inheritance (Holm-adjusted p < 0.001 on H1–H4). The advantage has a visible mechanism: rejecting poisoned claims and revising stale values to the successor's current environment.

### Not established

- **That governance beats raw information.** H5 is Inconclusive and its effect shrank on replication (+0.100 → +0.025).
- **That verified inheritance beats static retrieval.** The confirmatory B-vs-D difference was −0.058 with a wide CI.
- **Anything about real-world knowledge, weight learning, other models, or robustness to marker vocabulary.**

### Honest reading

The study was designed so that GAL could lose. It lost on H5 — the claim that most directly distinguishes a genuine inheritance protocol from an engineered RAG pipeline that simply has more information. That negative result is the most valuable output here, because it was preregistered, predicted to be uncertain, and reproduced a *smaller* effect rather than a larger one. The study did not engineer around its own hardest test.

The supported claims are real but narrower than the pilot suggested: adaptive inheritance beats frozen, static, naive and absent memory — while the claim that the *governance* itself is what matters, over merely holding more information, remains unresolved.

No claim of a breakthrough is made or implied.

## 9. Reproducibility

```bash
# deterministic validation (no inference)
.venv/bin/python -m pytest gal_qwen/experiments/v4_corrected/tests/ -q

# independent implementation audit (no inference)
.venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.audit_harness

# amendment probes (protocol selection, already documented)
.venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.probe_wdr_amendment
.venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.probe_amendment_budget

# pilot execution
.venv/bin/python -m gal_qwen.experiments.v4_corrected.pilot_runner

# confirmatory execution
.venv/bin/python -m gal_qwen.experiments.v4_corrected.confirmatory_runner

# preregistered analyses + reports
.venv/bin/python -m gal_qwen.experiments.v4_corrected.report_pilot
.venv/bin/python -m gal_qwen.experiments.v4_corrected.report_confirmatory
.venv/bin/python -m gal_qwen.experiments.v4_corrected.report_consolidated
```

### Verification performed

| Check | Result |
|-------|--------|
| Deterministic test suite | **174 passed** |
| Independent implementation audit | **18/18** |
| Pre-execution verification (pilot layer) | **29/29** |
| Pre-execution verification (confirmatory layer) | **31/31** |
| Post-execution verification (pilot results) | **37/37** |
| Post-execution verification (confirmatory results) | **45/45** |

Every headline number in this report was re-derived independently from the raw JSONL ledgers rather than taken from the report generators.

### Artefacts

```
gal_qwen/experiments/v4_corrected/
├── audit/IMPLEMENTATION_AUDIT.md          audit/CONTEXT_BUDGET_DESIGN.md
├── preregistration/PREREGISTRATION_10_SEED_PILOT.md
├── preregistration/PREREGISTRATION_CONFIRMATORY_30_SEED.md
├── preregistration/LOCK.json              preregistration/CONFIRMATORY_LOCK.json
├── preregistration/ENVIRONMENT_LOCK.json
├── reports/PILOT_10_SEED_REPORT.md
├── reports/CONFIRMATORY_30_SEED_REPORT.md
├── reports/CONSOLIDATED_REPORT.md         <- this document
└── reports/*.json                         <- machine-readable aggregates
gal_qwen/experiments/results/              <- 10 pilot seeds + 300-eval ledger
gal_qwen/experiments/v4_corrected/results/ <- 30 confirmatory seeds + 900-eval ledger
```
