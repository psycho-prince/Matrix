# GAL 2.2 — Independent Statistical Audit

**Audit scope:** GAL Protocol 2.2 Corrected, as executed — the 10-seed pilot
and the 30-seed confirmatory extension.
**Audit date:** 2026-11-20
**Auditor:** independent re-derivation, performed without using the study's
own analysis module.
**Machine-readable record:**
`gal_qwen/experiments/v4_corrected/reports/GAL_22_INDEPENDENT_AUDIT.json`
**Audit code:** `gal_qwen/experiments/v4_corrected/audit/audit_gal22_independent.py`

> **Independence statement.** The audit deliberately does **not** import
> `gal_qwen.experiments.v4_corrected.analysis`. The permutation test, the
> bootstrap, the Holm correction and Cliff's delta are all re-implemented
> from their definitions inside the audit module. A defect in the study's
> implementation therefore cannot mask itself. Where the audit and the
> study disagreed, the disagreement was investigated to a root cause rather
> than resolved in favour of either party — twice, the **audit** was the
> party at fault, and both instances are recorded below.

---

## 0. Summary

| | |
|---|---|
| Findings **verified** | **95** |
| Findings **discrepancies** | **0** |
| Findings **unverified** | **0** |
| Findings **limitations** | **6** |

**Verdict: the reported GAL 2.2 results are arithmetically and
statistically reproducible from the raw evaluation records.** No
discrepancy was found between the published aggregates/reports and a
from-scratch recomputation. Six limitations were identified; none changes
a hypothesis verdict, but two are material for how GAL 2.3 must be
designed and one is a genuine reproducibility gap in GAL 2.2's locking
discipline.

---

## 1. Preservation baseline

Recorded before any GAL 2.3 work, and re-verifiable from the audit JSON.

| Item | Value |
|------|-------|
| Repository | `/home/kali/Desktop/Matrix` |
| Branch | `research/gal-protocol-2.1-audit` |
| HEAD | `0a8ee4a7514ec8f6a3aa01931f938373c7e42d34` |
| HEAD subject | `Prepare GAL protocol 2.1 for independent scientific audit` |
| `git status --short` | 22 entries (2 modified, 20 untracked) |
| Working tree | dirty — intentionally; contains the uncommitted corrected implementation and all pre-existing uncommitted work |

**No commit was made. No history was rewritten. No GAL 2.2 file was
modified during this audit.** Every GAL 2.2 artefact (implementation,
tests, preregistrations, locks, ledgers, per-seed results, reports) was
SHA-256 hashed at the start of the audit; the manifest is stored under
`manifest.gal22_artifact_sha256` in the audit JSON.

The only files added under `v4_corrected/` by this audit are:

* `audit/audit_gal22_independent.py` — the audit itself
* `reports/GAL_22_INDEPENDENT_AUDIT.json` — machine-readable findings
* `reports/GAL_22_INDEPENDENT_AUDIT.md` — this document

---

## 2. Artefact verification

### 2.1 Preregistrations and locks

| Check | Result |
|-------|--------|
| Pilot preregistration hash matches `LOCK.json` | **verified** |
| Confirmatory preregistration hash matches `CONFIRMATORY_LOCK.json` | **verified** |
| Pilot preregistration hash embedded in confirmatory lock (parent chain) | **verified** |
| `LOCK.json` hash embedded in `CONFIRMATORY_LOCK.json` | **verified** |
| `ENVIRONMENT_LOCK.json` hash matches both locks | **verified** |
| `LOCK.json` approval status | **APPROVED** at `2026-11-19T06:41:07Z` |
| `CONFIRMATORY_LOCK.json` approval status | **APPROVED** at `2026-11-20T08:43:58Z` |

The parent-chain structure is sound: the confirmatory lock pins the pilot
preregistration's SHA-256, the pilot lock's SHA-256 and the environment
lock's SHA-256, so the chain is verifiable from either end.

### 2.2 Environment lock

| Item | Locked value |
|------|--------------|
| Model | `qwen3:4b-gal` |
| Digest | `e68eeb1136a1ad91b23c657c01ca7e983cf4c15e374ef37e485d2131b0d329a9` |
| Quantization | Q4_K_M (4.0B parameters, parent `qwen3:4b`) |
| Ollama | 0.30.10 |
| Python | 3.13.12 |
| numpy / scipy / pytest | 2.5.5 / 1.18.1 / 9.2.0 |
| temperature | 0.0 |
| repeat_penalty | 1.0 |
| num_predict | 128 |
| top_p | 1.0 |
| seed | 42 |
| `think` | False |
| Structured output | JSON schema `{"answer": "<string>"}` |

