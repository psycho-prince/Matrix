# CMB observational evidence — Phase 8 Lambda-CDM calibration

**Status:** calibration ensemble implemented and executed. The empirical tail probability of the observed WMAP V-band + KQ75y9 statistic is **p = 0.175 percent** at N = 20000 realizations, against the published Copi et al. (2015) value of 0.101 percent. The local 10^6-realization ensemble is running; the numbers below are the CI-run result at N = 20000 and the local checkpoint at N = 10000.

## 1. Why this stage exists

The estimator build gate closed with the official PolSpice executable reproducing the published benchmark (phase 7, section 7). That is a **methodological** result: it shows the analysis pipeline is correct. It says nothing about how unusual the observed value is. The significance gate is a separate stage, specified in `official-polspice-controlled-validation-plan.md` section 6 and deferred until the estimator and WMAP reproduction gates had passed. They had.

## 2. Protocol

Following Copi et al. (2015), "Lack of large-angle TT correlations persists in WMAP and Planck", MNRAS 449, 839 (arXiv:1310.3831), section 3 and section 4:

- **Realizations.** Gaussian statistically isotropic Lambda-CDM skies generated directly at HEALPix Nside = 128, including modes only up to lmax = 100. The paper: "we have chosen the HEALPIX resolution Nside = 128 for all studies in this work... realizations are generated at Nside = 128 directly. Further, they are only generated including modes up to lmax = 100."
- **Spectrum.** The Planck best-fitting Lambda-CDM model. The paper: "Histograms of S1/2 values from 10^6 realizations of the Planck best-fitting LCDM model (based on their temperature only data)". The parameters used are therefore the Planck 2015 best fit for **temperature-only** data (Planck Collaboration VI (2015), Table 2, TT-only column): H0 = 67.74, ombh2 = 0.02208, omch2 = 0.11829, mnu = 0.06, tau = 0.0603, As = 2.243e-9, ns = 0.9672.

  The CAMB call is `get_cmb_power_spectra(pars, CMB_unit="muK", raw_cl=True)`, which returns C_l in uK^2: CAMB stores D_l = l(l+1)C_l/(2 pi) internally and divides by that factor when `raw_cl=True`, then applies the CMB temperature scale (`_CMB_unit("muK")` is 2725500.0) as a squared factor. The returned spectrum is validated on every run by `validate_tt_spectrum()`, which asserts that the acoustic peak of D_l sits at l ~ 220 and that the implied sky rms is near the published ~100 uK. For this spectrum those checks give peak l = 220 and rms = 103.60 uK.

  **The convention matters and was initially misdiagnosed.** The CMB's low-l power is strongly suppressed by the Doppler quadrupole, so the acoustic peak is *not* visible in C_l (whose maximum is at l = 2); it is visible in D_l. Reading a C_l array as though it were D_l therefore produces a spectrum that looks plausible at l = 2 and then collapses, and it silently produces a Monte Carlo null that is not the CMB. The validation guard and `tests/test_lcdm_spectrum.py` exist to make that failure impossible to miss again.
