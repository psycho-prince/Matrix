# CMB observational evidence review — Phase 1

**Status:** literature audit; no new measurements or simulations performed.  
**Purpose:** identify what is actually observed in public CMB data, how robust each claim is, and what must be checked before drawing physical conclusions.  
**Scope:** large-angle temperature anomalies, with polarization and independent data releases as cross-checks.  
**Working rule:** evidence first; interpretation later. No multiverse/bubble-collision explanation is assumed.

## Executive assessment

The literature supports a cautious conclusion:

1. Planck's 2018 isotropy/statistics analysis reports that temperature statistics are broadly consistent with Gaussian, statistically isotropic Lambda-CDM predictions, while confirming several previously reported large-angle anomalies.
2. The large-angle temperature features are not all independent. Some are functions of the same low-multipole power and phase information; they cannot be counted as separate discoveries and multiplied into a combined significance without a joint statistical treatment.
3. The lack of large-angle TT correlation is a particularly important case, but its numerical significance depends strongly on the estimator, mask, sky treatment, and whether the statistic/threshold was selected before or after looking at the data.
4. Planck's polarization analysis did not claim unambiguous detections of corresponding anomalies. Residual large-scale polarization systematics and simulation limitations remain relevant.
5. Some newer cross-release studies report persistent low-multipole alignment/shape statistics, but WMAP and Planck releases are not eight statistically independent skies. Shared sky realization, processing lineage, and a broad search over multipoles/statistics must be included in any interpretation.
6. No result in this audit identifies a bubble collision. These observations are generic statistical features, not collision-specific signatures.

## 1. Primary observational foundation

### Planck 2018 isotropy and statistics

Akrami et al. / Planck Collaboration, *Planck 2018 results. VII. Isotropy and statistics of the CMB*, A&A 641, A7 (2020), DOI: https://doi.org/10.1051/0004-6361/201935201

Open version: https://discovery.ucl.ac.uk/id/eprint/10084683/

The paper's abstract states that the temperature statistical properties agree with previous Planck releases and are consistent with Gaussian Lambda-CDM predictions, while several large-angular-scale anomalies are confirmed. It presents a comprehensive analysis of polarization statistics using Q/U Stokes maps and derived E-mode maps. It notes that residual systematics and the ability to simulate them can limit some large-scale tests. It claims no unambiguous detections of cosmological non-Gaussianity or polarization anomalies corresponding to those seen in temperature.

**Evidence classification:** strong evidence that the reported temperature features exist as properties of the released/processed maps; not by itself evidence that the cosmological model is physically wrong.

### Data source and release

Official Planck Legacy Archive: https://pla.esac.esa.int/pla/

The archive reports that PR4 frequency maps are available and identifies the associated NPIPE joint LFI/HFI processing paper (A&A 643, A42). A useful PR4 data inventory is also documented by the CMB-S4 data portal: https://data.cmb-s4.org/planck_pr4.html

For a reproducible observational analysis, record exact map filenames, release, frequency/component-separation product, units, beam, pixelization, mask, monopole/dipole treatment, and any filtering or smoothing. Do not mix PR3/PR4 products or masks without documenting the effect.

## 2. Evidence register

### E1 — Low large-angle temperature variance

**What is reported:** the observed low-multipole temperature sky has low variance relative to the distribution expected from the fiducial Lambda-CDM model under the analyses used in the literature.

**What is established:** the feature has been discussed across WMAP and Planck analyses and is included among the large-angle anomalies reviewed by Planck.

**What is not established:** that the low variance requires new physics. The lowest multipoles have large cosmic variance; the observed sky is one realization. A post-hoc choice of angular range, map, mask, or statistic changes the relevant tail probability.

**Required verification:** compute the statistic from specified observed maps and compare with simulations generated under the exact same transfer function, beam, noise, mask, component-separation and estimator pipeline. Separate a pre-specified statistic from exploratory scans.

**Status:** reported; robustness and global significance must be audited at the estimator level.

### E2 — Lack of large-angle TT correlation / S_1/2

The usual statistic is

S_{1/2} = integral from -1 to 1/2 of [C(theta)]^2 d(cos theta),

where C(theta) is the angular two-point temperature correlation function. It quantifies correlation at angular separations greater than 60 degrees.

**Evidence supporting a low cut-sky statistic:** the 2015 WMAP/Planck comparison by *Lack of large-angle TT correlations persists in WMAP and Planck* reports cut-sky p-values from 0.027% to 0.329% for the listed map/mask combinations, with cleaned-map values also very low. It reports consistency of cut-sky correlation functions outside the masks across WMAP and Planck bands/releases.

Paper: https://academic.oup.com/mnras/article/451/3/2978/1192426

