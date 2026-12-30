# CMB observational evidence — Phase 2 method reconstruction

**Status:** source-level method audit; no map files downloaded or measured in this phase.
**Research question:** Does the reported lack of large-angle TT correlation remain unusual when each published estimator and selection procedure is reproduced on its own terms?

## 1. Three analyses that must not be conflated

### A. Cut-sky pixel-space statistic (Copi et al. 2015)

The paper *Lack of large-angle TT correlations persists in WMAP and Planck* defines

\[
S_{1/2}=\int_{-1}^{1/2}[C(\theta)]^2\,d(\cos\theta).
\]

It evaluates the statistic on full-sky and cut-sky maps. For cut-sky calculations it uses the cut-sky angular power coefficients in the corresponding harmonic expression, with \(\ell_{\max}=100\). The observed maps and simulations are treated consistently: apply the mask, subtract monopole and dipole, then calculate the statistic. The paper reports comparisons against 10^6 realizations of the Planck best-fit \(\Lambda\)CDM model. Its reported cut-sky p-values span 0.027%–0.329% across map/mask combinations.

The authors compare WMAP nine-year V/W bands, Planck LFI 70 GHz and HFI 100 GHz, and component-separated maps. They use the WMAP KQ75y9 and U74 masks. They note that the larger KQ75y9 mask generally produces lower cut-sky values. Their result is specifically a claim about the observed correlation outside the masked Galactic region; it should not be silently re-labelled as a uniquely reconstructed full-sky statistic.

Source: https://academic.oup.com/mnras/article/451/3/2978/1192426
DOI: https://doi.org/10.1093/mnras/stv1143

### B. Full-sky reconstruction / estimator dependence (Efstathiou, Ma & Hanson 2010)

This paper compares estimators of the angular correlation function and examines how they depend on assumptions such as statistical isotropy. It discusses reconstructing low multipoles from the unmasked sky and compares reconstructed correlation functions with maximum-likelihood estimates. Its central methodological warning is that inference about the full sky from a cut sky is not identical to directly measuring the pair correlation on the observed unmasked region. Reconstruction necessarily brings assumptions about the missing region and the statistical model into the problem.

This is not merely an alternative p-value for the same estimand. It asks a related but distinct question about estimating the underlying full-sky correlation function from incomplete data.

Source: https://academic.oup.com/mnras/article/407/4/2530/1002085
DOI: https://doi.org/10.1111/j.1365-2966.2010.17051.x

### C. Planck 2018 global angular-separation scan

Planck 2018 VII reports \(S^{XY}_{1/2}\) statistics for temperature and polarization combinations. Its Table 12 states that high probabilities correspond to anomalously low values. The text describes scanning angular separation, finding the most significant value, and repeating the scan for each simulation to calibrate the maximum probability over the scan. This is a global procedure designed to account for the look-elsewhere effect in angular separation.

The reported approximately 99% TT probabilities must therefore not be compared as if they were the same fixed-statistic tail probability as the 2015 cut-sky results. Planck also reports that removing the best-fit quadrupole reduces the TT probabilities to roughly 86%, indicating that the quadrupole is important to the result.

Source: https://cris.unibo.it/bitstream/11585/876825/3/aa35201-19_compressed.pdf
DOI: https://doi.org/10.1051/0004-6361/201935201

## 2. Reproduction matrix

| Track | Observable / estimand | Required inputs | Main methodological risk |
|---|---|---|---|
| A | Correlation on the unmasked region; cut-sky S1/2 | Frequency/component maps, exact KQ75y9 and U74 masks, monopole/dipole convention | Mask dependence; foreground residuals; exact map/mask pairing |
| B | Reconstructed full-sky low-l correlation | Map, mask, low-l reconstruction / covariance assumptions, estimator definition | Model assumptions about masked region; estimator dependence |
| C | Planck global maximum over angular separation | Planck standardized maps, masks, statistic definitions, documented simulation ensemble | Search-range and global-calibration details; Table 12/13 distinction |

Do not compare p-values across tracks until their estimands, tails, and selection procedures are explicitly aligned.

## 3. Data acquisition manifest — required fields

Every downloaded file must receive a manifest entry with:

- mission and release (Planck PR3, Planck PR4/NPIPE, WMAP nine-year/DR5);
- archive URL and retrieval date;
- exact filename and checksum (SHA-256);
- product class (frequency map, component-separated CMB map, mask, beam, noise/split map, simulation);
- frequency or component-separation method;
- field (T, Q, U, E, etc.);
- units and conversion convention;
- HEALPix ordering and Nside;
- beam / smoothing FWHM and whether the map is beam-deconvolved;
- mask filename, semantics (1=keep or 1=exclude), and sky fraction;
- split definition (full mission, half mission, half-ring, year, detector set);
- monopole/dipole treatment and frame;
- source paper/table/figure that requires the product;
- notes on compatibility with other files.

A map is not analysis-ready merely because it is a FITS file with the right mission name. Headers, mask semantics, units, beam, pixelization, and processing lineage must be checked.

## 4. Acquisition targets

### Planck PR3
Use the Planck Legacy Archive and Planck 2018 VII standardized products. Retrieve the temperature component-separated maps used by the paper (Commander, NILC, SEVEM, SMICA), the matching common masks, and relevant full-mission / half-mission / odd-even splits. The paper documents standardized temperature resolutions from Nside 2048 to 128 and corresponding smoothing scales; select the exact resolution specified by each reproduced statistic rather than mixing resolutions.

Archive: https://pla.esac.esa.int/pla/

### Planck PR4 / NPIPE
Retrieve full-sky frequency maps, relevant splits, beams, and masks. PR4 is a reprocessing, not a new sky realization. Use it to test whether results depend on processing/release choices.

Inventory: https://data.cmb-s4.org/planck_pr4.html

### WMAP nine-year
Retrieve frequency maps and the exact masks used by the 2015 comparison (including KQ75y9 where available), plus the relevant ILC product if reproducing that row of the paper. LAMBDA documents frequency maps at Nside 512 and associated masks.

Maps: https://lambda.gsfc.nasa.gov/product/wmap/dr5/maps_band_r9_i_9yr_get.html
Masks: https://lambda.gsfc.nasa.gov/product/wmap/dr5/masks_info.html

## 5. Immediate execution order

1. Retrieve the paper-specific filenames and mask definitions from the source papers / archive metadata.
2. Download a minimal, exact set of real maps and masks for one baseline reproduction; do not bulk-download every Planck product.
3. Verify FITS headers, units, Nside, ordering, beam, mask semantics, and checksums.
4. Reproduce the observed correlation function and S1/2 values only; record numerical values and deviations from the paper.
5. Repeat on the next map/mask combination.
6. Only then reproduce the published null calibration using the corresponding documented ensemble. Do not generate a new ensemble before identifying what question it must answer.

## 6. Current conclusion

The literature contains at least three related but non-identical statistical questions: direct cut-sky correlation, reconstructed full-sky correlation, and a global angular-separation scan. The next meaningful result is not a new theory or simulation. It is a traceable, map-by-map reproduction of the observed quantities with exact metadata and estimator definitions.

**No Planck or WMAP map has yet been downloaded or independently analysed in this phase.**
