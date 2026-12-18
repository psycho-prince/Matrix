# CMB Observational Research — Repository Progress Report

**Repository:** `psycho-prince/Matrix` — github.com/psycho-prince/Matrix
**Branch:** `research/cmb-scalar-spice-adapter-01`
**Status:** Scientific reproduction of the WMAP large-angle correlation statistic is complete; the Lambda-CDM significance calibration is running. No physical interpretation follows from this work.

This document is the authoritative status summary for the CMB observational track. It supersedes any earlier status table, including the one circulated in chat. Each claim below is backed by a document in `research/cmb-anomaly/` or by a CI run.

---

## 1. Correct GitHub repository

The repository is **`psycho-prince/Matrix`** — github.com/psycho-prince/Matrix. It is not quantumblue-web, PlanetIQ, or another project.

### CMB research branches

| Branch | Purpose | Status |
|---|---|---|
| `research/cmb-anomaly-milestone-01` | Gaussian-null simulation prototype, covariance and PCA diagnostics | Earlier work; superseded by the observational track |
| `research/cmb-observational-evidence-01` | Literature review, observational data acquisition and validation | Data acquired and validated |
| `research/cmb-scalar-spice-adapter-01` | Scalar estimator, tests, WMAP analysis, official PolSpice build | **Active — estimator gate closed, calibration running** |

The main work below spans the last two branches. They are separate branches, so not every file exists on both.

## 2. What is being investigated

Whether the unusual large-angular-scale patterns reported in WMAP and Planck observations are statistically robust, reproducible across independent data products, and distinguishable from ordinary ΛCDM cosmic variance, foregrounds, instrumental effects and estimator choices.

No multiverse, bubble-collision, cosmological-principle-violation or new-physics interpretation is assumed or supported. The work is evidence-first: reproduce the observational measurement, then calibrate its statistical significance.

### Main observational targets

1. Large-angle temperature correlation deficit — \(S_{1/2}\).
2. Low-multipole alignments, particularly quadrupole and octopole relationships.
3. Hemispherical power asymmetry.
4. The CMB Cold Spot.
5. Polarization counterparts to temperature anomalies.
6. Dependence and covariance between different anomaly statistics.

Priority is \(S_{1/2}\), because it has a well-documented methodological dispute in the literature.

## 3. Literature research — completed

`research/cmb-anomaly/observational-evidence-phase-1.md`

A literature review, not a new measurement. Established:

- Planck 2018 isotropy and statistics: temperature statistics broadly consistent with Gaussian statistically isotropic ΛCDM, while several previously reported large-scale anomalies are confirmed. The polarization analysis did not establish unambiguous counterparts to the temperature anomalies.
- \(S_{1/2} = \int_{-1}^{1/2} C(\theta)^2\,d(\cos\theta)\) measures squared temperature correlation above ~60°. Its numerical significance depends on the map, mask, monopole/dipole subtraction, estimator, missing-sky treatment, and the simulation and selection procedure. Direct cut-sky estimates and reconstructed full-sky estimates must be distinguished.
- WMAP and Planck releases observe substantially the same sky; their agreement is not a set of independent discoveries.
- Hemispherical asymmetry and the Cold Spot are established research subjects with unsettled explanations.
- Anomaly statistics share overlapping low-multipole information (Muir, Adhikari & Huterer 2018). Individual p-values must not be multiplied into a combined discovery.

**Research decision:** reproduce observational results first, then investigate significance. No speculative physical explanation before the measurements are established.

## 4. Observational methodology and acquisition planning

`observational-evidence-phase-2-methods.md`, `-phase-3-acquisition-register.md`, `-phase-5-cut-sky-reproduction-protocol.md`, `-phase-6-estimator-audit.md`

### WMAP data decision

- WMAP nine-year V-band temperature map
- WMAP KQ75y9 extended temperature analysis mask
- `wmap_band_imap_r9_9yr_V_v5.fits` (Nside 512, NESTED)
- `wmap_temperature_kq75_analysis_mask_r10_9yr_v5.fits` (Nside 1024, NESTED)

