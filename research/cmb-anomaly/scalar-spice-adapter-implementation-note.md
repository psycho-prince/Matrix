# Scalar-temperature PolSpice-style adapter — implementation note

**Status:** WMAP preprocessing convention documented and implemented; scalar adapter extended; controlled mathematical tests and NaMaster cross-check path added. Official PolSpice binary comparison remains blocked by upstream source-host timeouts.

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

## 6. Official PolSpice comparison — blocked, not claimed

Official PolSpice v03-08-03 documentation identifies the supported scalar temperature use case and the `subav` / `subdipole` controls. However, the prior GitHub Actions attempts to retrieve the official v03-08-03 source from both official IAP hosts timed out. The HEALPix dependency was prepared, but the PolSpice source was not downloaded, compiled, or executed.

Therefore no official PolSpice controlled-map comparison has yet occurred. Do not describe the current scalar implementation as validated against PolSpice.

Next required action: obtain the official v03-08-03 archive from the maintainers or a verified mirror, record its checksum, build it, then run matched controlled scalar maps and masks through both implementations with identical monopole/dipole, lmax, apodization and mask settings.

## 7. Remaining validation

- Run the revised controlled-sky tests and NaMaster integration test in CI.
- Compare the scalar adapter and NaMaster on identical deterministic masked synthetic maps; explain expected estimator differences.
- Obtain and build official PolSpice before claiming equivalence.
- Verify the WMAP preparation output metadata and retained fraction against the paper.
- Only after those checks, compute the observed WMAP S1/2 and compare with the preselected Table 1 target.

No WMAP observed S1/2 or significance result is claimed in this note.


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

## 9. Outstanding blocker: official PolSpice controlled-map comparison

The official v03-08-03 source download from both IAP endpoints has timed out from GitHub Actions in previous attempts. No official binary was built. A controlled synthetic-map comparison against official PolSpice therefore remains unperformed. This is the sole major requested comparison still blocked by external source availability; do not claim it has been completed.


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

## 14. Current validation gate

The remaining scientific gate is unchanged:
1. Obtain and build authentic official PolSpice v03-08-03.
2. Run the new driver on the exact same deterministic synthetic HEALPix map and binary mask used by the scalar adapter.
3. Parse and compare the official and experimental C_ell and xi(theta) outputs, including ell=2..100 S_1/2.
4. Only after the controlled comparison passes, run the official executable on WMAP and compare to the preselected published benchmark.
5. Do not calculate significance until those estimator and WMAP reproduction gates pass.

The latest official-source build attempt failed before compilation because all configured official IAP download endpoints timed out. No official binary, official comparison, or WMAP PolSpice result exists yet.
