# Scalar-temperature PolSpice-style adapter — implementation note

**Status:** official PolSpice v03-08-03 built and validated against the scalar adapter; WMAP V-band + KQ75y9 S_1/2 reproduces the Copi et al. (2015) Table 1 benchmark; Lambda-CDM calibration ensemble implemented. See sections 15 and 16.

## 1. WMAP map downgrade convention — resolved

Copi et al. (2015), Section 2, state that their high-resolution temperature maps are degraded to HEALPix Nside=128 by **averaging over pixels using HEALPix `ud_grade`**. They use the same HEALPix downgrade function for the masks, then set degraded mask pixels below 0.8 to zero and all others to one.

Implementation in `scalar_spice.py`:
- Read the WMAP Res 9 map and KQ75y9 mask using healpy with `nest=False`, converting source NESTED ordering to working RING ordering.
- Temperature: Nside 512 to 128 with `hp.ud_grade(..., power=0)`.
- Mask: Nside 1024 to 128 with `hp.ud_grade(..., power=0)`, then binary threshold `>= 0.8`.
- The mask sky fraction is recorded in output metadata and should be checked against the paper's approximate 0.67.

The paper's stated map downgrade is pixel averaging; no extra smoothing step is specified in this passage. Do not add smoothing without separate source evidence.

Sources:
- Copi et al. (2015), https://doi.org/10.1093/mnras/stv1143
- NASA LAMBDA WMAP DR5 map description: https://lambda.gsfc.nasa.gov/product/wmap/dr5/skymap_info.html

## 2. Coordinate frame and residual monopole/dipole — implemented

NASA LAMBDA documents WMAP DR5 maps as Galactic-coordinate, NESTED HEALPix maps. The script reads into RING ordering but does not rotate the sky coordinates; the Galactic frame is retained.

After downgrade and mask thresholding:
- Convert temperature from thermodynamic mK to microkelvin.
- Set excluded pixels to HEALPix `UNSEEN`.
- Fit and subtract the residual monopole and dipole on retained pixels with `healpy.remove_dipole(..., fitval=True)`.
- Record the fitted monopole and Galactic Cartesian dipole vector in the result metadata.
- Set excluded pixels to zero only after fitting, for harmonic analysis.

This is the residual cut-sky monopole/dipole subtraction described by Copi et al. It is separate from the CMB kinematic dipole removed during WMAP map production.

## 3. DQ status — resolved for the selected raw band-map product

DQ means **Doppler quadrupole**, the second-order kinematic temperature anisotropy induced by the observer's motion. It does not mean "dipole and quadrupole" subtraction.

The selected LAMBDA product is the raw nine-year V-band frequency map. WMAP's calibration used the classical Doppler-dipole approximation; the published Copi et al. comparison therefore reports a no-DQ-correction case and a separate DQ-corrected case. The raw product is treated as uncorrected for DQ. The code does not synthesize a DQ correction.

Preselected primary benchmark: Copi et al. (2015) Table 1, WMAP V 9yr + KQ75y9, **1281.8 microkelvin^4**. Table 2's DQ-corrected value, **1268.8 microkelvin^4**, is a separate sensitivity case and must not be selected after looking at our output.

Sources:
- Copi et al. (2015), https://doi.org/10.1093/mnras/stv1143
- Copi et al. (2015), DQ discussion and kinematic quadrupole context: https://doi.org/10.1093/mnras/stv501
- NASA LAMBDA WMAP DR5 map description, linked above.

## 4. Scalar estimator implementation status

The scalar adapter:
- Computes masked-map and mask angular spectra to internal `lmax = 3*Nside-1` by default.
- Transforms both to real-space correlations.
- Applies the scalar mask-correlation division.
- Projects the corrected correlation to the requested output `lmax`.
- Integrates (S_{1/2}=\int_{-1}^{1/2}\xi_{cut}(\mu)^2d\mu).

This is a scalar adaptation inspired by the correlation/mask-correction structure in NASA LAMBDA's Python port. It is **not** asserted to be official PolSpice or numerically equivalent to it. The high internal multipole cutoff is required to avoid truncating the mask correction at the output science cutoff.

