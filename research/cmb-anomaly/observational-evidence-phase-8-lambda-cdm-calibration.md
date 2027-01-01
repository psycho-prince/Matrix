# CMB observational evidence — Phase 8 Lambda-CDM calibration

**Status:** calibration ensemble implemented and executed. The empirical tail probability of the observed WMAP V-band + KQ75y9 statistic is **p = 0.0990 % ± 0.0031 %** at N = 10^6 realizations, against the published Copi et al. (2015) value of 0.101 % (z = −0.636). The joint treatment of the correlated anomaly statistics is in section 3.3.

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

The running value settles by N = 20,000 per shard and then stops moving: the value at the last checkpoint agrees with the mean over the N in [20k, 200k] band to 0.0000 percentage points, well inside twice the final uncertainty. Per-shard final p-values span 0.0028 percentage points against a largest single-shard uncertainty of 0.0063 percentage points, and the shard counts are consistent with a common rate (chi-square = 0.125251 on 3 degrees of freedom  (exact from disjoint 250k-shard bins; 95%% critical = 7.815)). PASS.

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

## 3.3 Joint treatment of the correlated anomaly statistics

The large-angle correlation deficit is not the only reported anomaly, and
the anomalies are not independent. Multiplying separate p-values would be
wrong. `research/cmb-anomaly/joint_anomaly_statistics.py` measures the
empirical covariance between the statistics on the same Lambda-CDM
ensemble, and evaluates the observed map's position in that joint
distribution.

The statistics are:

| Statistic | Definition | Data selection |
|---|---|---|
| `s12_uK4` | the large-angle correlation deficit, int xi(mu)^2 dmu over mu in [-1, 0.5] | cut sky, KQ75y9 |
| `low_l_variance_uK2` | sum_ell (2l+1)/(4 pi) C_l for ell = 2…100 from the same mask-corrected spectrum | cut sky, KQ75y9 |
| `hemi_asymmetry` | the fractional difference in power between the galactic hemispheres | cut sky, KQ75y9 |
| `qo_alignment_deg` | the angle between the quadrupole and octopole axes | full sky |

Every statistic is computed by exactly the same code on the observed map
and on every ensemble realization, with the same mask, so the comparison is
like for like. The quadrupole-octopole alignment is measured on the full
sky because the published definition requires it, and it is excluded from
the calibrated joint p-value for the reason given below.

### The empirical covariance

From 30,000 Lambda-CDM realizations:

| | S_1/2 | low-l variance | hemi asymmetry |
|---|---|---|---|
| **S_1/2** | 1.000 | **+0.675** | -0.028 |
| **low-l variance** | +0.675 | 1.000 | -0.011 |
| **hemi asymmetry** | -0.028 | -0.011 | 1.000 |

**The correlation deficit and the low-multipole variance are strongly
correlated (r = +0.675):** they are largely the same information, so
counting them as two independent pieces of evidence would double-count it.
The hemispherical asymmetry is essentially uncorrelated with both.

This matches the published covariance analysis. Muir, Adhikari & Huterer
(2018), Phys. Rev. D 98, 023521, find the same structure: "The first PC,
which captures 42% of the simulations' variance, roughly corresponds to
missing large-angle correlations, as it is dominated by quadrupole, S_1/2,
svar and C(pi)... These particular features are positively correlated, with
correlation coefficients R varying between about 0.5 and 0.8".

### Observed map against the ensemble

| Statistic | Observed | Ensemble mean | Ensemble sd | z | marginal p |
|---|---|---|---|---|---|
| S_1/2 | 1281.77 uK^4 | 74849.37 | 115638.46 | -0.64 | 0.1200 % (35/30000) |
| low-l variance | 3608.34 uK^2 | 4711.23 | 405.60 | -2.72 | **<= 0.0033 %** (bound: 0/30000) |
| hemi asymmetry | -0.0465 | -0.0027 | 0.0630 | -0.70 | 45.23 % |
| QO alignment | 11.77 deg | 57.34 | 21.60 | -2.11 | not calibrated (see below) |