The frozen generation settings reference the locked model by name — there
is no possibility of per-arm model drift.

### 2.3 Ledgers

| Check | Pilot | Confirmatory |
|-------|-------|--------------|
| Record count | **300** (expected 300) | **900** (expected 900) |
| Seed count | 10 | 30 |
| Arm count | 6 | 6 |
| Task-type count | 5 | 5 |
| Complete seed × arm × task grid | **yes, no missing records** | **yes, no missing records** |
| Duplicate `(seed, arm, task)` | **0** | **0** |
| Response statuses | 300 × `scored` | 900 × `scored` |
| Correctness labels all boolean | **yes** | **yes** |
| Retries required | **0** | **0** |
| Infrastructure failures | **0** | **0** |
| Provenance fields present on every record | **20/20** | **20/20** |
| Oracle material in ledger | **none** | **none** |
| Distinct memory hashes per non-A arm | 10 (one per seed) | 30 (one per seed) |
| Distinct instruction hashes across all arms | **1** | **1** |

**Pilot/confirmatory separation verified.** Seed sets are disjoint
(7301–7310 vs 7311–7340). Seed 7300 (the smoke test) appears in neither
analysis set. Pilot records carry no amendment tag; confirmatory records
all carry `A1-wdr-abstention-protocol-v1`. The two stages are therefore
cleanly separable and their union is well-defined.

### 2.4 Reports and aggregates

All three reports exist and are non-trivial (18,479 / 23,111 / 21,668
chars). The consolidated report was checked for the eight required
disclosures — zero infrastructure failures, the marker defect, Amendment
A1, H5 as Inconclusive, the explicit statement that governance is **not**
shown to beat raw information, external-memory-only scope, no breakthrough
claim, and the pilot-variance correction. **All present.**

---

## 3. Independent statistical re-derivation

### 3.1 Per-arm accuracy

Recomputed from raw records using the preregistered outcome definition
(exact-match on `result_status == "scored"` responses, answerable tasks
only) and compared with the published aggregates.

**All 18 arm-means (6 arms × 3 analyses) reproduced exactly**, to within
1e-9.

Pooled (n = 40), answerable-only:

| Arm | Mean | SD | Min | Max |
|-----|-----:|---:|----:|----:|
| E — adaptive inheritance | 0.9563 | 0.096 | 0.750 | 1.000 |
| D+ — verified + raw successor obs | 0.9125 | 0.119 | 0.750 | 1.000 |
| D — verified inheritance | 0.7250 | 0.075 | 0.500 | 0.750 |
| B — static retrieval | 0.6500 | 0.135 | 0.250 | 0.750 |
| C — naive copying | 0.5437 | 0.167 | 0.250 | 0.750 |
| A — no persistence | 0.0000 | 0.000 | 0.000 | 0.000 |

### 3.2 Contrasts

**All 15 contrasts (5 hypotheses × 3 analyses) reproduced.** Every effect
size matched the published value exactly.

**Method upgrade discovered during this audit.** The study used Monte
Carlo permutation sampling at n = 30 and n = 40 because 2^30 ≈ 1.07 × 10⁹
sign assignments cannot be enumerated. The audit found that enumeration is
unnecessary: the permutation distribution of the test statistic depends
only on the **multiset** of per-seed differences, so the exact count of
assignments attaining each achievable |sum| can be computed by dynamic
programming. This yields an **exact** p-value at any n.

The implementation was validated against brute-force enumeration on 30
random n = 12 cases (exact match on assignment count, extreme count and
p-value) and handles n = 320 in 0.02 s.