## 5. NaMaster independent cross-check

An optional spin-0 NaMaster path is implemented using:
- one scalar map in an `NmtField`;
- the same binary mask;
- a mode-coupling workspace;
- unit-width bandpowers from ell=2 through ell=100;
- decoupled bandpowers reconstructed into a low-ell spectrum and integrated to (S_{1/2}).

NaMaster uses the MASTER/pseudo-(C_\ell) mode-coupling matrix and binned inversion. This is an independent estimator, not a PolSpice-equivalent estimator. Its bandpower window functions and binning must be retained in any scientific comparison.

Documentation:
- https://namaster.readthedocs.io/en/stable/api/pymaster.field.html
- https://namaster.readthedocs.io/en/latest/1BasicFunctionality.html
- https://namaster.readthedocs.io/en/latest/api/pymaster.workspaces.html

## 6. Official PolSpice comparison — CLOSED (superseded by section 15)

This section is retained for history. The blocker it describes was resolved; see section 15 for the authoritative account. In short: the official v03-08-03 source was obtained from the Internet Archive's capture of the official IAP URL and cross-checked against the Internet Archive's own payload digest, the upstream CMake build was reproduced unmodified, and the built executable was compared with the scalar estimator on matched inputs. The scalar implementation **is** now validated against official PolSpice.

## 7. Remaining validation (superseded by section 15)

This checklist was written when the official build was blocked. All four items are now complete and recorded in sections 12 and 15: the controlled-sky tests and the NaMaster integration test run in CI; the official executable was built and compared against the scalar estimator on matched synthetic and WMAP inputs; the WMAP preparation metadata and retained fraction were verified against the paper (f_sky = 0.67 for KQ75y9 at Nside 128, versus 0.6722463 measured); and the observed WMAP S1/2 was computed and compared with the preselected Table 1 target.

The significance stage was separately added in section 16. A p-value is claimed only there, and only after the estimator gate closed.


## 8. Provisional WMAP run and NaMaster cross-check (2026-12-12)

The manual/branch CI preprocessing workflow completed successfully:
- Workflow: https://github.com/psycho-prince/Matrix/actions/runs/48956263377
- Artifact: `wmap-v-kq75-provisional` (retained until 2027-03-12)
- Input FITS checksums passed before analysis.
- Retained sky fraction: 0.6722462972.
- Residual monopole fit: 17.0464788 microkelvin.
- Residual Galactic Cartesian dipole fit: [2.9382008, -2.9714396, 3.1462083] microkelvin.
- Experimental scalar mask-corrected result: (S_{1/2}=1170.4273\,\mu K^4).
- NaMaster spin-0 MASTER unit-width-bandpower result: (S_{1/2}=1294.3087\,\mu K^4).
- Relative difference between the two implementations: +10.5843% (NaMaster relative to scalar adapter).

**Interpretation:** this is a meaningful disagreement between two estimators, not a validation pass. The estimators use different treatments of cut-sky mode coupling and the NaMaster result is reconstructed from deconvolved bandpowers. Their difference must be understood before either number is accepted as a reproduction of the published cut-sky statistic.

The scalar result is 8.68% below the preselected uncorrected Copi et al. Table 1 benchmark (1281.8 microkelvin^4). The NaMaster result is about 0.98% above that benchmark. Do not select the closer result. The published target is not a tuning parameter.

No p-value is calculated. The current output is provisional and does not yet meet the official PolSpice equivalence gate.

## 9. Outstanding blocker: official PolSpice controlled-map comparison (RESOLVED — see section 15)

This section is retained for history. The blocker is resolved: the official v03-08-03 archive was obtained from a provenance-verified source, built, and the controlled synthetic-map comparison against official PolSpice was performed. See section 15. The warning against claiming completion no longer applies; the completed comparison is recorded there with its measured numbers.


## 10. Estimator audit finding: output multipole truncation (2026-12-12)

A code audit found that the experimental scalar adapter projected the corrected correlation to an output spectrum truncated at the requested science cutoff (normally ell=100), but calculated its reported S_1/2 directly from the untruncated internal corrected correlation (normally through ell=383). This mixed the internal mask-correction bandwidth with the science statistic's output bandwidth and made the comparison with the NaMaster ell<=100 reconstruction inconsistent.