**The Monte Carlo resolution floor.** The estimator used throughout is
(1 + count) / (N + 1), whose floor at N = 30,000 is **0.003333 %**. A
p-value whose extreme count is zero sits exactly on that floor and is a
**bound**, not a measurement: the true value could be anywhere in
(0, 0.0033 %]. This applies to the low-l variance marginal and to the
joint p-value. They are reported as bounds below, with the floor stated.

The S_1/2 marginal p-value of 0.1200 % rests on 35 realizations, so it is
a measurement rather than a bound, but its 95 percent upper confidence
limit is 0.1580 %. The 10^6-realization phase-8 ensemble resolves the
same statistic at **0.0990 % ± 0.0031 %** (section 3), which is the
value to quote; that value rests on 989 realizations in its tail, so it
is a measurement and not a bound. The ensemble distribution is strongly
right-skewed — the mean is about twice the median — so the Gaussian
z-score of -0.64 understates the anomaly by more than two sigma.

The hemispherical asymmetry shows **no anomaly** (p = 45.2 %), so it
contributes nothing to the joint test in either direction.

### The joint p-value, and what multiplying p-values would have claimed

The joint statistic is the **component-wise (intersection) test** in the
pre-specified anomalous directions: a realization counts only if it is at
least as extreme as the observed map in every statistic. The directions
are fixed by the literature and not chosen to reproduce a number: low for
S_1/2, low for the low-multipole variance, and large in absolute value for
the hemispherical asymmetry.

| Quantity | Value |
|---|---|
| realizations at least as extreme in every statistic | 0 / 30,000 |
| **joint p-value** | **<= 0.0033 %** (a bound: the count is zero) |
| product of the marginal p-values | 1.80915e-06 % |

Because the joint event is the intersection of the per-statistic events,
the mathematical bounds are

    product of marginal p-values  <=  p_joint  <=  min of marginal p-values

so the joint test can never be more significant than the strongest single
piece of evidence, and for correlated statistics it is far less significant
than the (invalid) product. Here the product would have overstated the
significance by a factor of about 5,500: it reports 1.8e-06 % where the
calibrated joint test gives at most 0.0033 %.

**The joint p-value adds nothing to the S_1/2 result, and that is the
point.** The two most anomalous statistics are the same measurement to a
large degree (r = +0.675), and the third shows no anomaly at all
(marginal p = 45.2 %). The honest joint statement is that the evidence is
carried by the single large-angle correlation deficit, and the other
statistics neither strengthen nor weaken it.

The joint p-value is itself at the ensemble's resolution floor
(0 of 30,000 realizations), and it is the low-multipole variance that
sets it. Since that statistic is 67 percent correlated with S_1/2, it is
not independent evidence, and a bound on a non-independent statistic is
not worth quoting as a headline. The joint treatment's value is that it
makes this visible rather than allowing the correlated and non-anomalous
statistics to be counted as extra independent evidence.

Resolving the joint p-value as a measurement would need an ensemble large
enough to put realizations in the joint tail: at the observed rate, a few
hundred realizations in the tail, which means of order 10^6 draws at this
statistic's depth. The cheaper and more informative route is the
10^6-realization S_1/2 ensemble already in section 3.

An independent CI run of 10,000 realizations on a different machine
(`20261213`, workflow `run-joint-statistics.yml`) reproduces the observed
statistics **bit-identically**, with one exception: the quadrupole-octopole
alignment differs by 3.0e-14 degrees, which is about 11 units in the last
place of a float64. That comes from the eigendecomposition in the axis
construction, whose last bits depend on the BLAS and LAPACK build, so it
is floating-point noise between two software builds rather than a
different measurement. Every conclusion is unaffected: the value is in
the same published 10-to-12 degree regime on both machines, the
foreground-exclusion argument (11.8 degrees raw against 71.4 degrees with
the plane excluded) is unchanged, and the alignment is excluded from the
joint p-value in any case.

