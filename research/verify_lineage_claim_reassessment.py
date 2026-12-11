"""Verify GAL_2.3_LINEAGE_CLAIM_REASSESSMENT.md against source artefacts.

Every number in the reassessment document is recomputed here from the
raw ledger or read from the source artefact it claims to cite. A
document that asserts numbers no artefact supports is the failure mode
this catches.

No model inference.

Run:
    .venv/bin/python research/verify_lineage_claim_reassessment.py
"""

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from gal_qwen.experiments.v4_corrected.gal23.analysis_runner import (
    LEDGER_PATH,
    compute_aggregate,
    load_ledger,
)


def normalise(path):
    """Strip markdown emphasis, blockquote marks and collapse whitespace."""
    raw = Path(path).read_text(encoding="utf-8")
    txt = re.sub(r"^\s*>\s?", "", raw, flags=re.M)
    txt = re.sub(r"\*\*(.+?)\*\*", r"\1", txt, flags=re.S)
    txt = re.sub(r"\*(.+?)\*", r"\1", txt, flags=re.S)
    txt = re.sub(r"`([^`]+)`", r"\1", txt)
    return raw, re.sub(r"\s+", " ", txt)


DOC = REPO / "research/GAL_2.3_LINEAGE_CLAIM_REASSESSMENT.md"
raw, flat = normalise(DOC)

failures = []
checks = 0


def check(label, condition, detail=""):
    global checks
    checks += 1
    if condition:
        print(f"  PASS  {label}")
    else:
        print(f"  FAIL  {label} :: {detail}")
        failures.append(label)


def has(*phrases):
    return all(p in flat for p in phrases)


records = load_ledger(LEDGER_PATH)
agg = compute_aggregate(records)
snap = json.loads((REPO / ("gal_qwen/experiments/v4_corrected/gal23/results/"
                           "PAUSED_STATE_SNAPSHOT.json")).read_text())

ANSWERABLE = ("direct_recall", "group_inheritance",
               "transfer_generalization", "adaptation_probe",
               "conflict_resolution", "stale_assertion_probe")
seeds = sorted({r["seed"] for r in records})
F = "F_verified_plus_raw_successor"
G = "G_verified_plus_matched_reconciled"


def acc(s, a):
    rr = [r for r in records if r["seed"] == s and r["arm"] == a
          and r["task_type"] in ANSWERABLE and r["result_status"] == "scored"]
    return sum(r["correct"] for r in rr) / len(rr)


print("=" * 76)
print("VERIFYING THE REASSESSMENT DOCUMENT (markdown-normalised)")
print("=" * 76)

print("\n[1] Structure -- all seven required sections")
for s in ("## 1. The five independent reasons",
          "## 2. The corrected BAM citation",
          "## 3. The provenance-aware LLM paper",
          "## 4. The unresolved Boutilier reference",
          "## 5. Claim-by-claim prior-art matrix",
          "## 6. A redesigned ancestry manipulation",
          "## 7. A new Gate 1 mathematical specification"):
    check(f"present: {s[:46]}", s in raw)

print("\n[2] Reason 1 -- recomputed from the raw ledger")
h3 = [acc(s, G) - acc(s, F) for s in seeds]
check("H3 effect recomputes to +0.0667",
      abs(sum(h3) / len(h3) - 0.06666666666666667) < 1e-12, sum(h3) / len(h3))
check("document states +0.0667", "+0.0667" in flat)

agree = disagree = 0
for s in seeds:
    for t in ANSWERABLE + ("unanswerable",):
        fr = [r for r in records if r["seed"] == s and r["arm"] == F
              and r["task_type"] == t]
        gr = [r for r in records if r["seed"] == s and r["arm"] == G
              and r["task_type"] == t]
        if fr and gr:
            same = fr[0]["correct"] == gr[0]["correct"]
            agree += same
            disagree += not same
check(f"task-level disagreements = 4 of 35 (got {disagree}/{agree+disagree})",
      disagree == 4 and agree + disagree == 35, f"{disagree}/{agree+disagree}")
check("document states '4 of 35'", "4 of 35" in flat)

for arm, tag in ((F, "F"), (G, "G")):
    st = [r for r in records if r["arm"] == arm
          and r["task_type"] == "stale_assertion_probe"]
    rate = sum(0 if r["correct"] else 1 for r in st) / len(st)
    check(f"{tag} stale-assertion rate recomputes to 0.400",
          abs(rate - 0.4) < 1e-12, rate)
check("document states 0.400 vs 0.400", has("0.400 vs 0.400"))
check("H4 effect exactly 0.0000",
      agg["primary"]["H4"]["mean_difference"] == 0.0)
check("H5 effect exactly 0.0000",
      agg["primary"]["H5"]["mean_difference"] == 0.0)
check("document states exactly 0.0000", has("exactly 0.0000"))
check("ledger: 245 records, all scored",
      len(records) == 245
      and {r["result_status"] for r in records} == {"scored"})
check("document states 245 evaluations", has("245 evaluations"))

print("\n[3] Section 2 -- corrected BAM citation, error recorded")
check("correct arXiv id present", "2202.02405" in flat)
check("the ORIGINAL error is recorded", "2103.04440" in flat)
check("error identified as astrophysics",
      has("Tidal Streams", "dwarf galaxies"))
check("error recorded rather than silently fixed", has("rather than silently"))
check("correct title + authors + venue",
      has("BAM: Bayes with Adaptive Memory", "Nassar", "Brennan",
          "Lowrey", "ICLR"))