The mask is degraded to Nside 128 and thresholded at 0.8, the Planck Collaboration XXIII prescription that Copi et al. (2015) cite. Substituting a different mask would not automatically reproduce the published result.

### Published benchmark — now fixed on documentary grounds

| Case | Published \(S_{1/2}\) | Published p |
|---|---|---|
| WMAP V-band, no Doppler-quadrupole correction (Table 1) | 1281.8 µK⁴ | 0.101 % |
| WMAP V-band, DQ corrected (Table 2) | 1268.8 µK⁴ | 0.097 % |

**The target is the Table 1 uncorrected value.** This is established from Copi et al. (2015), "Lack of large-angle TT correlations persists in WMAP and Planck", MNRAS 449, 839 (arXiv:1310.3831), whose Table 1 is captioned "Smallness of \(S_{1/2}\) for maps without the DQ correction" and whose body lists "from WMAP: seven and nine-year W and V bands". The benchmark was fixed this way **before** any numerical comparison, so the agreement reported below is a test rather than a selection.

## 5. Observational data acquired and validated

GitHub Actions workflows acquire the official NASA LAMBDA data and validate the files.

| File | Bytes | SHA-256 |
|---|---|---|
| `data/cmb/wmap_dr5/wmap_band_imap_r9_9yr_V_v5.fits` | 25,174,080 | `5bc7a0dbad816b9ed0e0454a80f944b648232d9608794caf90828e0372ea52d6` |
| `data/cmb/wmap_dr5/wmap_temperature_kq75_analysis_mask_r10_9yr_v5.fits` | 100,670,400 | `90c61ff9b0a9ef69b047f1f0d0ab3e218ebe6724d68fa2e2fbcdc00c4564a084` |

FITS validation confirmed the structures, resolutions, pixel counts, mask values and retained sky fraction. After degrading the mask to Nside 128 and thresholding at 0.8, \(f_{\mathrm{sky}} = 0.6722463\), consistent with the paper's stated 0.67 for KQ75y9.

## 6. Scalar estimator, NaMaster cross-check and tests

- `research/cmb-anomaly/scalar_spice.py` — scalar-temperature cut-sky correlation estimator, inspired by the NASA LAMBDA Python port of PolSpice. Now validated against official PolSpice.
- `estimate_namaster_spin0()` — independent NaMaster spin-0 cross-check. A different estimator, so agreement is not equivalence.
- `tests/test_scalar_spice.py` — 4 passed, 1 skipped.
- `tests/test_polspice_runner.py` — 2 passed.
- `tests/test_polspice_validation.py` — 5 passed, including agreement against the official executable.

## 7. Official PolSpice v03-08-03 — built and validated

`research/cmb-anomaly/observational-evidence-phase-7-provenance-estimator-build-gate.md`

### Source provenance

The official IAP host does not respond from either the workstation or the CI runner. The authentic archive was recovered from the Internet Archive's capture of the official IAP URL:

| Property | Value |
|---|---|
| Official URL | `https://www2.iap.fr/users/hivon/software/PolSpice/ftp/PolSpice_v03-08-03.tar.gz` |
| Capture used | `https://web.archive.org/web/20250322180447id_/…` (200, `application/x-gzip`) |
| Size | 157,099 bytes |
| SHA-256 (our fingerprint) | `7fba193e1b9a0173af559ac0df314ab0e5e9b3aa1a5bb2ff123a5b7557c60f86` |
| SHA-1 base32 (our recomputation) | `37ZYBG62WOC3TGEU5BZ4YWKIQC3MCGWP` |
| Internet Archive payload digest | `37ZYBG62WOC3TGEU5BZ4YWKIQC3MCGWP` — **matches** |

**Stated precisely:** upstream publishes no checksum, so the SHA-256 is *our* fingerprint and must not be described as maintainer-verified. Authenticity rests on the Internet Archive payload-digest match plus the archive's embedded markers (`INSTALL` header `v03-08-03 (2024-09-18)`, `HISTORY` `version 3.83`, gzip mtime `Sep 18 2024`). The executable reports `3.8.3_DP`.

