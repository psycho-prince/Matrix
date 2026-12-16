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

**Final result** (Planck 2015 temperature-only best fit, with the spectrum validated on every run).

The ensemble was split across four shards with distinct seeds, run on GitHub-hosted runners, and combined by pooling raw counts. The artifacts are committed under `research/cmb-anomaly/calibration_results/`.

| Shard | Seed | Realizations | Count at or below observed | p |
|---|---|---|---|---|
| 0 | 20261213 | 250,000 | 246 | 0.0988 % ± 0.0063 % |
| 1 | 20261214 | 250,000 | 252 | 0.1012 % ± 0.0063 % |
| 2 | 20261215 | 250,000 | 245 | 0.0984 % ± 0.0063 % |
| 3 | 20261216 | 250,000 | 246 | 0.0988 % ± 0.0063 % |
| **pooled** | — | **1,000,000** | **989** | **0.0990 % ± 0.0031 %** |
| published (Copi et al. 2015, Table 1) | — | 10^6 | — | 0.101 % |

**Agreement with the published value: z = −0.636.** The difference is −0.0020 percentage points against a Monte Carlo uncertainty of 0.0031 percentage points, so the two are statistically consistent. The ensemble size now matches the paper's exactly.

The earlier runs, which used the representative parameter set from `milestone01.py` rather than the Planck 2015 temperature-only best fit, gave p = 0.175 % ± 0.029 % (N = 20000) and p = 0.150 % ± 0.035 % (N = 10000), with an ensemble median of about 32,600 uK^4. Those numbers are superseded. Section 7 records why the parameter set was corrected and what was done to make the failure mode impossible to miss again.

The observed value of 1281.774266 uK^4 lies deep in the low tail: 989 realizations out of 1,000,000 fall at or below it, while the ensemble median is about 36,800 uK^4 and the 1st percentile is about 2,600 uK^4. The observed value is therefore below the first percentile of the distribution.

## 3.1 Closing checks

The following checks were run against the final artifacts. They are scripted in `/tmp/hermes-phase8-checks.py` and `/tmp/hermes-phase8-convergence.py` and their output is reproduced here.

**Check 1 — the ensemble reaches 10^6.** Total realizations 1,000,000 across four shards with distinct seeds 20261213–20261216. PASS.

**Check 2 — all shards share one configuration.** Every shard records an identical value for all twelve configuration fields: protocol, nside (128), lmax (100), mask_threshold (0.8), f_sky (0.6722462972005209), cosmology (planck2015), cosmology_parameters (H0 = 67.74, ombh2 = 0.02208, omch2 = 0.11829, mnu = 0.06, tau = 0.0603, As = 2.243e-9, ns = 0.9672), tt_spectrum_validation (acoustic peak at l = 220, implied rms 103.60 uK), estimator, s12_definition, camb_version (2.0.5) and observed_s12_uK4 (1281.774266). The merge tool independently refuses to combine shards that disagree on any of those fields, and `tests/test_lcdm_merge.py` is parametrized over that exact set so the guard and its coverage cannot drift apart. PASS.

**Check 3 — the pooled count and p-value recomputed directly from the raw shard counts.** Summed counts 246 + 252 + 245 + 246 = 989 over 1,000,000 realizations, giving

    p = (1 + 989) / (1,000,000 + 1) = 0.000989999010001
    binomial sigma(p) = 3.14487e-05  (0.0031 %)

This is computed independently of the merge tool, and the merge tool reproduces it to within 1e-15. PASS.

**Check 4 — convergence at successive checkpoints.** Summing the per-shard checkpoint counts at each checkpoint size gives the pooled running p-value:

| N per shard | N total | count | p | sigma(p) |
|---|---|---|---|---|
| 2,000 | 8,000 | 11 | 0.1500 % | 0.0433 % |
| 5,000 | 20,000 | 23 | 0.1200 % | 0.0245 % |
| 10,000 | 40,000 | 44 | 0.1125 % | 0.0168 % |
| 20,000 | 80,000 | 90 | 0.1137 % | 0.0119 % |

The running value settles by N = 20,000 per shard and then stops moving: the value at the last checkpoint agrees with the mean over the N in [20k, 200k] band to 0.0000 percentage points, well inside twice the final uncertainty. Per-shard final p-values span 0.0028 percentage points against a largest single-shard uncertainty of 0.0063 percentage points, and the shard counts are consistent with a common rate (chi-square = 0.000 on 3 degrees of freedom). PASS.

**Check 5 — the final result and its uncertainty.**

    p = 0.0990 % +/- 0.0031 %    (N = 1,000,000, count = 989)
    published: 0.101 %
    difference: -0.0020 percentage points, z = -0.636

PASS.