| Stage | Hypothesis | Effect | Published p | **Exact p (audit)** | Verdict |
|-------|-----------|-------:|------------:|-------------------:|---------|
| Pilot (n=10) | H1 E>B | +0.375 | 0.002927 | 0.002927 | match |
| | H2 E>D | +0.250 | 0.002927 | 0.002927 | match |
| | H3 D>C | +0.250 | 0.016585 | 0.016585 | match |
| | H4 E>D adaptation | +1.000 | 0.002927 | 0.002927 | match |
| Confirmatory (n=30) | H1 | +0.2833 | 0.000010 (floored) | **6.05e-08** | exact < floor |
| | H2 | +0.2250 | 0.000010 (floored) | **1.58e-08** | exact < floor |
| | H3 | +0.1583 | 0.000130 | **1.22e-04** | match (MC) |
| | H4 | +0.9333 | 0.000010 (floored) | **8.38e-09** | exact < floor |
| | H5 | +0.0250 | 0.507145 | **0.507813** | match (MC) |
| Pooled (n=40) | H1 | +0.3063 | 0.000010 (floored) | **5.91e-11** | exact < floor |
| | H2 | +0.2313 | 0.000010 (floored) | **1.55e-11** | exact < floor |
| | H3 | +0.1813 | 0.000010 (floored) | **1.19e-06** | exact < floor |
| | H4 | +0.9500 | 0.000010 (floored) | **8.19e-12** | exact < floor |
| | H5 | +0.0437 | 0.092339 | **0.092285** | match (MC) |

### 3.3 Multiplicity correction

The audit's Holm implementation was validated against
`statsmodels.stats.multitest.multipletests(method="holm")` on 5 real
p-value sets plus **300 randomized sets (1,464 hypothesis-level
comparisons, 0 mismatches)**.

**Recomputing Holm from the published raw p-values reproduces every
published adjusted p-value to within 1e-12.** The adjustment arithmetic in
the study is correct.

### 3.4 Method conformance to the preregistration

| Preregistered requirement | Status |
|--------------------------|--------|
| Seed as the experimental unit | **verified** |
| Exact sign-flip permutation (pilot, n=10) | **verified** |
| Monte Carlo permutation with fixed seed (extension, n=30) | **verified** |
| Holm–Bonferroni over the primary family | **verified** |
| Bootstrap CI with RNG seed 20261118 | **verified** |
| Unanswerable task excluded from the primary outcome | **verified** |
| Primary denominator = responses with `result_status == "scored"` | **verified** |
| Confirmatory-only declared primary, pooled secondary | **verified** |
| H5 declared NEW; pilot's S2 excluded from its evidence | **verified** |
| Amendment selection criterion recorded before selection | **verified** |

**No deviation from the preregistered analysis plan was found.**

---

## 4. Clustering and unit of analysis

This was examined explicitly rather than assumed.

### 4.1 The 1,200 evaluations are not 1,200 independent units

**Verified.** Within a seed, all six arms share one generated world and one
task set. Measured between-arm accuracy correlations across the 40 pooled
seeds include:

| Pair | Pearson r |
|------|----------:|
| D vs E | **0.724** |
| B vs D+ | 0.526 |
| C vs D+ | 0.507 |

Arms within a seed are strongly dependent. Treating the 1,200 task
responses as independent would overstate n by a factor of about 4
(1,200 / 40 = 30 responses per seed, 4 answerable tasks per arm-seed).

**The study is correct on this point.** It used the seed as the unit
throughout: pilot n = 10, confirmatory n = 30, pooled n = 40 seed-level
pairs per hypothesis. The audit verified the pairing directly by
re-deriving every contrast from raw records and confirming the seed
counts.

### 4.2 What the clustering control is worth

The audit computed the naive task-level analysis for comparison (quoted
**only** to show the magnitude of the error being avoided, never as a
result):

| Analysis | n | p (H5, pooled) |
|----------|--:|---------------:|
| Seed-level (correct) | 40 | **0.092285** |
| Naive task-level | 320 | 0.000000 |

A naive analysis would have declared the E-vs-D+ contrast overwhelmingly
significant. **The seed-level design is what prevented a false positive
on the study's central unresolved question.** This is the single most
important methodological strength of the GAL 2.2 design.

### 4.3 A residual dependence the seed-level analysis does not remove

**Limitation.** The per-seed accuracy is an average over four task types
that share one world and one inherited memory. The per-seed values are
therefore not four independent confirmations. The paired test remains
valid (pairing removes the shared variance), but the per-seed spread
should not be read as if it were 4 × n independent observations. This is
recorded as a limitation, not a defect.

---

## 5. Statistical discrepancies

**None.** Every apparent difference was traced to a root cause. Two of the
three initial disagreements were faults in the **audit**, not the study.

### 5.1 Audit defect #1 — Holm without the cumulative maximum