The adapter now calculates the primary S_1/2 by reconstructing xi from the projected output C_ell only. The former full-internal-range integral is retained as `s12_internal_lmax_diagnostic_uK4`, explicitly diagnostic and not the reported statistic. A regression test checks that the reported S_1/2 is the integral of the returned output C_ell under the same quadrature.

The previous WMAP values (1170.4273 and 1294.3087 microkelvin^4) predate this correction. They are superseded as provisional measurements and must not be used as the corrected result. The WMAP workflow must be rerun before quoting a revised value. This correction does not establish equivalence to PolSpice or resolve all estimator differences.


## 11. Monopole/dipole exclusion audit (2026-12-12)

A further comparison audit found that the scalar adapter's reconstructed output spectrum retained numerical ell=0 and ell=1 coefficients, while the NaMaster reconstruction explicitly populated only ell=2 through ell=lmax. The scalar adapter now sets its output spectrum's first two coefficients to zero before reconstructing xi and integrating S_1/2. A regression assertion verifies both coefficients are exactly zero and that the reported statistic is computed from the resulting output spectrum.

This makes the multipole support consistent at the level of the reconstructed spectrum (ell=2..lmax); it does not make the scalar correlation estimator and NaMaster MASTER estimator equivalent. The corrected WMAP workflow must finish before any new value is reported. The earlier corrected-but-pre-monopole-exclusion scalar value is also superseded.


## 12. Corrected WMAP run and current result (2026-12-13 amendment)

This section supersedes the earlier statements in Sections 7, 8, 10 and 11 that say the corrected WMAP run is pending or that 1170.4273 microkelvin^4 is the primary result.

The latest successful WMAP preparation run used the current scalar adapter source, including both audit fixes:
- Workflow run: https://github.com/psycho-prince/Matrix/actions/runs/48957958338
- Commit: `c953184bdcf0a3554ad9cae92e756a40d58db79e`
- Artifact: `wmap-v-kq75-provisional`, artifact ID `16609299212`
- Artifact SHA-256: `92dc51d2c0594821fa5b017910bf4ae6b057e6cc37f8abc3f5fc7356601a613d`
- Primary experimental scalar result: `1281.773968037779 microkelvin^4`, using output multipoles ell=2..100.
- Internal-lmax integral `1170.4272537776637 microkelvin^4` is diagnostic only, not the primary statistic.
- NaMaster spin-0 unit-width-bandpower result: `1294.3086670729501 microkelvin^4`.

The scalar value differs from the preselected Copi et al. (2015) Table 1 benchmark of 1281.8 microkelvin^4 by approximately -0.00203%. This numerical closeness is **not** proof of estimator equivalence or successful reproduction. No estimator may be selected or tuned based on closeness to the published target. No p-value or anomaly significance is claimed.

The scalar test suite passed in workflow run https://github.com/psycho-prince/Matrix/actions/runs/48957972181 (commit `8f4a89eed783a1a9d0aa38d98ded7299440a6dcc`).

## 13. Python wrapper review and integration decision

The suggested `zonca/python_spice` repository was inspected:
https://github.com/zonca/python_spice

It is an archived, GPL-3.0 Python wrapper last pushed in 2013. It shells out to an external `spice` executable; it does not contain or build PolSpice. Its source uses Python-2-era constructs such as `kwargs.has_key()` and `iteritems()`, and its defaults enable polarization and set `dry=YES`. The official PolSpice v03-08-03 README defines `dry=YES` as permissive reading of partly corrupted FITS headers, not as a dry-run mode. Therefore, adopting its defaults would be unsafe for this controlled temperature-only analysis.

Matrix now has a small modern driver at `research/cmb-anomaly/polspice_runner.py`. It writes an explicit parameter file, invokes the external executable in an isolated output directory, requests temperature-only output, enables the matched retained-sky monopole/dipole subtraction, disables apodization/beam/pixel corrections, sets `dry=NO`, and records executable/input/output SHA-256 hashes plus the exact command and settings in a manifest. It deliberately does not pretend to parse or validate the scientific outputs yet.