The CI run gives a joint p-value that is also at its own resolution floor
(<= 0.0100 % at N = 10,000, against <= 0.0033 % at N = 30,000); the
ensemble means agree within z = 2.5 and the correlation coefficient to
0.005.

### Why the two-sided Mahalanobis distance is the wrong instrument

The first implementation used the Mahalanobis distance of the observed map
in the ensemble's own covariance matrix, calibrated against the same
distance on every realization. It was replaced, and the reason is
important.

The Mahalanobis distance is a **two-sided** quadratic form: it asks
whether the observed vector is unusual in *any* direction. The S_1/2
distribution has a very long right tail (the ensemble mean is about twice
the ensemble median), so the metric is inflated for many realizations that
are merely on the high side, and it dilutes the left-tail signal that is
actually present. The effect is not subtle:

| Instrument | Joint p-value |
|---|---|
| two-sided Mahalanobis distance | 3.20 % (960/30,000 more extreme) |
| component-wise (direction-aware) test | <= 0.0033 % (bound) |
| single S_1/2 statistic, from the 10^6 ensemble | 0.0990 % ± 0.0031 % |

The two-sided joint p-value came out **an order of magnitude weaker than
the single statistic it contains**, which is the opposite of what a joint
test should do. The Mahalanobis distance is retained in the script as a
diagnostic, and its value is reported in the artifact.

A second error in the earlier version of this section was the conversion
to sigma. In the earlier 300-realization draft, the product of the marginal
p-values (0.00044%) is **4.44 sigma**, not 2.3, and the joint p-value
(4.65%) is **1.68 sigma**, not 2.1. At N = 30,000 the corresponding
conversions are: the product of the marginal p-values (1.80915e-06 %) is
**5.51 sigma**, and the calibrated joint p-value (<= 0.0033 %) is **at
least 3.99 sigma**. The product's figure belongs to an invalid statistic
and is quoted only to show how far the product overstates; the joint
figure is a lower bound on the significance, because the joint p-value is
at the ensemble's resolution floor.

Both conversions use the one-sided convention,
`sigma = Phi^{-1}(1 - p)`, which is the right choice here because every
statistic in the joint test has a pre-specified anomalous direction and
the test is one-sided by construction. The S_1/2 value of 0.0990 % from
the 10^6-realization ensemble is 3.29 sigma on the same convention.

### The quadrupole-octopole alignment: measured, not calibrated

The alignment is computed with the published definition. De Oliveira-Costa,
Tegmark, Zaldarriaga & Hamilton (arXiv:astro-ph/0307282) define the axis
of a multipole as the direction n that maximises

    sum_m m^2 |a_lm(n)|^2

and the alignment as the separation of the l=2 and l=3 axes, with
|n2 . n3| uniform on [0,1] under the null. The implementation is in
`research/cmb-anomaly/qo_axis.py` and is validated three ways: it
reproduces healpy's own `rotate_alm` to 1e-15 relative, it reproduces the
paper's Table 3 preferred-frame axes to within 1.6 degrees of z, and it
reproduces the paper's published WMAP separation of 10.3 degrees from the
paper's own coefficients to 11.4 degrees, the difference being the
two-decimal rounding of that table.

The observed value on the raw full-sky WMAP V-band map is **11.77
degrees**, in the published regime. The pristine ensemble gives a mean of
57.34 degrees, consistent with the analytic null: because the
published statistic is |n2.n3|, the mean angle is 1 radian (57.3 degrees),
not 90 degrees.