**Critical methodological counterpoint:** Efstathiou, Ma & Hanson, *Large-angle correlations in the cosmic microwave background* (2010), discusses the estimator dependence. It reports that cut-sky pixel estimators and masks can produce very low S_1/2 values, while full-sky/QML or reconstructed estimates yield materially different values and p-values. It specifically discusses a posteriori choices of statistic, estimator and sky cut.

Paper: https://academic.oup.com/mnras/article/407/4/2530/1002085

**Planck-specific convention:** Planck 2018 VII Table 13 reports global p-values for S^{XY}(theta,180°); its caption explicitly says high probabilities correspond to anomalously low S values. The TT values are about 98.8–99.0% for Commander, NILC, SEVEM and SMICA. This is a differently defined/global statistic and must not be casually equated with the small cut-sky p-values above.

Paper PDF/table: https://www.aanda.org/articles/aa/pdf/2020/09/aa35201-19.pdf#page=31

**Assessment:** the lack of large-angle correlation is a real, repeatedly discussed feature of the observed maps, but a single headline p-value is not defensible without specifying the estimator, mask, statistic definition, and selection history. The estimator/mask dispute is a central part of the evidence, not a footnote.

**Required verification:** reproduce at least (a) the cut-sky pair-count estimator, (b) a QML-based estimate, and (c) Planck's documented global statistic, each with the exact masks and simulation procedures in the corresponding paper. Do not choose whichever gives the smallest p-value.

### E3 — Low-multipole alignments and shapes

**What is reported:** unusual alignments among the lowest multipoles, especially quadrupole/octopole-related directions, have been reported since WMAP and discussed in Planck analyses.

A 2025 MNRAS study, *CMB low multipole alignments across WMAP and Planck data releases*, analyzes eight public full-sky releases and multipoles 2 through 61. It reports persistent alignments among l=1,2,3 and additional shape/alignment statistics, while explicitly noting a statistical penalty from the broad search. It reports power-entropy deviations at around 2 sigma or better in its framework.

Paper: https://academic.oup.com/mnras/article/539/1/542/8088428

**Caution:** the eight releases are not eight independent realizations of the Universe. The same sky is observed repeatedly, with differences in instrument, frequency coverage, processing and component separation. Persistence across releases is a useful robustness check against some processing artifacts, but it does not multiply the independent evidence eightfold.

**Required verification:** reproduce the authors' exact statistics and simulation protocol; compare frequency maps, component-separated maps, masks and data splits; quantify the look-elsewhere effect over the full multipole/statistic search.

**Status:** an active observational claim with recent literature support; significance and physical interpretation remain contested.

### E4 — Hemispherical power asymmetry

**What is reported:** several analyses find a dipole-like modulation or hemispherical difference in large-scale temperature power. The preferred direction and amplitude depend on estimator and multipole range. The effect is scale-dependent in published analyses.

A 2020 study of hemispherical variance emphasizes that the temperature asymmetry is nearly aligned with the ecliptic and that low polarization signal-to-noise limited a corresponding polarization test. It also shows that polarization-variance expectations depend on cosmological parameter uncertainty, particularly optical depth tau.

Paper: https://academic.oup.com/mnras/article/499/3/3563/5918857

**Required verification:** fix the modulation estimator and multipole range in advance; compare PR3/PR4 component-separated maps and frequency maps; use end-to-end simulations; account for scanning strategy, ecliptic alignment, masks and parameter uncertainty; test the predicted polarization counterpart with an appropriate noise/systematics model.

**Status:** reported and worth re-testing; not yet a model-independent violation of isotropy.

### E5 — CMB Cold Spot

**What is reported:** a large cold region in the southern Galactic hemisphere was identified in WMAP analyses and confirmed in Planck maps. The physical interpretation is unsettled.

Proposed explanations in the literature include a rare primordial fluctuation, a texture-like object, a line-of-sight supervoid/ISW contribution, or combinations. A supervoid explanation has been argued to be too small to explain the full temperature profile in some analyses; other work emphasizes the importance of mask and selection effects.

Example critical study: https://link.aps.org/pdf/10.1103/PhysRevD.90.103510

A review/table of proposed explanations and observational status: https://academic.oup.com/mnras/article/510/1/216/6458500

**Required verification:** separate (a) detection of the temperature feature, (b) significance of its wavelet/profile statistic after accounting for the search procedure, and (c) evidence for any associated large-scale structure. Do not treat the existence of the spot as evidence for a particular cause.

**Status:** the feature is observed; its unusualness depends on statistic and selection correction; no unique physical cause is established.

### E6 — Polarization counterparts

Planck 2018 VII analyzes Q/U and E-mode statistics and reports no unambiguous polarization detections corresponding to the temperature anomalies. Residual large-scale systematics and limitations in their simulations remain important.

This is a meaningful constraint: any proposed primordial mechanism should be confronted with its predicted polarization pattern, but current polarization sensitivity/systematics mean a non-detection is not automatically a decisive exclusion.