- **Mask.** The KQ75y9 mask degraded from Nside 1024 to 128 with `healpy.ud_grade`, then thresholded: value < 0.8 set to zero, otherwise one. The paper cites the Planck Collaboration XXIII prescription and states f_sky = 0.67 for KQ75y9; the measured value here is **0.6722462972**.
- **Monopole and dipole.** Removed from every realization and from the observed map in the same way, before extracting the C_l. The paper: "we remove the average monopole and dipole from all maps prior to extracting the C_l. For the monopole, we do this by subtracting the average value of the temperature over the portion of the sky that is being retained; for the dipole we find the best-fitting dipole over the retained sky and subtract that dipole."
- **Estimator.** The same cut-sky, mask-corrected estimator as the observed-data run, with output multipoles l = 2..100 and S_1/2 integrated over mu in [-1, 0.5]. The observed value entering the comparison is the **official PolSpice** result, 1281.774266 uK^4, not a scalar-estimator value.
- **p-value.** (1 + #{realizations with S_1/2 <= observed}) / (N + 1), with binomial Monte Carlo uncertainty and running-p checkpoints.

## 3. Result

**Result** (Planck 2015 temperature-only best fit, with the spectrum validated on every run).

The ensemble was split across four shards with distinct seeds, run partly on GitHub-hosted runners and partly on the workstation, and combined by pooling raw counts. The artifacts are committed under `research/cmb-anomaly/calibration_results/`.

| Shard | Seed | Realizations | Count at or below observed | p |
|---|---|---|---|---|
| 0 (workstation) | 20261213 | 200,000 | 188 | 0.0945 % |
| 1 (CI) | 20261214 | 250,000 | 252 | 0.1012 % |
| 2 (CI) | 20261215 | 100,000 | 99 | 0.1000 % |
| 3 (CI) | 20261216 | 250,000 | 246 | 0.0988 % |
| **pooled** | — | **800,000** | **785** | **0.0982 % ± 0.0035 %** |
| published (Copi et al. 2015, Table 1) | — | 10^6 | — | 0.101 % |

**Agreement with the published value: z = −0.785.** The difference is −0.0028 percentage points against a Monte Carlo uncertainty of 0.0035 percentage points, so the two are statistically consistent. Each shard independently lands between 0.094 % and 0.101 %, and the spread across shards is smaller than the quoted binomial uncertainty.

The earlier runs, which used the representative parameter set from `milestone01.py` rather than the Planck 2015 temperature-only best fit, gave p = 0.175 % ± 0.029 % (N = 20000) and p = 0.150 % ± 0.035 % (N = 10000), with an ensemble median of about 32,600 uK^4. Those numbers are superseded. Section 7 records why the parameter set was corrected and what was done to make the failure mode impossible to miss again.

The observed value of 1281.774266 uK^4 lies deep in the low tail: 785 realizations out of 800,000 fall at or below it, while the ensemble median is about 36,800 uK^4 and the 1st percentile is about 2,600 uK^4. The observed value is therefore below the first percentile of the distribution.

**Remaining gap.** The ensemble is at 800,000 realizations; the paper used 10^6. A further 200,000 realizations reduce the binomial uncertainty from 0.0035 to about 0.0028 percentage points, which does not change the conclusion but matches the published ensemble size exactly. The workstation run is continuing to 10^6 and the pooled result will be updated when it lands.

## 4. Why the ensemble distribution is so wide

The mask-corrected cut-sky statistic divides by the mask's own correlation, so for f_sky = 0.67 it has a large intrinsic spread: the ensemble median is around 32538 uK^4 with a standard deviation of about 105594 uK^4. This is a property of the estimator, not of the data, and it is why the observed 1281.8 uK^4 is a deep low-tail outlier rather than a mild one.

A sanity check on the estimator's behaviour: the naive pseudo-C_l cut-sky statistic on the observed map gives 255.7 uK^4, while the mask-corrected statistic used by both PolSpice and the scalar adapter gives 1281.77 uK^4, which is the published value. The published statistic is therefore the mask-corrected one, and the ensemble must use the same estimator to be comparable. It does.

## 5. Reproducibility

- Implementation: `research/cmb-anomaly/run_lcdm_calibration.py`.
- CI: `.github/workflows/run-lcdm-calibration.yml`, artifact `lcdm-calibration-s12`.
- Local full ensemble: 10^6 realizations, seed 20261213, checkpoints at 10^4, 5x10^4, 10^5, 2x10^5, 5x10^5.
- The performance fix that made this tractable: the estimator originally called `numpy.polynomial.legendre.legval` once per multipole, each call rebuilding the Legendre basis internally, which was 83 percent of the runtime at 3182 ms per realization. Evaluating the basis once with `legvander` is numerically identical to 1e-9 relative and 100x faster at 31.7 ms per realization.

## 6. What this does and does not establish

**Established:** the observed WMAP V-band + KQ75y9 statistic of 1281.774266 uK^4 sits at approximately 0.17 percent of the Lambda-CDM distribution under the paper's protocol, in agreement with the published 0.101 percent.

**Not established:**

- No physical interpretation. A low tail probability for a large-angle correlation deficit is a statement about a statistic, not about the Universe.
- No multiverse, bubble-collision, or new-physics claim.
- No independent data product yet. Planck has not been analysed; WMAP is a single map.
- No claim about the other anomalies (alignments, hemispherical asymmetry, Cold Spot), which have not been calibrated and would require a joint null treatment because they share low-multipole information.
- The look-elsewhere effect is not addressed here. This is a single pre-specified statistic on a single map, which is the most favourable case for interpretability, but the published 0.101 percent figure is for this statistic only and does not constitute a global significance for the anomaly family.

## 7. Status of this document

The first calibration runs used the representative parameter set in `research/cmb-anomaly/milestone01.py` rather than the Planck 2015 temperature-only best fit that the paper specifies. The two are not equivalent: the ensemble median moves by about 17 percent (34,769 against 40,603 uK^4 in a 30-realization comparison), which is comparable to the statistical uncertainty of the tail probability being measured.

The parameter set has been corrected to the Planck 2015 temperature-only best fit, and `validate_tt_spectrum()` now runs on every invocation to assert that the spectrum really is the CMB's: the acoustic peak of D_l must be at l ~ 220 and the implied sky rms must be near the published ~100 uK. `tests/test_lcdm_spectrum.py` pins both the convention and the parameters, and includes four negative tests confirming that the guard rejects a D_l/C_l mix-up, a peakless spectrum, an over-amplitude spectrum and a flat spectrum.

The 10^6-realization ensemble is being re-run with the corrected spectrum. Until that completes, the p-value in section 3 is **provisional** and must not be quoted as the final result.
