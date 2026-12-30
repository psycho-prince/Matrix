# CMB observational evidence — Phase 5 cut-sky reproduction protocol

**Status:** protocol and implementation gates; no observed S_{1/2} value calculated.
**Target:** independently reproduce one published WMAP nine-year frequency-map result from Copi et al. (2015), using the KQ75y9 mask.
**Primary estimand:** cut-sky S_{1/2}; this is not a reconstructed full-sky statistic.

## 1. Why this is the next test

The repository now contains the official WMAP nine-year V-band map and the Nside=1024 KQ75y9 temperature mask. The Phase 4 workflow verified their FITS readability, checksums, HEALPix dimensions, and mask values. It did not calculate a CMB statistic.

Copi et al. (2015) explicitly distinguish the full-sky and cut-sky definitions. For the cut-sky calculation they use the cut-sky angular power coefficients, not a reconstructed full-sky spectrum. They use \ell_max=100 and remove residual monopole and dipole after masking. Their map and null realizations are processed consistently. The paper uses the SpICE estimator to obtain cut-sky angular power coefficients.

Primary source: https://doi.org/10.1093/mnras/stv1143
Full article: https://academic.oup.com/mnras/article/451/3/2978/1192426

## 2. Frozen baseline configuration

| Parameter | Baseline |
|---|---|
| Mission / release | WMAP nine-year (DR5) |
| Frequency map | V band |
| Map file | wmap_band_imap_r9_9yr_V_v5.fits |
| Mask | KQ75y9 extended temperature mask, r10 |
| Mask input Nside | 1024 |
| Analysis Nside | 128 |
| Mask degradation | HEALPix ud_grade, then threshold at 0.8 |
| Retained mask convention | pixels with degraded mask >= 0.8 |
| Monopole / dipole | Fit and subtract on retained sky after masking |
| Harmonic range | ell=2 through ell_max=100 |
| Statistic | cut-sky S_{1/2} |
| Units | Convert map temperature from mK to μK before reporting S_{1/2} in μK^4 |
| Estimator | SpICE-compatible cut-sky C_ell; do not silently substitute full-sky anafast |
| Null calibration | Not part of this phase; first reproduce observed statistic only |

The Phase 4 report measured a retained fraction of 0.6722463 for the degraded thresholded mask. Recompute and assert this value in the analysis environment rather than hardcoding it.

## 3. Mathematical definition

For the cut sky, use the cut-sky angular power coefficients C_ell^cut in

S_{1/2} = sum_{ell=2}^{100} sum_{ell'=2}^{100}
C_ell^cut I_{ell ell'} C_{ell'}^cut,

where I_{ell ell'} is the integral kernel corresponding to the Legendre polynomials over cos(theta) from -1 to 1/2, with the normalization matching the paper's definition of C(theta).

Equivalently, this is the integral of [C^cut(theta)]^2 over the same interval. The implementation must unit-test the equivalence of the integral and matrix forms on a controlled coefficient vector before processing the observed map.

Do not use a full-sky C_ell from a masked map, do not fill the Galactic cut with a model, and do not label this result a reconstructed full-sky correlation.

## 4. Processing order

1. Read the exact temperature field and record FITS column names, units, Nside, ordering, and coordinate frame.
2. Reorder map and mask consistently into RING ordering before applying HEALPix downgrade operations. Record both source and working orderings.
3. Downgrade the temperature map to Nside=128 using a documented HEALPix convention. Confirm this convention against the paper's implementation before treating the result as a reproduction.
4. Downgrade the Nside=1024 KQ75y9 mask to Nside=128; set values below 0.8 to zero and values at or above 0.8 to one.
5. Apply the binary mask.
6. Fit and subtract the residual monopole and dipole using only retained pixels. Record fitted coefficients and coordinate frame.
7. Estimate cut-sky C_ell using SpICE (or a demonstrably equivalent implementation validated against SpICE on test inputs) for ell=2..100.
8. Calculate S_{1/2}; save C_ell^cut, the integral-kernel matrix, S_{1/2}, units, sky fraction, and full configuration to a machine-readable result file.
9. Independently validate the implementation and compare with the exact published Table 1 entry for WMAP nine-year V band + KQ75y9, accounting for the paper's DQ-correction row choice.

## 5. Critical implementation gates

- **SpICE gate:** Copi et al. state that they use SpICE for the cut-sky C_ell. A standard full-sky pseudo-spectrum routine is not automatically equivalent. Identify and pin the SpICE version or demonstrate numerical equivalence before claiming reproduction.
- **Map downgrade gate:** the paper's exact map degradation convention must be verified from the paper/software lineage. Do not assume that any Nside conversion is interchangeable.
- **Map product gate:** verify the FITS table's temperature field and whether the selected map includes the paper's relevant DQ correction. Record this explicitly.
- **Units gate:** source map is in mK; convert to μK before calculating and reporting S_{1/2} in μK^4.
- **Mask gate:** keep the r10 Nside=1024 mask. Do not substitute the r9 Nside=512 mask.
- **Estimator gate:** no statistic is accepted until a second implementation or independent test confirms the calculation.

## 6. Scope exclusions

This phase does not:
- generate ΛCDM simulations or estimate a p-value;
- optimize the angular threshold or search over multipoles;
- reconstruct the masked sky;
- infer a bubble collision, multiverse, or other physical cause;
- combine the cut-sky result with Planck global-scan probabilities.

## 7. Required deliverables

- pinned and documented SpICE-compatible implementation;
- reproducible script with configuration recorded;
- unit tests for the S_{1/2} kernel and units;
- observed V-band + KQ75y9 result JSON including all intermediate values;
- comparison against the exact published table entry with discrepancies explained;
- a clear PASS / PARTIAL / FAIL reproduction verdict.

## 8. Source notes

Copi et al. (2015) define S_{1/2} using the integral of the squared angular correlation function and express it as a quadratic form in C_ell. For cut-sky data they use cut-sky C_ell, remove the monopole and dipole from the retained region after masking, and fix ell_max=100. Their Table 1/2 report the values for maps with and without DQ correction, and their null comparison uses 10^6 realizations of the Planck best-fit ΛCDM model treated in the same way.

The paper explicitly cautions that these cut-sky statistics are not estimators of the full-sky statistic. This distinction is mandatory in all reporting.

**No observed S_{1/2} value has been produced by this repository as of this protocol.**