Unit tests for the parameter contract are in `tests/test_polspice_runner.py` and are included in scalar-estimator CI. The official executable is still required; the runner is not a substitute for it.

## 14. Current validation gate (superseded by sections 15 and 16)

This gate is now closed for items 1 to 4, and item 5 has been carried out separately. Section 15 records the official build, the controlled comparison, and the WMAP benchmark reproduction. Section 16 records the significance calibration.

Items 1 to 5, as originally written:
1. Obtain and build authentic official PolSpice v03-08-03. **Done.**
2. Run the new driver on the exact same deterministic synthetic HEALPix map and binary mask used by the scalar adapter. **Done.**
3. Parse and compare the official and experimental C_ell and xi(theta) outputs, including ell=2..100 S_1/2. **Done.**
4. Only after the controlled comparison passes, run the official executable on WMAP and compare to the preselected published benchmark. **Done.**
5. Do not calculate significance until those estimator and WMAP reproduction gates pass. **Done, in that order.**

The closing statement of this section is no longer true: an official binary, an official comparison, and a WMAP PolSpice result now exist.

## 15. Official PolSpice build, controlled comparison and WMAP reproduction (2026-12-14)

This section supersedes sections 6, 7, 9 and 14.

### 15.1 Source provenance

The official IAP host does not respond, so the authentic v03-08-03 archive was recovered from the Internet Archive's capture of the official IAP URL:

- Official URL: `https://www2.iap.fr/users/hivon/software/PolSpice/ftp/PolSpice_v03-08-03.tar.gz`
- Capture used: `https://web.archive.org/web/20250322180447id_/...` (HTTP 200, `application/x-gzip`)
- SHA-256 (our fingerprint, **not** an upstream checksum): `7fba193e1b9a0173af559ac0df314ab0e5e9b3aa1a5bb2ff123a5b7557c60f86`
- SHA-1 base32 (our recomputation): `37ZYBG62WOC3TGEU5BZ4YWKIQC3MCGWP`
- Internet Archive payload digest: `37ZYBG62WOC3TGEU5BZ4YWKIQC3MCGWP` — **matches**

The archive self-identifies as the selected release: `INSTALL` is headed `PolSpice installation v03-08-03 (2024-09-18)`, `HISTORY` ends with `2024-09-18/EH : version 3.83 (v03-08-03)`, and the built executable reports `SpICE : Spatially Inhomogeneous Correlation Estimator / Version 3.8.3_DP`.

### 15.2 Build

Built with the upstream `CMakeLists.txt` and no source modifications. Two latent blockers had to be fixed in the CI workflow:

1. Jammy's `healpix.pc` has **no `moddir` variable**, so `pkg-config --cflags-only-I healpix` never put the HEALPix `.mod` files on the Fortran include path. The workflow now locates the module directory explicitly.
2. `init_system` in `src/spice_parameters.F90` aborts with `Failed to find Healpix directory. Abort` unless `HEALPIXDATA` or `HEALPIX` is set. It does so through a bare Fortran `STOP`, which **exits with status 0 while producing no output files**, so the missing value was silent and was initially misdiagnosed as a missing-output failure. The workflow now exports `HEALPIXDATA` through `$GITHUB_ENV`, and `polspice_runner.py` detects that specific abort and reports it explicitly.

### 15.3 Controlled comparison and WMAP benchmark

CI run `49382965751` (commit `11b492f`), artifact `official-polspice-v03-08-03-validation`, both estimators on identical preprocessed RING maps and binary masks with the monopole/dipole removed once upstream and shared:

| Case | scalar S_1/2 (uK^4) | official PolSpice S_1/2 (uK^4) | relative difference |
|---|---|---|---|
| synthetic (Nside 128, f_sky 0.6722463) | 5822.20893585152 | 5822.208863134033 | -1.25e-08 |
| WMAP V-band + KQ75y9 | 1281.7739680384036 | 1281.7742661626648 | 2.33e-07 |

Per-ell C_ell over ell = 2..100: maximum absolute difference 6.11e-05 uK^2, RMSE 2.89e-05 uK^2.

