# CMB anomaly research — observational track

This directory holds the CMB observational-research track. The cut-sky
large-angle correlation statistic S_{1/2} is computed on the acquired
WMAP nine-year V-band map with the KQ75y9 analysis mask, using the
official upstream PolSpice v03-08-03 estimator.

## What is established

- The official PolSpice v03-08-03 source archive is obtained from a
  provenance-verified source and built in CI.
- The official executable and this repository's independent scalar
  estimator agree on the WMAP V-band + KQ75y9 statistic to 2.3e-07
  relative, and the official value reproduces the published
  Copi et al. (2015) Table 1 benchmark of 1281.8 uK^4 to 0.002 percent.
- A matched Lambda-CDM calibration ensemble gives the empirical tail
  probability.

## Documents

| File | Contents |
|---|---|
| `observational-evidence-phase-1.md` | Literature review of the large-angle anomalies |
| `observational-evidence-phase-2-methods.md` | Observational methodology requirements |
| `observational-evidence-phase-3-acquisition-register.md` | Data acquisition plan and lineage |
| `observational-evidence-phase-5-cut-sky-reproduction-protocol.md` | Cut-sky reproduction protocol |
| `observational-evidence-phase-6-estimator-audit.md` | Estimator implementation audit (historical) |
| `observational-evidence-phase-7-provenance-estimator-build-gate.md` | Source provenance, official build, controlled comparison, benchmark |
| `observational-evidence-phase-8-lambda-cdm-calibration.md` | Lambda-CDM calibration ensemble and empirical p-value |
| `official-polspice-controlled-validation-plan.md` | Controlled validation protocol and its outcome |
| `scalar-spice-adapter-implementation-note.md` | Implementation history, including the estimator audit trail |

## Code

| File | Purpose |
|---|---|
| `scalar_spice.py` | Independent scalar cut-sky correlation estimator and WMAP preparation |
| `polspice_runner.py` | Driver for an installed official PolSpice executable |
| `run_polspice_validation.py` | Paired synthetic and WMAP comparison of both estimators |
| `run_lcdm_calibration.py` | Lambda-CDM calibration ensemble and empirical p-value |
| `validate_wmap_fits.py` | FITS structure and mask validation |

## Running

The estimator and calibration ensemble require `numpy`, `scipy`, `healpy`,
`astropy` and `camb` (see `requirements.txt`). GitHub Actions runs the
same pipelines and uploads the outputs as artifacts.

## Scope

This is an observational reproduction and statistical calibration track.
It is not a Planck data replication, not a claim of new physics, and not
evidence for bubble collisions or a multiverse. A reproduced benchmark is a
methodological result; the anomaly significance is reported separately and
no physical interpretation follows from either.
