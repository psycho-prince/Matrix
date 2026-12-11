# GAL Protocol 2.2 — Corrected Five-Arm Architecture

**Status:** implemented, 85 deterministic tests passing, one real five-arm
smoke test executed against Qwen3:4B via Ollama.

**Location:** `gal_qwen/experiments/v4_corrected/`
**Entry point:** `run_experiment_v4_corrected.py`
**Results:** `gal_qwen/experiments/results/v4corrected_seed<SEED>_<RUN_ID>.json`

The legacy v3 runner, the current v4 runner and `run_experiment.py` are
untouched and remain as audit artifacts.

---

## 1. Why this exists

An independent audit of the v4 runner found six defects. Three were fatal:

| # | Defect | Consequence |
|---|--------|-------------|
| 1 | All five arms sent an identical prompt | The five arms could not test anything |
| 2 | `evaluation.get("ground_truth")` used as the scoring oracle, with the tasks read from a different key | Zero tasks per arm, and the answer key was not the private oracle |
| 3 | `completion_rate = (valid + empty + infra) / total` | Always 1.0 by construction |

Two further defects were found during the audit of the v3/v4 stack:

| # | Defect | Consequence |
|---|--------|-------------|
| 4 | `generator_v3` never sets `verified=True` on any claim | Arm D and Arm E inherited **nothing** — `_build_verified_context` returned `"No independently verified claims available."` |
| 5 | `fact_id` values embed answer words (`acq_Zorvium_dense_2`) | The v3 leakage auditor reported **8 actual leaks** on seed 7300 — the protocol's own acceptance criterion was failing |

And one operational defect was found by live inference:

| # | Defect | Consequence |
|---|--------|-------------|
| 6 | Qwen3 is a *thinking* model; `message.content` stays empty while all tokens go to `message.thinking` | Every historical run produced 100% empty responses. `think=False` fixes it |

---

## 2. Architecture

### 2.1 Independent generator — `dataset.py`

Produces four splits plus a held-out task set, deterministically from a seed:

| Split | Contents |
|-------|----------|
| `acquisition` | raw generation-0 observations |
| `verification` | candidate claims + independent verification result (accepted **and** rejected) |
| `successor_environment` | generation-1 observations: `supersedes`, `invalidates`, `confirms` |
| `tasks` | model-facing questions — **never** contain an answer |
| `scoring_oracle` | private answer key, joined by `task_id` only, after inference |

Identifiers are opaque content hashes (`F000-443fc300`), not answer-bearing
strings. A SHA-256 manifest covers every split.

### 2.2 Five independent arms — `arms.py`

Each arm is defined by exactly one thing: **which memory it holds**.

| Arm | Memory |
|-----|--------|
| `A_no_persistence` | nothing — a fresh successor with no inherited context |
| `B_static_retrieval` | raw acquisition records retrieved verbatim, no verification, no generation boundary |
| `C_naive_copying` | every candidate claim copied verbatim, **including rejected ones** |
| `D_gal_verified_inheritance` | only independently verified claims, frozen at the generation-0 snapshot |
| `E_gal_adaptive_inheritance` | verified claims reconciled against generation-1 observations |

The instruction block is byte-identical across arms. Only the memory block
varies. That is what makes memory the single independent variable.

### 2.3 Memory engine — `memory.py`

Implements the generation-1 state transition the old runner never had:

| Decision | Trigger |
|----------|---------|
| `retained` | no successor observation touched the claim |
| `revised` | a `supersedes` observation replaced the value |
| `invalidated` | an `invalidates` observation withdrew it with no replacement |
| `rejected` | failed independent verification — never inherited |

Every decision carries a reason, the source and custodian generation, and a
provenance chain. The generation-0 store is never mutated by adaptation.

**This is the D/E distinction.** Arm D inherits the generation-0 snapshot
verbatim and never sees a revision. Arm E reconciles against the successor
environment and therefore can answer questions about changed facts *and*
abstain where no value remains.

### 2.4 Independent evaluator — `metrics.py`

Two scoring methods, reported separately and never merged:

* `exact_match` — normalized response equals a canonical oracle answer
* `semantic_containment` — the answer appears as a whole-word span

Model performance and system reliability are kept apart:

| Metric | Definition |
|--------|------------|
| `exact_match_accuracy` | correct / valid non-empty responses |
| `response_completion_rate` | valid non-empty responses / intended tasks |
| `empty_response_rate` | empty responses / intended tasks |
| `unparseable_response_rate` | non-empty but unreadable responses / intended tasks |
| `infrastructure_failure_rate` | infrastructure failures / intended tasks |

Task accounting identity:

```
valid + unparseable + empty + infrastructure + unattempted == intended
```

A **per-task-type breakdown** is mandatory. Without it an arm with no memory
scores 1.0 on the unanswerable task by abstaining, which masks its failure on
every task where memory actually helps.

### 2.5 Immutable records — `persistence.py`