The audit's first Holm implementation computed `(k−i)·p_i` without the
step-down cumulative maximum, producing *smaller* adjusted p-values than
the study for tied raw p-values (pooled: 0.00004 / 0.00003 / 0.00002 vs
the study's 0.00005 / 0.00005 / 0.00005).

**Root cause: the audit was wrong.** The study's implementation
(`analysis.py`, lines 321–326) correctly maintains `running_max`. The
audit was fixed and validated against `statsmodels` on 1,464 comparisons
with 0 mismatches. **The study was correct.**

### 5.2 Audit defect #2 — Monte Carlo sampling treated as an exact value

The audit initially compared its own Monte Carlo p-value against the
study's Monte Carlo p-value and found differences (e.g. pooled H5: 0.090379
vs 0.092339).

**Root cause: two different samples.** Both are valid estimates of the
same quantity; they differ by sampling noise. The audit resolved this
definitively by computing the **exact** 2^40 permutation distribution by
dynamic programming: the true p is **0.0922851563**. The study's sampled
value (0.092339) is within Monte Carlo standard error; the audit's first
sample (0.090379) was also within it. **Neither was wrong; comparing two
samples to 1e-9 was the error.**

### 5.3 The genuine finding — Monte Carlo floor

**Limitation, and material.** The study's Monte Carlo p-value cannot fall
below 1/(m+1) = 1/100,001 ≈ 1.0 × 10⁻⁵. For six of the ten large-n
contrasts the exact p is **far below this floor**:

| Contrast | Published p | Exact p | Ratio |
|----------|------------:|--------:|------:|
| pooled H4 | 1.0e-05 | **8.19e-12** | ~1,200× smaller |
| pooled H2 | 1.0e-05 | **1.55e-11** | ~650× smaller |
| pooled H1 | 1.0e-05 | **5.91e-11** | ~170× smaller |
| confirmatory H4 | 1.0e-05 | **8.38e-09** | ~1,200× smaller |

The published values are **conservative** — they overstate the true
p-value and therefore cannot manufacture significance. No verdict changes.
But the reported p-values for those contrasts are **not the true p-values**,
and a reader could reasonably infer a precision the study did not have.

**Recommendation for GAL 2.3:** use the exact DP permutation, which is
both feasible at any n and removes the floor entirely. This is the single
highest-value methodological carry-forward from this audit.

---

## 6. Data-integrity findings

**No data-integrity defects found.** Specifically verified:

* No missing records — both ledgers are complete seed × arm × task grids.
* No duplicate records.
* No infrastructure failures, no empty responses, no unparseable responses.
* No retries — every evaluation succeeded on its first attempt.
* No oracle leakage into either ledger.
* Arms are genuinely distinct (distinct memory hashes per seed); the
  instruction block is byte-identical across arms (single instruction
  hash), so only the memory block varied.
* The pilot/confirmatory protocol difference is explicitly tagged in every
  record.
* The confirmatory amendment's effect is confined to the unanswerable task,
  as the preregistration claimed — independently confirmed by the
  invariance test and by the exact effect sizes agreeing to 1e-9 between
  arms A/B/C/D (whose prompts are byte-identical under both phrasings).

---

## 7. Reproducibility assessment

### 7.1 The gap — material

**Limitation.** Neither lock is now a complete reproduction recipe for its
own stage.

| Lock | Files it pinned that later changed | Cause |
|------|-----------------------------------|-------|
| `LOCK.json` (pilot) | `analysis.py`, `budget.py`, `pilot.py` | modified for the confirmatory extension (Monte Carlo permutation, Amendment A1, amendment tagging) |
| `CONFIRMATORY_LOCK.json` | `report_confirmatory.py`, `report_writer_confirmatory.py` | modified to fix the abstention-aggregation bug and report rendering after the confirmatory run |

The **data is unaffected** — the pilot's ledger carries the pre-amendment
budget policy, pre-dates the change (ran 06:42–07:20 on 2026-11-19, before
the confirmatory lock), and its statistics were reproduced exactly by this
audit. The **confirmatory stage is fully reproducible** from its own lock,
because that lock pins the current hashes of the files that matter for
execution.

What is lost is the ability to re-execute the *pilot* byte-for-byte from
the pilot lock alone: the pre-change versions of three files were
overwritten rather than retained.

### 7.2 Assessment

| Dimension | Assessment |
|-----------|-----------|
| Are the results reproducible from the raw data? | **Yes** — every statistic was re-derived independently and matched |
| Are the results reproducible by re-running the pilot? | **No** — superseded source versions were not retained |
| Are the results reproducible by re-running the confirmatory? | **Yes**, from `CONFIRMATORY_LOCK.json` |
| Is the preregistration→lock→data chain intact? | **Yes** — parent hashes are embedded and verified |
| Is the data append-only and immutable? | **Yes** — exclusive-create writes, no overwrites observed |
| Is the analysis code frozen before the data? | **Yes** — `analysis_source_sha256` is pinned in both locks and the confirmatory lock's hash still matches the current file |