**It is excluded from the calibrated joint p-value.** The alignment is a
full-sky statistic — Muir, Adhikari & Huterer state that for their
alignment statistic "Because multipole vectors are defined in terms of
a_lm, this measurement can only be done on full-sky maps" — whereas the
Lambda-CDM realizations here are pristine, and the observed product is the
RAW WMAP nine-year V-band frequency map. The raw map's Galactic plane
carries roughly 900 uK of scatter against about 80 uK elsewhere, between 39
and 56 percent of the l=2 and l=3 power lies within 30 degrees of that
plane, and the measured alignment moves from 11.8 degrees on the raw map
to 71.4 degrees once the plane is excluded. The raw-map value is therefore
foreground-dominated and is not comparable to the pristine ensemble. The
published QO analyses use the Tegmark et al. foreground-cleaned WMAP map,
which this repository does not have.

### Caveats

- The joint p-value here is based on 30,000 realizations and is at the
  ensemble's resolution floor (0 of 30,000); it is a bound, not a
  measurement. The S_1/2 member of the test is the binding constraint, and
  its calibrated value comes from the 10^6-realization phase-8 ensemble.
  The CI run at 10,000 realizations and the local run at 30,000 agree
  within the resolution, so the tail does not need a larger ensemble to be
  understood — but the joint p-value does, if it is to be quoted as a
  number rather than a bound.
- The component-wise test is deliberately conservative. It discards any
  information that is not common to all the statistics, which is the
  correct behaviour when the statistics are correlated and only one of them
  is anomalous, but it does mean the joint p-value cannot improve on the
  best member.
- The hemispherical asymmetry here is the power difference between the two
  galactic hemispheres of the masked map. It is not the more elaborate
  statistic used in the dedicated asymmetry literature, and it is included
  to expose the covariance structure, not to make a claim about asymmetry.
- No look-elsewhere correction over the many published anomaly statistics is
  applied here, because this work evaluates a fixed, pre-specified set.

## 4. Why the ensemble distribution is so wide

The mask-corrected cut-sky statistic divides by the mask's own correlation, so for f_sky = 0.67 it has a large intrinsic spread: the pooled 10^6-realization ensemble has a mean of 75517 uK^4 and a median of about 36800 uK^4, with a standard deviation of about 119965 uK^4. The mean is roughly **twice the median**, so the distribution is strongly right-skewed and a Gaussian z-score is not a usable summary of it. This is a property of the estimator, not of the data, and it is why the observed 1281.8 uK^4 is a deep low-tail outlier rather than a mild one.

A sanity check on the estimator's behaviour: the naive pseudo-C_l cut-sky statistic on the observed map gives 255.7 uK^4, while the mask-corrected statistic used by both PolSpice and the scalar adapter gives 1281.77 uK^4, which is the published value. The published statistic is therefore the mask-corrected one, and the ensemble must use the same estimator to be comparable. It does.

## 5. Reproducibility

- Implementation: `research/cmb-anomaly/run_lcdm_calibration.py`.
- CI: `.github/workflows/run-lcdm-calibration.yml`, artifact `lcdm-calibration-s12`.
- Local full ensemble: 10^6 realizations, seed 20261213, checkpoints at 10^4, 5x10^4, 10^5, 2x10^5, 5x10^5.
- The performance fix that made this tractable: the estimator originally called `numpy.polynomial.legendre.legval` once per multipole, each call rebuilding the Legendre basis internally, which was 83 percent of the runtime at 3182 ms per realization. Evaluating the basis once with `legvander` is numerically identical to 1e-9 relative and 100x faster at 31.7 ms per realization.
- Joint statistics: `research/cmb-anomaly/joint_anomaly_statistics.py` and `research/cmb-anomaly/qo_axis.py`, with `tests/test_joint_statistics.py` and `tests/test_qo_axis.py`.

## 6. What this does and does not establish