### Build

Upstream `CMakeLists.txt`, no source modifications. gfortran 11.4.0, CMake 3.28.3, HEALPix 3.83, libsharp 1.0.0-2, CFITSIO 4.0.0. Three blockers fixed:

1. Jammy's `healpix.pc` has **no `moddir` variable**, so the HEALPix `.mod` files were never on the Fortran include path.
2. `HEALPIXDATA` must be set or `init_system` aborts via a bare Fortran `STOP` — which **exits 0 while writing nothing**, so the failure was silent.
3. The `runner` context is unavailable in a job-level `env` block, so GitHub rejected the workflow file outright.

### Controlled comparison and benchmark — CI run `49382965751`

| Case | scalar \(S_{1/2}\) | official PolSpice \(S_{1/2}\) | rel. diff |
|---|---|---|---|
| synthetic (Nside 128, f_sky 0.6722463) | 5822.20893585152 | 5822.208863134033 | −1.25e−08 |
| WMAP V-band + KQ75y9 | 1281.7739680384036 | **1281.7742661626648** | 2.33e−07 |

Per-ell C_ℓ over ℓ = 2…100: max |Δ| = 6.11e−05 µK², RMSE = 2.89e−05 µK².

**Published benchmark reproduced:** 1281.774266 vs 1281.8 µK⁴ → abs −0.0257 µK⁴, rel **−2.01e−05 (0.002 %)**.

### Two defects found in our own comparison code

Both would have produced false science; both are fixed and regression-tested.

1. **Wrong integration interval.** The harness integrated \(S_{1/2}\) over the whole sphere instead of μ ∈ [−1, 0.5], inflating it ~14× and producing a spurious 1297 % disagreement between two estimators whose C_ℓ already agreed to ~1e−5. `scalar_spice.py` was correct; the harness was not.
2. **A regression test with no teeth.** The first version duplicated the harness arithmetic instead of calling it, so reintroducing the defect left every test green. It now calls `compare_case` directly; reintroducing the defect fails two tests.

### Methodological findings carried forward

- PolSpice requires map and mask at the same Nside (512 vs 1024 aborts).
- The paper applies **no** pixel-window, beam, deconvolution or apodization correction (zero occurrences of each term in its text), matching PolSpice's own defaults `-pixelfile NO` and `-beam NO`. The convention mattered: enabling the pixel-window correction would shift \(S_{1/2}\) by ~+0.7 %, roughly 350× the benchmark agreement. The pixel-window data files are in the HEALPix 3.83 source tarball CI already downloads.
- The mask correction amplifies the statistic, so the ΛCDM ensemble spans roughly 1e4–1e5 µK⁴ and the observed 1281.8 is a deep low-tail outlier.

## 8. Lambda-CDM calibration ensemble — executed

`research/cmb-anomaly/run_lcdm_calibration.py`, results in `observational-evidence-phase-8-lambda-cdm-calibration.md`, CI artifact `lcdm-calibration-s12`

Following Copi et al. (2015) and section 6 of the controlled-validation plan:

- Gaussian statistically isotropic ΛCDM skies generated directly at Nside 128 with modes only up to ℓmax = 100.
- The same mask downgrade and 0.8 threshold; same retained-sky monopole and best-fit dipole removal; the same estimator as the observed run.
- Empirical p = (1 + #{realizations with \(S_{1/2}\) ≤ observed}) / (N + 1) with binomial Monte Carlo uncertainty and running-p checkpoints.
- The paper used 10⁶ realizations of the Planck best-fitting ΛCDM model. The CAMB spectrum used here is exactly the call in `milestone01.py`, which the CMB milestone 01 CI workflow reproduces bit for bit (full-sky \(S_{1/2}\) = 11684.2127452991 µK⁴ in both).

A performance fix was required first: the estimator called `legval` once per multipole, each call rebuilding the Legendre basis — 83 % of runtime, 3182 ms per realization. Evaluating the basis once with `legvander` is numerically identical and **100× faster** (31.7 ms), which is what makes a 10⁶-realization ensemble tractable.

### Result

Four shards with distinct seeds, run across GitHub-hosted runners and the workstation, combined by pooling raw counts. Artifacts committed under `research/cmb-anomaly/calibration_results/`.

| Shard | Seed | Realizations | Count ≤ observed | p |
|---|---|---|---|---|
| 0 | 20261213 | 250,000 | 246 | 0.0988 % ± 0.0063 % |
| 1 | 20261214 | 250,000 | 252 | 0.1012 % ± 0.0063 % |
| 2 | 20261215 | 250,000 | 245 | 0.0984 % ± 0.0063 % |
| 3 | 20261216 | 250,000 | 246 | 0.0988 % ± 0.0063 % |
| **pooled** | — | **1,000,000** | **989** | **0.0990 % ± 0.0031 %** |
| published (Table 1) | — | 10⁶ | — | 0.101 % |

**Agreement with the published value: z = −0.636** — a difference of −0.0020 percentage points against a Monte Carlo uncertainty of 0.0031 percentage points. Statistically consistent, at the same ensemble size the paper used. The observed value lies below the 1st percentile of the distribution.

The five closing checks are recorded in section 3.1 of the Phase 8 report: the ensemble reaches 10⁶ across four shards with distinct seeds; every shard agrees on all twelve configuration fields (cosmology, spectrum validation, mask, estimator, and the rest); the pooled count and p-value are recomputed directly from the raw shard counts and match the merge tool to within 1e−15; the running p-value settles by N = 20,000 per shard and the shard counts are consistent with a common rate (chi-square = 0.000 on 3 dof); and the final p-value and uncertainty are recorded above.

The null spectrum is the Planck 2015 **temperature-only** best fit, which is the model the published ensemble is built from, and it is validated on every run: the acoustic peak of D_ℓ must sit at ℓ ≈ 220 and the implied sky rms must be near the published ~100 µK. This guard exists because the CMB's low-ℓ power is Doppler-quadrupole suppressed, so the acoustic peak is invisible in C_ℓ and a C_ℓ array read as D_ℓ looks plausible at ℓ = 2 while collapsing thereafter — which would silently produce a null distribution that is not the CMB.

## 9. Status table

| Research component | Status |
|---|---|
| Literature review | **Completed** |
| Observational methodology | **Documented** |
| WMAP V-band data acquisition | **Completed** |
| KQ75y9 mask acquisition | **Completed** |
| FITS metadata validation | **Passed** |
| SHA-256 validation | **Passed** |
| WMAP preprocessing code | **Implemented** |
| Scalar correlation estimator | **Implemented and validated against official PolSpice** |
| NaMaster cross-check | **Implemented** |
| Controlled tests | **Passed** |
| Official PolSpice source acquisition | **Completed, provenance verified** |
| Official PolSpice compilation | **Completed** |
| Controlled official comparison | **Completed — passed** |
| Corrected WMAP execution | **Completed** |
| Published WMAP benchmark reproduction | **Completed — 0.002 %** |
| WMAP DQ-correction lineage | **Resolved from the paper** |
| Pixel-window / beam convention | **Resolved from the paper** |
| Lambda-CDM significance calibration | **Executed — p = 0.0990 % ± 0.0031 % (N = 1,000,000); z = −0.636 vs published 0.101 %** |
| S₁/₂ decomposition (power vs cross-terms) | **Completed — 63.2 % of the deficit is missing power** |
| Joint treatment of correlated anomaly statistics | **Completed — N=30,000 local + N=10,000 CI; evidence carried by S₁/₂ alone, low-l variance is r = +0.675 with it; joint p is a BOUND at the resolution floor, not a measurement** |
| Published quadrupole-octopole axis | **Implemented and validated — `qo_axis.py`, reproduced to 1e-15 vs healpy** |
| Planck independent cross-check | **Not started** |
| Other anomalies (alignments, asymmetry, Cold Spot) | **Partially — hemispherical asymmetry measured (p = 45.2 %, not anomalous); QO alignment measured at 11.77° but not calibratable on the raw map** |
| Physical interpretation | **Not started — and not implied** |

## 10. What is NOT established

- That the anomaly has a new independently measured p-value *(now measured: 0.0990 % ± 0.0031 % at N = 1,000,000, statistically consistent with the published 0.101 % at the same ensemble size)*.
- That the same anomaly is independently reproduced using Planck data.
- That the anomaly is evidence of new physics.
- That any anomaly is caused by bubble collisions or another multiverse-related mechanism.
- That the anomaly family is jointly significant. The joint treatment (Phase 8 §3.3) shows the opposite: the low-multipole variance is 67.5 % correlated with S₁/₂ and is largely the same measurement, the hemispherical asymmetry shows no anomaly (p = 45.2 %), and the quadrupole-octopole alignment is measured but cannot be calibrated against a pristine ensemble on the foreground-contaminated raw map. The evidence is carried by S₁/₂ alone.

The WMAP \(S_{1/2}\) benchmark has been reproduced. A reproduced benchmark is a **methodological** result: it shows the analysis pipeline is correct. It is not, by itself, a statement about the Universe.

## 11. Recommended next execution sequence

1. **Complete the Lambda-CDM calibration ensemble** at 10⁶ realizations and record the final empirical p-value with convergence checks. *(Done: p = 0.0990 % ± 0.0031 % at N = 1,000,000, with five closing checks recorded in Phase 8 §3.1.)*
2. **Acquire and analyse Planck data** — PR3/PR4 temperature maps, masks and beams, with a manifest recording filenames, release, units, Nside, beam, mask and checksums; the same preprocessing and estimator.
3. **Treat the Planck result as an independent data product**, not as a second value to compare for closeness.
4. **Obtain a foreground-cleaned WMAP map** if the quadrupole-octopole alignment is to enter a calibrated joint treatment. The raw LAMBDA V-band product is foreground-dominated at ℓ = 2, 3; the published analyses use the Tegmark et al. cleaned map, which this repository does not have.
5. **Do not** introduce multiverse explanations or publish an anomaly significance beyond what the calibrated null supports. The calibrated 0.099 % tail is a statement about one pre-specified statistic on one map; it is not a global significance for the anomaly family, and it says nothing about the physical origin.

## 12. Repository navigation

| Resource | Path |
|---|---|
| CMB research directory | `research/cmb-anomaly/` |
| Joint anomaly statistics | `research/cmb-anomaly/joint_anomaly_statistics.py` |
| Published quadrupole-octopole axis | `research/cmb-anomaly/qo_axis.py` |
| CMB README | `research/cmb-anomaly/README.md` |
| Literature review | `research/cmb-anomaly/observational-evidence-phase-1.md` |
| Provenance, build, comparison, benchmark | `research/cmb-anomaly/observational-evidence-phase-7-provenance-estimator-build-gate.md` |
| Lambda-CDM calibration | `research/cmb-anomaly/observational-evidence-phase-8-lambda-cdm-calibration.md` |
| Controlled validation plan | `research/cmb-anomaly/official-polspice-controlled-validation-plan.md` |
| Implementation history | `research/cmb-anomaly/scalar-spice-adapter-implementation-note.md` |
| WMAP data | `data/cmb/wmap_dr5/` |
| Scalar estimator | `research/cmb-anomaly/scalar_spice.py` |
| PolSpice driver | `research/cmb-anomaly/polspice_runner.py` |
| Paired validation | `research/cmb-anomaly/run_polspice_validation.py` |
| Calibration ensemble | `research/cmb-anomaly/run_lcdm_calibration.py` |
| Tests | `tests/test_scalar_spice.py`, `tests/test_polspice_runner.py`, `tests/test_polspice_validation.py` |
| PolSpice build workflow | `.github/workflows/build-polspice.yml` |
| WMAP preparation workflow | `.github/workflows/run-wmap-preparation.yml` |