**Status:** no unambiguous counterpart established in the Planck analysis.

## 3. Dependence between anomalies

Muir, Adhikari & Huterer, *Covariance of CMB anomalies*, Phys. Rev. D 98, 023521 (2018), DOI https://doi.org/10.1103/PhysRevD.98.023521

The study examines eight representative large-angle features using 100,000 Gaussian simulations and 1,000 Planck FFP simulations. It finds covariance structure consistent with expectations because many statistics are functions of the angular power spectrum. It finds notable differences in quadrupole-octopole alignment covariance between simple Gaussian and FFP simulations. Its first four principal components explain about 90% of simulation variance; the first two roughly capture lack of large-angle correlations, and the next two phase-dependent features.

**Implication for this project:** do not add nominal significances as if every anomaly were independent. Joint evidence requires a joint null distribution, including map-making/foreground/systematic effects where relevant. Covariance/PCA of CMB anomaly statistics is prior art; any new covariance method must demonstrate a specific improvement or address a question not answered by this work.

## 4. What this evidence does and does not say

### Supported

- Several large-angle temperature-map statistics are unusual relative to standard Gaussian statistically isotropic Lambda-CDM ensembles under specific published analysis choices.
- Some features have been reported in both WMAP and Planck data products.
- The statistical properties of temperature data remain broadly consistent with Lambda-CDM in the Planck collaboration's overall assessment.
- Polarization has not yielded unambiguous counterparts to the temperature anomalies in Planck 2018 VII.
- Method choices, masks, selection effects, and covariance materially affect interpretation.

### Not supported by this audit

- A detection of bubble collisions.
- A detection of a multiverse.
- A demonstrated failure of the cosmological principle.
- A global significance obtained by combining all anomaly p-values.
- Treating repeated data releases as independent skies.
- A claim that the anomalies are all primordial rather than foreground, instrumental, estimator, or chance effects.

## 5. Evidence-first observational workflow

No new simulation is authorized by this document. Before any new code is written, the following source materials and methodological details must be assembled:

1. Download exact Planck PR3 and PR4 temperature/component maps, masks, beams, and relevant simulations from the Planck Legacy Archive.
2. Download the corresponding WMAP nine-year ILC and frequency maps/masks for independent-instrument comparison.
3. Create a manifest recording filenames, release, map type, frequency/component method, units, Nside, beam, mask and checksums.
4. Extract the exact definitions and preprocessing choices from Planck VII, the S_1/2 estimator papers, and the 2025 alignment paper.
5. Reproduce published *observational values* before comparing with any null simulations. Keep the observational calculation separate from the simulation code.
6. Use the exact published simulation ensembles/pipelines where available. Only create new simulations to answer a specified statistical question or calibrate a predeclared test.
7. Freeze the primary statistics and search ranges before testing any new hypothesis; report all exploratory searches and their look-elsewhere penalties.
8. Maintain an evidence ledger with positive, null and contradictory findings.

## 6. Immediate next research task

**Priority 1: S_1/2 and low large-angle TT correlation.**

This is the best first target because the published literature contains a clear methodological disagreement, explicit numerical results, and multiple public data products. The next deliverable should be a source-by-source method reconstruction:

- Planck VII: exact definition and Table 13 interpretation;
- Efstathiou et al.: full-sky/QML estimator and a posteriori selection critique;
- the WMAP/Planck persistence paper: cut-sky estimator, masks and reported p-values;
- Planck PR3/PR4 and WMAP data manifests.

Only after the observational estimators have been independently reproduced should the project proceed to an anomaly-comparison or physical-model test.

## Bibliography and data links

1. Planck Collaboration (2020), *Planck 2018 results. VII. Isotropy and statistics of the CMB*. https://doi.org/10.1051/0004-6361/201935201
2. Efstathiou, Ma & Hanson (2010), *Large-angle correlations in the cosmic microwave background*. https://academic.oup.com/mnras/article/407/4/2530/1002085
3. *Lack of large-angle TT correlations persists in WMAP and Planck* (2015). https://academic.oup.com/mnras/article/451/3/2978/1192426
4. Muir, Adhikari & Huterer (2018), *Covariance of CMB anomalies*. https://doi.org/10.1103/PhysRevD.98.023521
5. *CMB low multipole alignments across WMAP and Planck data releases* (2025). https://doi.org/10.1093/mnras/staf461
6. *Hemispherical variance anomaly and reionization optical depth* (2020). https://doi.org/10.1093/mnras/staa3049
7. Planck Legacy Archive. https://pla.esac.esa.int/pla/
8. CMB-S4 Planck PR4 data inventory. https://data.cmb-s4.org/planck_pr4.html
9. *Can a supervoid explain the Cold Spot?* https://doi.org/10.1103/PhysRevD.90.103510