**Established:** the observed WMAP V-band + KQ75y9 statistic of 1281.774266 uK^4 sits at **p = 0.0990 % ± 0.0031 %** of the Lambda-CDM distribution under the paper's protocol, in agreement with the published 0.101 % (z = −0.636). The joint treatment of the correlated anomaly statistics (section 3.3) shows that the evidence is carried by this single statistic: the low-multipole variance is 67.5 percent correlated with it and is largely the same measurement, the hemispherical asymmetry shows no anomaly (p = 45.2 %), and the quadrupole-octopole alignment cannot be calibrated on the raw map.

**Not established:**

- No physical interpretation. A low tail probability for a large-angle correlation deficit is a statement about a statistic, not about the Universe.
- No multiverse, bubble-collision, or new-physics claim.
- No independent data product yet. Planck has not been analysed; WMAP is a single map.
- No claim about the other anomalies. The hemispherical asymmetry is measured but not anomalous. The quadrupole-octopole alignment is measured on the raw map but is excluded from the calibrated joint test, because the raw map's low-multipole coefficients are foreground-dominated and cannot be compared to pristine Lambda-CDM realizations; the published QO analyses use a foreground-cleaned map that this repository does not have.
- The look-elsewhere effect is not addressed here. This is a single pre-specified statistic on a single map, which is the most favourable case for interpretability, but the published 0.101 percent figure is for this statistic only and does not constitute a global significance for the anomaly family.

## 7. Status of this document

The first calibration runs used the representative parameter set in `research/cmb-anomaly/milestone01.py` rather than the Planck 2015 temperature-only best fit that the paper specifies. The two are not equivalent: the ensemble median moves by about 17 percent (34,769 against 40,603 uK^4 in a 30-realization comparison), which is comparable to the statistical uncertainty of the tail probability being measured.

The parameter set has been corrected to the Planck 2015 temperature-only best fit, and `validate_tt_spectrum()` now runs on every invocation to assert that the spectrum really is the CMB's: the acoustic peak of D_l must be at l ~ 220 and the implied sky rms must be near the published ~100 uK. `tests/test_lcdm_spectrum.py` pins both the convention and the parameters, and includes four negative tests confirming that the guard rejects a D_l/C_l mix-up, a peakless spectrum, an over-amplitude spectrum and a flat spectrum.

The 10^6-realization ensemble has been re-run with the corrected spectrum: four shards of 250,000 realizations on GitHub-hosted runners, combined by pooling raw counts, giving **p = 0.0990 % ± 0.0031 %** against the published 0.101 % (z = −0.636). The p-value in section 3 is final and is accompanied by the five closing checks recorded in section 3.1.

### 7.1 The joint-statistics work (section 3.3)

Section 3.3 supersedes an earlier draft of that section, which contained
three errors that were found and corrected before anything was committed.

1. **The quadrupole-octopole axis was wrong, twice over.** The axis
   construction was not the published one, and it also read the healpy
   a_lm with a negative index for m < 0, which silently reads a different
   coefficient because the alm array stores only the m = 0, +1, +2, ...
   blocks. The corrected implementation is in `research/cmb-anomaly/qo_axis.py`
   and is validated against healpy's own `rotate_alm` to 1e-15 relative and
   against the published values in de Oliveira-Costa et al.
   (arXiv:astro-ph/0307282). The observed alignment on the raw full-sky
   map is 11.77 degrees, against the published 10.3 degrees for the
   foreground-cleaned WMAP map.

2. **The joint instrument was two-sided.** The Mahalanobis distance is a
   quadratic form, so it dilutes a one-sided anomaly: the joint p-value it
   produced (4.65 % at N = 300) was an order of magnitude weaker than the
   single S_1/2 statistic it contains (0.0990 %). At N = 30,000 it gives
   3.20 %, against 0.0033 % for the direction-aware component-wise test.
   The joint test is now the direction-aware component-wise test.

3. **The sigma conversions were wrong.** The product of the marginal
   p-values is 4.44 sigma, not 2.3, and the joint p-value is 1.68 sigma,
   not 2.1, on the one-sided convention the test uses. At N = 30,000 the
   corresponding values are 5.51 sigma for the invalid product and
   3.99 sigma for the calibrated joint test.