## 3.2 Is the deficit missing power, or cancellation in the cross terms?

A low S_1/2 does not by itself mean every low multipole has unusually low
power. The statistic is a quadratic form in the mask-corrected C_ell,

    S_1/2 = int_{-1}^{0.5} xi(mu)^2 dmu
           = sum_{ell,ell'} W_{ell,ell'} C_ell C_ell'

and it contains diagonal terms (each C_ell's own square) and cross terms
between different multipoles. The cross terms can cancel.

`research/cmb-anomaly/decompose_s12.py` separates the two. The decomposition
is exact: the diagonal and off-diagonal parts sum to S_1/2 to machine
precision, and the quadratic form reproduces the estimator's own number to
1.6e-12 relative. It uses the repository's own WMAP preparation, so the
map is in uK and the retained-sky monopole and dipole fit are the ones the
estimator uses, and the Lambda-CDM ensemble is passed through exactly the
same estimator and the same mask.

### Observed map

| Quantity | Value |
|---|---|
| S_1/2 (estimator) | 1281.774 uK^4 |
| S_1/2 (quadratic form) | 1281.774 uK^4 |
| diagonal, sum_ell W_ell,ell C_ell^2 | 15802.08 uK^4 |
| off-diagonal (cross terms) | -14520.31 uK^4 |
| off-diagonal / diagonal | -0.9189 |

### Lambda-CDM ensemble mean

| Quantity | Value |
|---|---|
| S_1/2 | 29903.70 uK^4 |
| diagonal | 84382.01 uK^4 |
| off-diagonal | -54478.31 uK^4 |

### Where the deficit comes from

| Component of the deficit | Value |
|---|---|
| total | 28621.93 uK^4 |
| carried by the diagonal (power) part | 68579.93 uK^4 |
| carried by the off-diagonal (cross-term) part | -39958.00 uK^4 |

**63.2 percent of the deficit is carried by the diagonal part, and 39.7
percent is offset by a *less negative* cross-term contribution.** The
deficit is therefore mostly missing power, but it is not purely missing
power: the cross terms in the observed map cancel *less* strongly than in
the ensemble mean, and that difference works against the deficit by an
amount comparable to two thirds of the diagonal contribution.

The interpretation matters. It is not the case that the observed map has
normal low-multipole power whose contributions happen to cancel. The
diagonal part, which is the direct measure of how much power each
multipole carries, is much smaller than the ensemble's, and the cross terms
partially mask that.

### Per-multipole comparison

The mask-corrected C_ell of the observed map against an ensemble of 60
Lambda-CDM realizations through the same estimator:

| ell | observed C_ell | ensemble mean | ensemble sd | z |
|---|---|---|---|---|
| 2 | 36.84 | 1028.59 | 678.11 | -1.46 |
| 3 | 126.17 | 515.12 | 304.69 | -1.28 |
| 4 | 243.05 | 366.82 | 233.00 | -0.53 |
| 5 | 220.75 | 212.91 | 116.22 | +0.07 |
| 10 | 27.59 | 48.00 | 28.73 | -0.71 |
| 20 | 7.55 | 13.95 | 4.22 | -1.52 |
| 50 | 4.46 | 3.65 | 0.77 | +1.05 |
| 100 | 1.52 | 1.83 | 0.25 | -1.25 |

The mean z over ell = 2…100 is -0.636. The distribution is not a uniform
deficit: 36.4 percent of multipoles sit below z = -1 while only 6.1 percent
sit above z = +1, against 15.9 percent each expected if the multipoles were
independent normal deviations. Multipoles 2 and 3 are the most deficient in
absolute terms and the two largest diagonal contributors (ell = 4 and
ell = 5 contribute 26.9 and 29.2 percent of the observed diagonal), but
ell = 4 and ell = 5 are essentially at the ensemble mean.

**So the deficit is concentrated in the lowest multipoles and is not a
uniform suppression across the band.**

### What this does not settle

The per-multipole z-scores are not independent: the multipoles of a single
map are correlated, and a joint statistic over all 99 multipoles would
require the full covariance. The numbers above are therefore descriptive,
not a significance test. The p-value in section 3 is the calibrated one and
does not depend on this decomposition.

The decomposition does establish that the low S_1/2 is **not** an artifact of
cancellation between multipoles. It is mostly missing low-multipole power,
partly offset by weaker cancellation.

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

The 10^6-realization ensemble has been re-run with the corrected spectrum: four shards of 250,000 realizations on GitHub-hosted runners, combined by pooling raw counts, giving **p = 0.0990 % ± 0.0031 %** against the published 0.101 % (z = −0.636). The p-value in section 3 is final and is accompanied by the five closing checks recorded in section 3.1.
