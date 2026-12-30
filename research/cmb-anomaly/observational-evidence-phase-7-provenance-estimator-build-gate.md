# CMB observational evidence — Phase 7 provenance and estimator build gate

**Status:** WMAP FITS provenance extraction expanded; PolSpice build not yet executed; no CMB statistic calculated.

## 1. WMAP product lineage: current finding

The acquired temperature map is the official LAMBDA WMAP DR5 nine-year coadded V-band Res 9 product, filename `wmap_band_imap_r9_9yr_V_v5.fits`. LAMBDA lists this file as the V-band full-nine-year product with delivery date 2012-11-11.

Source: https://lambda.gsfc.nasa.gov/product/wmap/dr5/maps_band_r9_i_9yr_get.html

The public product listing establishes the identity and release date, but the listing inspected in this phase does **not** state whether the file is the DQ-corrected variant used for Copi et al. (2015) Table 2 or the uncorrected variant used for Table 1. Therefore DQ status remains unresolved. The published values must remain separate:
- Table 1, no DQ correction: 1281.8 μK⁴.
- Table 2, DQ corrected: 1268.8 μK⁴.

No benchmark is selected until the exact map-processing lineage is established independently.

## 2. FITS provenance audit expanded

The WMAP FITS validation script now records:
- Binary-table column names, FITS formats, units, and dimensions.
- FITS HISTORY and COMMENT cards for each HDU.
- Existing map/mask dimensions, ordering, checksums, and mask QA.

This is metadata inspection only. An absent HISTORY/COMMENT entry or absent DQ keyword is not proof that DQ correction was or was not applied. The expanded report must be inspected alongside the LAMBDA product documentation and the Copi et al. paper's map-processing description.

## 3. Official estimator build requirements

The upstream PolSpice release page identifies v03-08-03 dated 2024-09-18. Its documented requirements include:
- Fortran 90 compiler.
- C compiler.
- HEALPix Fortran 90 library 3.60 or later.
- CFITSIO (the HEALPix dependency; CFITSIO 3.44 or later is recommended).

Sources:
- https://www2.iap.fr/users/hivon/software/PolSpice/
- https://www2.iap.fr/users/hivon/software/PolSpice/README.html

The official README states the executable interface is `spice` with keyword/value arguments or an input parameter file. It also documents that mask/weight presence changes the operation order: the map is masked first, then its weighted average is subtracted, before the masked-map and mask spectra/correlation functions are evaluated. This matters for matching the paper's monopole/dipole and cut-sky conventions.

## 4. Execution gates

1. Inspect the newly expanded WMAP FITS report, especially the temperature column schema and provenance cards.
2. Resolve DQ status using authoritative WMAP product documentation or the paper's exact input-file lineage. Do not infer it from whichever benchmark is numerically closer.
3. Pin the official PolSpice v03-08-03 source archive by URL and SHA-256.
4. Build in a pinned Linux environment with explicit compiler, HEALPix, and CFITSIO versions; retain logs and executable version output.
5. Run upstream example/test cases and verify scalar temperature-map input syntax.
6. Only after map lineage, estimator build, and method conventions are verified, prepare the observed-data run. No p-value or simulation ensemble is part of this phase.

## 5. Scientific status

No observed WMAP (S_{1/2}) value has been independently computed. No anomaly significance, physical interpretation, or multiverse/bubble-collision claim follows from this phase.