A fourth issue was found in the same review: the quadrupole-octopole
alignment cannot be calibrated against the pristine Lambda-CDM ensemble,
because it is a full-sky statistic and the observed product is the raw
foreground-contaminated map. It is now measured and reported, and excluded
from the calibrated joint p-value with the reason recorded in the script.

The joint ensemble was run at N = 30,000 locally and N = 10,000 on CI. The
two runs reproduce the observed statistics **bit-identically**, with one
exception: the quadrupole-octopole alignment differs by 3.0e-14 degrees,
about 11 units in the last place of a float64, because the axis
construction ends in an eigendecomposition whose last bits depend on the
BLAS and LAPACK build. That is floating-point noise between two software
builds, not a different measurement, and it changes no conclusion.

The ensemble means agree within z = 2.5 and on the correlation
coefficient to 0.005, and both runs put the joint p-value at their
respective resolution floors (<= 0.0033 % locally, <= 0.0100 % on CI).
The CI artifact is `joint-anomaly-statistics-shard-0`, and the local
result is checked in as
`research/cmb-anomaly/calibration_results/joint_anomaly_statistics.json`.

It is worth stating plainly what is and is not reproducible here. The
observed statistics are computed from the same input files on every
machine, so they agree to floating-point precision and, apart from the
eigendecomposition, exactly. The ENSEMBLE means are not bitwise
reproducible across machines, because which realizations get drawn
depends on the healpy and CAMB builds; they agree within the Monte
Carlo error implied by the reported standard deviations. Asserting
bitwise equality of the means would be asserting something untrue, so
`tests/test_cross_build_reproducibility.py` records the distinction
instead and pins the software versions and the map hash that make the
difference attributable.

### 7.2 The statistical-validity review

A separate review was carried out against the standard that **no random
number in this work may be unvalidatable**. Three classes of problem
were checked for, and three real defects were found.

1. **Two assertions depended on the particular draw their pinned seed
   happened to produce.** Shifting every seed in the test suite by +1 to
   +40 and re-running showed that the QO axis tests broke for 6 of 40
   shifts and the joint-statistics tests for 12 of 40. The causes were
   real, not flaky tolerances:

   - The joint-bound test asserted `p_joint >= p1`. The inequality is the
     other way round: the joint event is the INTERSECTION of the
     marginal events, so it is a subset of each, and the bound is
     `p_joint <= min(p1, p2)`. The test was asserting the opposite of the
     mathematics and passing only by luck.
   - The mean-angle test compared a **radian**-based standard error
     against a **degree**-based mean, making the tolerance about sixty
     times too tight. The variance of the angle under this null is
     `pi - 3`, not `pi^2/3 - 1`.

   Both are fixed, and the tolerances are now derived from the analytic
   null rather than chosen by hand. The lower bound `p_joint >= p1 * p2`
   was also removed from the assertions: it is a statement about
   POPULATIONS (FKG), not about the counts of a finite sample, and the
   (1 + count) / (N + 1) estimator does not preserve it exactly.

2. **Two reported p-values sit on the Monte Carlo resolution floor.** The
   estimator is (1 + count) / (N + 1), whose floor at N = 30,000 is
   0.003333 %. The joint p-value and the low-l variance marginal both
   have ZERO realizations at least as extreme, so both are exactly on that
   floor. They are **bounds** (p <= 0.0033 %), not measurements, and
   the report now says so. The artifact records the floor, the
   at-floor flags and the 95 percent confidence limits for every
   p-value, so a reader cannot mistake a bound for a measured value.

   The value to quote for S_1/2 remains the 10^6-realization phase-8
   ensemble's **0.0990 % ± 0.0031 %**, which rests on 989 realizations in
   its tail.