**Recommendation for GAL 2.3 (carry-forward requirement):** keep
superseded source versions in the repository rather than overwriting them
— e.g. `analysis_v2_2_pilot.py` alongside `analysis_v2_2_confirmatory.py`
— and have each lock pin only the files it actually executed. GAL 2.3
will have at least three stages, so this must be right from the start.

---

## 8. Remaining limitations of the GAL 2.2 study

These are inherited from the study design and are not defects in its
execution. They constrain what GAL 2.3 can build on.

1. **Exploratory, not confirmatory.** 40 seeds. The permutation test's
   resolution at n=30 is bounded by the Monte Carlo floor; the exact
   values in this audit show the true resolution is far better, but the
   *design* remains underpowered for moderate effects.
2. **Single model family.** One 4B model, Q4_K_M. Nothing establishes
   that the ordering generalises.
3. **Synthetic generated tasks.** A fictional world; five task types from
   one generator.
4. **External memory, not weight learning.** No weights change anywhere.
5. **H3 is compound** — information quality plus information quantity
   (C holds 14 records including the 2 rejected claims; D holds 12).
6. **B and C are not budget-matched to D and E.** Equalising them would
   require truncating exactly the poisoned claims, which would select the
   outcome the experiment measures. The difference is reported, not
   trimmed.
7. **Marker semantics are read by the model.** `(REC)`, `(VER)`, `(REV)`,
   `(WDR)` are prompt labels. If the model does not understand them, the
   adaptive arm's advantage shrinks — a legitimate outcome.
8. **Within-seed task dependence** (§4.3) is not removed by seed-level
   pairing.
9. **The protocol changed mid-study** (Amendment A1). It was
   preregistered, selected by a criterion fixed in advance, applied only
   to already-observed seeds, budget-impact verified, and its
   primary-outcome invariance proven by test. The pilot data was retained
   unmodified. This is proper practice, but it is a deviation from a
   single-protocol study and must be disclosed in any write-up.
10. **The central question remains unresolved.** E vs D+ is Inconclusive at
    both n=30 (p=0.508) and n=40 (p=0.092), with the exact pooled p =
    0.0923. The pilot's +0.100 did not replicate (confirmatory +0.025).

---

## 9. What this audit establishes for GAL 2.3

**Established:**

* The GAL 2.2 data are trustworthy: complete, non-duplicated, failure-free,
  oracle-isolated, and every published statistic is reproducible from the
  raw records.
* The reported verdicts (H1–H4 Supported; H5 Inconclusive) are correct
  and were not manufactured by the analysis.
* The seed-as-unit design was correct and was the thing that prevented a
  false positive on the central question.
* The preregistration → lock → parent-chain → data lineage is intact and
  independently verifiable.

**Not established, and the reason GAL 2.3 exists:**

* Whether evidence governance produces a benefit independent of
  information quantity. This is the open question, and GAL 2.2 could not
  answer it.
* Anything about neural weight learning, multi-generation persistence,
  collective discovery, or emergent capability.

**Methodological carry-forward:**

| Carry-forward | Reason |
|---------------|--------|
| Exact DP permutation test at any n | Removes the Monte Carlo floor; validated against brute force and statsmodels |
| Seed as the experimental unit | Verified correct; task-level analysis would have produced a false positive |
| Per-stage locks with retained superseded source versions | Fixes the §7.1 reproducibility gap |
| Exact recorded token counts + explicit "equal tokens ≠ equal information" statement | Required by the GAL 2.3 budget controls |
| Pre-registered amendment procedure with a fixed selection criterion, already-observed seeds only, and tested primary-outcome invariance | The A1 procedure worked and should be reused |
| Per-task-type breakdown in every report | Arm A's aggregate accuracy is meaningless without it |

---

## 10. Reproducing this audit

```bash
# Deterministic; no model inference
.venv/bin/python -m gal_qwen.experiments.v4_corrected.audit.audit_gal22_independent

# The audit's Holm implementation against statsmodels
.venv/bin/python -m pytest gal_qwen/experiments/v4_corrected/tests/ -q
```

Outputs `reports/GAL_22_INDEPENDENT_AUDIT.json`. The audit is idempotent
and makes no model calls.