* Fresh UUID4 run ID per run.
* Files written with exclusive create (`x` mode) — a run **cannot** overwrite
  an earlier run's evidence; it raises `ResultWriteError` instead.
* Filename carries both seed and run ID.

---

## 3. Validation sequence

Stages 1–5 are hard gates. No model inference may run until they pass.

| Stage | Test file | Checks |
|-------|-----------|--------|
| 1 | `tests/test_dataset_integrity.py` | determinism, split integrity, manifest hashes, opaque IDs, task-type coverage |
| 2 | `tests/test_memory_engine.py` | inherit/verify/adapt semantics, decision log, immutability |
| 3 | `tests/test_arm_differences.py` | all five contexts pairwise distinct; D excludes rejected claims; E carries revisions |
| 3b | `tests/test_oracle_leakage.py` | no answer key reachable from model-facing material; auditor detects injected leaks |
| 4 | `tests/test_metrics.py` | metric arithmetic with controlled outcomes; correct denominators |
| 5 | `tests/test_persistence.py` | unique run IDs, exclusive-create writes, no clobbering |
| 6 | `tests/test_runner.py`, `tests/test_structured_output.py` | identical inference params across arms, identical task lists, status accounting, structured output, per-task-type reporting |

```
.venv/bin/python -m pytest gal_qwen/experiments/v4_corrected/tests/ -q
```

---

## 4. Smoke test result (seed 7300, Qwen3:4B, real inference)

25 intended evaluations, 25 completed. 0 empty, 0 unparseable, 0
infrastructure failures.

| Arm | exact match | completion | direct | group | transfer | adaptation | unanswerable |
|-----|-------------|-----------|--------|-------|----------|------------|--------------|
| A no persistence | 0.20 | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | **1.00** |
| B static retrieval | 0.60 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 |
| C naive copying | 0.40 | 1.00 | 0.00 | 1.00 | 1.00 | 0.00 | 0.00 |
| D verified inheritance | 0.60 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 |
| E adaptive inheritance | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | **1.00** | **1.00** |

What this single seed shows, and what it does not:

* **The arms are genuinely different.** C is poisoned by the rejected claim it
  copies (direct recall 0.00 vs D's 1.00). D cannot answer the adaptation
  probe because it never saw the successor environment. E can, and it
  abstains correctly where the value was withdrawn.
* **Arm A's aggregate is inflated by abstention.** Its 0.20 is entirely the
  unanswerable task. Without the per-task-type breakdown this arm would look
  like it had some capability. This is exactly the measurement trap the
  protocol was designed to expose.
* **D ties B (0.60 vs 0.60).** Verified inheritance did not beat static
  retrieval on this seed. The experiment is still able to lose, which is the
  point.
* **This is one seed.** It is an engineering record, not a statistical
  conclusion. No superiority claim is made or supported.

---

## 5. Reproducing

```bash
# stages 1-5, no model calls
.venv/bin/python -m pytest gal_qwen/experiments/v4_corrected/tests/ -q

# dataset + leakage audit only
.venv/bin/python run_experiment_v4_corrected.py --seed 7300 --dry-run

# one real five-arm run
.venv/bin/python run_experiment_v4_corrected.py --seed 7300

# multiple seeds
.venv/bin/python run_experiment_v4_corrected.py --seed 7300 --seed 7301 --seed 7302
```

Inference settings are frozen in `InferenceConfig` and are identical for
every arm: `temperature=0.0`, `repeat_penalty=1.0`, `num_predict=128`,
`top_p=1.0`, `seed=42`, `think=False`, structured JSON output.

---

## 6. Next step

The 10-seed exploratory pilot (250 intended model evaluations):

```bash
.venv/bin/python run_experiment_v4_corrected.py \
    --seed 7300 --seed 7301 --seed 7302 --seed 7303 --seed 7304 \
    --seed 7305 --seed 7306 --seed 7307 --seed 7308 --seed 7309
```

At roughly 8 seconds per evaluation this is about 35 minutes of wall clock.

The primary outcome must be pre-registered before the pilot is read. The
current protocol collects enough to compute it — paired per-seed differences
in `exact_match_accuracy` — but the analysis script is deliberately **not**
written yet, so that the outcome is fixed before the data is seen.

---

## 7. Preserved artifacts

Nothing in the following was modified:

* `gal_qwen/experiments/five_arm_runner.py` (v1) and its `.backup.orig`
* `gal_qwen/experiments/five_arm_runner_v3*.py` and their `.bak` files
* `gal_qwen/experiments/v4/five_arm_runner_v4.py` and its tests
* `gal_qwen/datasets/generator*.py`, `leakage_auditor*.py`, `validation_v3.py`
* `run_experiment.py`

Pre-existing failures in `tests/` (missing `numpy` in the venv) and in
`gal_qwen/tests/test_dataset_splits.py` (the v1 generator's own leakage
checks) are unrelated to this implementation and were present before it.