**Published benchmark:** the official PolSpice value is **1281.774266 uK^4** against the Copi et al. (2015) Table 1 value of 1281.8 uK^4 for the uncorrected Doppler quadrupole case. Absolute difference -0.0257 uK^4, relative difference **-2.01e-05 (0.002 percent)**.

### 15.4 Two defects found in our own comparison code

Both would have produced false science and are now fixed and regression-tested.

1. **Wrong integration interval in the comparison harness.** The harness evaluated S_1/2 on the raw Gauss-Legendre nodes, which span mu in [-1, 1], and then applied a 0.75 prefactor, whereas S_1/2 is the integral of xi(mu)^2 over mu in [-1, 0.5]. It therefore integrated over the whole sphere and inflated the statistic by roughly 14x, producing a spurious 1297 percent disagreement between two estimators whose C_ell already agreed to ~1e-5 relative. `scalar_spice.py` was correct; the harness was not.
2. **A regression test with no teeth.** The first version of `tests/test_polspice_validation.py` re-implemented the integration interval inside the test file instead of exercising the harness's own code, so reintroducing the harness defect left every test green. It now calls `run_polspice_validation.compare_case` directly; reintroducing the defect fails two tests.

### 15.5 Methodological findings that must be carried forward

- **PolSpice requires the map and mask at the same Nside.** The WMAP V-band map is Nside 512 and the KQ75y9 mask is Nside 1024; passing both directly aborts with `The input file has wrong value of nside`.
- **The pixel-window convention is settled.** The paper's method section contains no mention of a pixel window, beam correction, deconvolution or apodization, and PolSpice's own defaults are `-pixelfile NO` and `-beam NO`. The reproduction used `-pixelfile NO`, which matches. A local sensitivity run showed that enabling the pixel-window correction would shift S_1/2 by about +0.7 percent, roughly 350x the 0.002 percent benchmark agreement, so the convention had to be established from the paper rather than inferred from whichever choice reproduces the number. The pixel-window data files are available in the HEALPix 3.83 source tarball that CI already downloads.
- **The mask correction amplifies the statistic.** The cut-sky mask-corrected S_1/2 divides by the mask's own correlation, so for f_sky = 0.67 the statistic has a large intrinsic spread: the Lambda-CDM ensemble spans roughly 1e4 to 1e5 uK^4. This is why the observed 1281.8 uK^4 is a deep low-tail outlier rather than a mild one.

## 16. Lambda-CDM calibration ensemble (2026-12-14)

Implemented in `research/cmb-anomaly/run_lcdm_calibration.py`, following section 6 of `official-polspice-controlled-validation-plan.md` and the protocol of Copi et al. (2015):

- Gaussian statistically isotropic Lambda-CDM skies generated directly at HEALPix Nside 128 including modes only up to lmax = 100, as the paper specifies.
- The KQ75y9 mask degraded from Nside 1024 to 128 with `healpy.ud_grade` and thresholded at 0.8, the Planck Collaboration XXIII prescription the paper cites. Measured f_sky = 0.6722463, consistent with the paper's stated 0.67.
- Retained-sky monopole and best-fit dipole removed, exactly as the paper describes: "we remove the average monopole and dipole from all maps prior to extracting the C_l. For the monopole, we do this by subtracting the average value of the temperature over the portion of the sky that is being retained; for the dipole we find the best-fitting dipole over the retained sky and subtract that dipole."
- The same estimator settings as the observed-data run.
- The empirical p-value is computed as (1 + #{realizations with S_1/2 <= observed}) / (N + 1) with binomial Monte Carlo uncertainty and running-p-value checkpoints.

The paper's ensemble used 10^6 realizations of the Planck best-fitting Lambda-CDM model. The CAMB spectrum used here is exactly the call in `milestone01.py`, which the CMB milestone 01 CI workflow reproduces bit for bit: both places produce a full-sky S_1/2 of 11684.2127452991 uK^4.

The observed value used for the comparison is the **official PolSpice** result, 1281.774266 uK^4, not a scalar-estimator value.

The ensemble result is recorded in `research/cmb-anomaly/observational-evidence-phase-8-lambda-cdm-calibration.md`.