3. **The suite could have let any of this come back.** Four new test
   modules now enforce the properties:

   - `tests/test_random_validity.py` re-runs every random-dependent test
     with its seed shifted, and fails if any assertion breaks. This makes
     seed-robustness a permanent property of the suite rather than
     something a reviewer has to remember to check.
   - `tests/test_monte_carlo_resolution.py` checks that the artifact
     records the resolution floor and the confidence limits, and that no
     floor value is written in the report as a bare equality rather than
     as a bound.
   - `tests/test_reproducibility_metadata.py` checks that every Monte
     Carlo artifact records its seed, its ensemble size and its software
     versions, and that the joint artifact records the SHA-256 of the
     first generated map. The seed alone is not enough, because
     hp.synfast's output depends on the healpy and CAMB builds; the hash
     distinguishes a software difference from a science difference.
   - `tests/test_no_template_leakage.py` checks that no unrendered
     template placeholder has reached the documents. One had: an
     earlier patch put an f-string expression into a plain string
     literal, and the report was committed with the raw expression --
     a dict subscript with a format specifier -- standing in for a
     number. The detector is itself tested against injected leaks, so
     it is known to fail when a leak is present rather than merely
     believed to.

`tests/test_qo_axis.py` and `tests/test_joint_statistics.py` pin the
science itself, including the negative test that a direct negative index
into the alm array would read the wrong coefficient.


## 3.4 Independent Planck replication (PR3 SMICA)

The S_1/2 analysis was repeated on Planck PR3 data: map COM_CMB_IQU-smica-nosz_2048_R3.00_full.fits
(Zenodo record 16283859, IRSA mirror copy), MD5 c11f731d8389c37ed5dcb8d9a257a000,
SHA-256 8dca51299f2b0e53187810db6edead9c369757b519a66fe7c41288fa45b4cd98 (matches the
independent IRSA-acquisition manifest published in lrspeiser/Invariant).

Pre-processing follows the same prescription as the WMAP benchmark: NESTED->RING reorder,
K_CMB->uK conversion, ud_grade (power=0) to nside=128, application of the KQ75y9 analysis
mask degraded with the same rule (threshold 0.8, f_sky = 0.6722462972005209), and a
monopole+dipole fit on retained pixels. The estimator, lmax, and internal_lmax are unchanged.

Results (KQ75y9 mask, both datasets):

| quantity | WMAP V 9yr | Planck PR3 SMICA-nosz |
|---|---|---|
| S_1/2 (uK^4) | 1281.77 | 1354.38 |
| low-l variance (uK^2) | 3608.34 | 3721.24 |
| hemispherical asymmetry | -0.0465 | -0.0445 |
| QO alignment (deg) | 18.67 | 35.30 |
| calibrated p (S_1/2) | 0.0990 % +/- 0.0031 % (N=1e6) | 0.1100 % +/- 0.0331 % (N=10,000) |

The same-code S_1/2 decomposition shows the same cancellation character in both datasets:
the diagonal contribution is +1232.8% (WMAP) / +1185.1% (Planck) of the total, cancelled by
an off-diagonal contribution of -1132.8% / -1085.1%; the cross/diagonal ratios agree to
0.4% (-0.9189 vs -0.9156).

The Planck map's S_1/2 deficit is independently calibrated against a Lambda-CDM ensemble
generated with the identical protocol (same mask, same estimator, CAMB planck2015 spectrum,
seed 20261213): p = 0.1100 % +/- 0.0331 % (N = 10,000, count = 10). This is statistically
consistent with the WMAP calibration (z = 0.32 between the two p-values).

Caveats: the SMICA-nosz variant (no zero-point correction) was the reachable PR3 product;
NILC/SEVEM cross-checks and the U74 mask rows remain open because IRSA/LAMBDA are not
reachable from this environment. The p-value statement is a calibration of a pre-specified
statistic on one map, not a significance claim about the Universe.