check("posterior form present", has("w_{t,j}"))
check("'revisiting similar states' quote present",
      has("revisiting similar states"))

print("\n[4] Section 3 -- the direct competitor")
check("arXiv:2610.13008 present", "2610.13008" in flat)
check("labelled a DIRECT competitor", has("direct competitor"))
check("the training-based contrast is stated", has("training objective"))
check("the marker-only contrast is stated", has("Prompt markers only"))
check("same model family noted", has("Qwen3-4B"))
check("the key quote present", has("rather than report count"))
check("framed as a training-free ablation", has("training-free ablation"))
for cite in ("2606.22030", "2610.12788", "2609.17695", "2606.06240",
             "2610.06192"):
    check(f"companion paper {cite} present", cite in flat)

print("\n[5] Section 4 -- the unresolved reference")
check("Boutilier named", "Boutilier" in flat)
check("marked UNRESOLVED and NOT VERIFIED", has("UNRESOLVED", "NOT VERIFIED"))
check("explicitly NOT asserted to exist", has("NOT ASSERTED TO EXIST"))
check("verification attempts recorded",
      has("Crossref", "OpenAlex", "anti-bot"))
check("the honest absence statement is present", has("not that none exists"))
check("the other unresolved items are listed",
      has("Yin, Jiang & Karger", "Moral Uncertainty", "Beppu"))
check("Family 4 marked not completed", has("Family 4", "NOT COMPLETED"))
check("a resolution obligation is stated", has("Gate 2 blocker"))

print("\n[6] Section 5 -- the prior-art matrix")
for status in ("ESTABLISHED", "PREEMPTED", "OPEN", "OPEN-NARROW"):
    check(f"status {status} used", status in flat)
check("C24 states the joint-decision residual",
      has("retention set, dependency model, verification targets"))
check("C25 records the F/G claim as preempted", "C25" in flat)
check("BAM+dependency analysis flagged provisional", has("provisional"))
check("matrix covers all four axes",
      has("Ancestry", "Budget", "Generations"))

print("\n[7] Section 6 -- the redesigned ancestry manipulation")
check("new arm pair named", has("Arm P", "Arm Q"))
check("manipulates copy structure", has("copy structure"))
check("full-record cost stated as measured", has("11 tokens"))
check("nine three-token candidates stated", has("Nine candidates"))
for m in ("(CPY)", "(IND)", "(CFR)", "(DRV)", "(FRM)", "(SRC)", "(TRN)", "(RLY)"):
    check(f"marker {m} listed", m in flat)
check("the 2-token counter-example recorded", has("(-)", "2 tokens"))
check("it is explicitly excluded", has("excluded"))
check("control table present", has("Identical facts", "Identical token budget"))
check("new task types specified", has("R1", "R2", "R3"))
check("known limits stated",
      has("still prompt-level", "does not touch the budget axis"))
check("a new preregistration is required", has("new preregistration"))

print("\n[8] Section 7 -- the Gate 1 specification")
for g in ("G1.1", "G1.2", "G1.3", "G1.4", "G1.5", "G1.6", "G1.7", "G1.8"):
    check(f"{g} deliverable present", g in flat)
check("the double-counting test is the keystone", has("keystone"))
check("G1.2 requires k copies == one observation",
      has("copies of one observation yield the same posterior as one "
          "observation"))
check("separate budgets required", has("separate constraints"))
check("Gate 1 marked OUTSTANDING", has("OUTSTANDING"))
check("authorisation table present", has("What is authorised now"))
check("the 60-seed run is explicitly not authorised",
      has("60-seed confirmatory run as preregistered"))

print("\n[9] Section 8 -- preserved state")
check("prereg hash matches the snapshot",
      snap["artifacts"]["preregistration"]["sha256"] in flat)
check("lock hash matches the snapshot",
      snap["artifacts"]["gal23_lock"]["sha256"] in flat)
check("245 live records stated",
      snap["live_ledger_state"]["n_records"] == 245 and "245 records" in flat)
check("63 quarantined stated",
      snap["quarantined_ledger_state"]["n_records"] == 63
      and "63 records" in flat)
check("full run not started", has("Not started"))
check("no-breakthrough disclaimer",
      has("No claim of a breakthrough is made or implied"))

print("\n[10] Cross-document consistency")
for other in ("research/GAL_PRIOR_ART_COMPARISON_V2.md",
              "research/GAL_NOVELTY_ASSESSMENT_V1.md",
              "research/GAL_23_GO_NO_GO_DECISION.md"):
    _, oflat = normalise(REPO / other)
    name = other.split("/")[-1]
    check(f"{name} carries the corrected BAM id", "2202.02405" in oflat)
    check(f"{name} has no stale 0.600 stale-rate claim",
          "0.600 vs 0.600" not in oflat
          and "stale-assertion rates (0.600)" not in oflat)
    check(f"{name} has no '3 of 28' claim", "3 of 28" not in oflat)

print("\n[11] Internal consistency of the go/no-go heading")
_, oflat = normalise(REPO / "research/GAL_23_GO_NO_GO_DECISION.md")
check("go/no-go heading says FIVE reasons (it lists five)",
      "Why: five independent reasons" in oflat, "heading still says four")
check("go/no-go section 2.5 exists", "2.5 A fifth, structural reason" in oflat)

print()
print("=" * 76)
print(f"{checks - len(failures)}/{checks} checks passed")
if failures:
    print("FAILURES:")
    for f in failures:
        print(f"  - {f}")
print("=" * 76)
sys.exit(1 if failures else 0)
