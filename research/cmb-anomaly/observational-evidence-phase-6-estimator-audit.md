# CMB observational evidence — Phase 6 estimator implementation audit

**Status:** source-code inspection completed; the decision it recorded has been carried out and superseded. Official PolSpice v03-08-03 is now built and validated against the scalar adapter, and the WMAP V-band + KQ75y9 statistic has been computed with it. See phase 7 (provenance and estimator build gate) and phase 8 (Lambda-CDM calibration).
**Decision (historical, now executed):** do not use the NASA LAMBDA Python port as the production estimator; establish the official upstream PolSpice build and validate it independently before running the observed WMAP map. **Both steps are now done.** The production estimator is the upstream PolSpice v03-08-03 executable, built from a provenance-verified archive; the scalar adapter is retained as a cross-check that agrees with it to 2.3e-07 relative on the WMAP case.

## 1. Published numerical target

Copi et al. (2015), Table 1 (without DQ correction), reports for WMAP nine-year V band with KQ75y9:

- observed cut-sky S_{1/2} = 1281.8 (μK)^4;
- simulation tail fraction = 0.101 percent.

Table 2 (with DQ-corrected maps) reports:

- observed cut-sky S_{1/2} = 1268.8 (μK)^4;
- simulation tail fraction = 0.097 percent.

These are two different map-processing cases. The repository must identify whether the acquired WMAP V-band product corresponds to the DQ-corrected or uncorrected case before selecting a comparison target. Do not pick whichever number is closer after seeing our result.

Source: https://academic.oup.com/mnras/article/451/3/2978/1192426

## 2. Official estimator software

The upstream PolSpice project describes the software as a Fortran 90 program for two-point correlation functions and angular power spectra on diffuse spherical maps. The current published release is v03-08-03 (18 September 2024). Its documented build requirements include a Fortran 90 compiler, a C compiler, HEALPix Fortran 90 library 3.60 or later, and CFITSIO.

- Official project and release page: https://www2.iap.fr/users/hivon/software/PolSpice/
- Official usage README: https://www2.iap.fr/users/hivon/software/PolSpice/README.html

**Preferred route:** build and pin the upstream PolSpice release, record its archive checksum and build environment, and run a scalar temperature map through its supported interface. Do not substitute a pseudo-C_ell calculation based only on healpy.anafast.

## 3. NASA LAMBDA Python port review

NASA LAMBDA publishes a Python port of PolSpice in its public `nasa-lambda/cmb_analysis` repository:

- Repository: https://github.com/nasa-lambda/cmb_analysis
- Implementation: https://github.com/nasa-lambda/cmb_analysis/blob/main/powerspectrum/pyspice.py
- README: https://github.com/nasa-lambda/cmb_analysis/blob/main/README.md

The module header calls it a Python implementation / port of PolSpice. The inspected public source exposes a `spice()` function, but its documented map input is a filename or a list of three HEALPix maps (I,Q,U). It constructs masked-map spectra using healpy.anafast, derives correlation functions, corrects for the mask correlation function, and transforms back to C_ell. Its dependency list includes NumPy, SciPy, Astropy, Healpy and mpi4py.

The source inspection did not establish:
- a supported scalar-only temperature input path matching our WMAP FITS table;
- a version-to-version numerical equivalence test against the official Fortran PolSpice executable;
- reproduction of the specific Copi et al. 2015 WMAP V + KQ75y9 table value;
- exact matching of all settings and conventions in that paper.

Therefore, this port is a useful independent cross-check candidate, not yet an accepted replacement for the official estimator.

## 4. Reproduction target and map-processing ambiguity

| Processing case | Published S_{1/2} | Published p |
|---|---:|---:|
| WMAP V 9yr + KQ75y9, no DQ correction (Table 1) | 1281.8 μK^4 | 0.101% |
| WMAP V 9yr + KQ75y9, DQ corrected (Table 2) | 1268.8 μK^4 | 0.097% |

The downloaded file is `wmap_band_imap_r9_9yr_V_v5.fits`. Its header and checksum are validated, but the current repository report does not establish its exact DQ-correction status relative to the paper's two table rows. This is a blocking metadata question.

## 5. Next execution gates

1. Inspect the WMAP LAMBDA product documentation and FITS metadata to establish DQ-correction status and the exact temperature field.
2. Download and checksum the official PolSpice v03-08-03 source archive.
3. Build it in a pinned Linux environment with documented HEALPix and CFITSIO versions.
4. Run upstream test/example cases and retain build logs and executable version output.
5. Prepare a scalar temperature map and binary mask input using the supported PolSpice format and documented settings.
6. Validate the output on a controlled synthetic test with known correlation/power spectrum, then compare the official binary and NASA Python port where the latter can be correctly adapted to scalar T.
7. Only after these checks, compute the observed WMAP V + KQ75y9 S_{1/2} and compare to the correct preselected Table 1 or Table 2 target.

## 6. Scope

No new simulation ensemble, p-value, full-sky reconstruction, angular-scale scan, or physical interpretation is authorized in this phase. The objective is to validate the estimator and map lineage first.

**Current scientific status:** no independently calculated observed S_{1/2} value exists yet in this repository.
