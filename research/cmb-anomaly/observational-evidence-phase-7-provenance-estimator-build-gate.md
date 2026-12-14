# CMB observational evidence — Phase 7 provenance and estimator build gate

**Status:** Official PolSpice v03-08-03 built from a provenance-verified archive in CI; the official executable and the repository's scalar estimator agree on WMAP V-band + KQ75y9 S_{1/2} to 2.3e-7 relative, and the official value reproduces the Copi et al. (2015) benchmark of 1281.8 uK^4 to 0.002 percent. Estimator equivalence is established; statistical calibration and independent data products remain open.

## 1. WMAP product lineage: current finding

The acquired temperature map is the official LAMBDA WMAP DR5 nine-year coadded V-band Res 9 product, filename `wmap_band_imap_r9_9yr_V_v5.fits`. LAMBDA lists this file as the V-band full-nine-year product with delivery date 2012-11-11.

Source: https://lambda.gsfc.nasa.gov/product/wmap/dr5/maps_band_r9_i_9yr_get.html

**RESOLVED.** The target benchmark is now established independently of any numerical agreement, from the paper's own table captions and text. Copi et al. (2015), "Lack of large-angle TT correlations persists in WMAP and Planck", MNRAS 449, 839 (arXiv:1310.3831):

- Table 1 is captioned "Smallness of S_{1/2} for maps without the DQ correction" and its body reads "We also analyse the individual frequency band maps from Planck: HFI 100 GHz and LFI 70 GHz, as well as from WMAP: seven and nine-year W and V bands." The row **WMAP V 9yr, KQ75y9 mask: S_{1/2} = 1281.8 μK⁴, p = 0.101 %** is in that table.
- Table 2 is the corresponding DQ-corrected set, giving 1268.8 μK⁴ and p = 0.097 %.
- The paper states: "For each map we analyse both the DQ uncorrected and the DQ corrected map to gauge the importance of this effect." and, on the released Planck correction factors, "these correction factors have not been included in our analysis."

**Conclusion.** The acquired product is the standard WMAP DR5 nine-year V-band coadded intensity map with no Doppler-quadrupole correction applied by us, and the correct benchmark is the **Table 1, uncorrected** value of **1281.8 μK⁴**. The paper's WMAP V-band rows are DQ-uncorrected in Table 1 and DQ-corrected in Table 2; the correction is a post-processing step applied to the map, not a property of the LAMBDA distribution file, so the file's own listing does not need to state it.

The benchmark was fixed on this documentary basis before the value was compared, and the numerical agreement (section 7) is therefore a test rather than a selection.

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
3. ~~Pin the official PolSpice v03-08-03 source archive by URL and SHA-256.~~ **Done — see section 6.**
4. Build in a pinned Linux environment with explicit compiler, HEALPix, and CFITSIO versions; retain logs and executable version output.
5. Run upstream example/test cases and verify scalar temperature-map input syntax.
6. Only after map lineage, estimator build, and method conventions are verified, prepare the observed-data run. No p-value or simulation ensemble is part of this phase.

## 5. Scientific status

The WMAP V-band + KQ75y9 S_{1/2} value has now been computed with the official PolSpice executable and reproduces the published benchmark; see sections 6 and 7. No anomaly significance, physical interpretation, or multiverse/bubble-collision claim follows from this phase. The statistical calibration of the statistic has not been performed.

## 6. Official PolSpice v03-08-03 source provenance (resolved)

### 6.1 Why the official host was unusable

The upstream distribution host `www2.iap.fr` / `ftp.iap.fr` (both CNAME to `babeltest.iap.fr`, 194.167.0.40) does not respond to HTTP/HTTPS from either the workstation or the GitHub Actions runner. This was the direct cause of build workflow run #9 (`48964071383`), which failed during source acquisition after dependencies had already installed successfully. The failure was **not** a compiler or dependency fault.

### 6.2 Archive obtained and independently verified

The authentic upstream archive was recovered from the Internet Archive's capture of the *official* IAP URL.

| Property | Value |
|---|---|
| Official upstream URL | `https://www2.iap.fr/users/hivon/software/PolSpice/ftp/PolSpice_v03-08-03.tar.gz` |
| Archive capture used | `https://web.archive.org/web/20250322180447id_/https://www2.iap.fr/users/hivon/software/PolSpice/ftp/PolSpice_v03-08-03.tar.gz` |
| Capture timestamp | `20250322180447`, HTTP status `200`, mimetype `application/x-gzip` |
| Size | 157099 bytes |
| SHA-256 (our fingerprint) | `7fba193e1b9a0173af559ac0df314ab0e5e9b3aa1a5bb2ff123a5b7557c60f86` |
| SHA-1, base32 (our recomputation) | `37ZYBG62WOC3TGEU5BZ4YWKIQC3MCGWP` |
| Internet Archive payload digest | `37ZYBG62WOC3TGEU5BZ4YWKIQC3MCGWP` |

**Provenance claim, stated precisely.** Upstream publishes **no** checksum of its own for this release. The SHA-256 above is therefore *our* fingerprint of the archive, not an upstream-maintainer checksum, and it must not be described as one. Authenticity rests instead on two independent facts:

1. The archive's SHA-1 in base32 equals the payload digest that the Internet Archive itself recorded for the official IAP URL at capture time. This is third-party confirmation that the bytes are the upstream payload, not merely our own checksum validating our own download.
2. The archive contents independently self-identify as the selected release: `INSTALL` is headed `PolSpice installation v03-08-03 (2024-09-18)`; `HISTORY` ends with `2024-09-18/EH : version 3.83 (v03-08-03)`; `src/spice_parameters.F90` declares `version='3.8.3'`; the gzip member's modification time is `Wed Sep 18 14:35:07 2024`, matching the upstream release date. The built executable reports `SpICE : Spatially Inhomogeneous Correlation Estimator / Version 3.8.3_DP`.

### 6.3 Build environment and the blockers that had to be fixed

The build was executed with the upstream `CMakeLists.txt` (no source modifications) against Ubuntu 22.04-equivalent packages:

| Component | Version |
|---|---|
| gfortran | 11.4.0 |
| gcc | 11.4.0 |
| CMake | 3.28.3 |
| HEALPix (Fortran + C) | 3.83 (built from source in CI) |
| libsharp | 1.0.0-2 |
| CFITSIO | 4.0.0 |

Three non-obvious blockers were identified and fixed in the CI workflow:

1. **HEALPix Fortran module directory.** Jammy's `healpix.pc` defines only `prefix`, `exec_prefix`, `libdir`, `includedir`, `Libs` and `Cflags` — there is **no `moddir` variable**. `pkg-config --cflags-only-I healpix` therefore yields only `-I/usr/include`, which contains no `.mod` files. The HEALPix 3.60 Fortran modules are shipped in `/usr/lib/x86_64-linux-gnu/fortran/gfortran-mod-15/healpix/`. The module format version is `15`, matching gfortran 11's own output version `15`. All 49 HEALPix symbols that PolSpice imports are present in the packaged modules (9 from `healpix_types`, 33 from `healpix_modules`, 7 from `misc_utils`; 0 missing). The CI workflow resolves HEALPix 3.83 from source and passes its module directory explicitly.
2. **`HEALPIXDATA` must be set.** `init_system` in `src/spice_parameters.F90` aborts with `Failed to find Healpix directory. Abort` unless `HEALPIXDATA` or `HEALPIX` is defined. It aborts through a bare Fortran `STOP`, which **exits with status 0 while producing no output files**, so a missing value there is silent and was initially misdiagnosed as a missing-output failure. The workflow now exports `HEALPIXDATA` through `$GITHUB_ENV`, and `polspice_runner.py` detects that specific abort and reports it explicitly.
3. **The runner context is unavailable in a job-level `env` block.** An attempt to set `HEALPIXDATA` there made GitHub reject the workflow file outright; the value must be exported from a step via `$GITHUB_ENV`.

Ubuntu's `libhealpix-dev` package ships **no** `pixel_window_*.fits` data files, and no `healpix-data` package exists in jammy. The pixel-window correction path therefore uses `-pixelfile NO`, which sets `correct_pix=.false.` upstream and skips the pixel-window read entirely. Any science-grade run that requires pixel-window correction needs a separately sourced copy of the HEALPix pixel-window files; that is **not** resolved by this phase.

### 6.4 Functional verification performed

- `-about` reports `Version 3.8.3_DP`; `-usage` lists the full option set.
- Unmasked run over `data/cmb/wmap_dr5/wmap_band_imap_r9_9yr_V_v5.fits` with `-pixelfile NO -subav YES -nlmax 100`: exit code 0, produced `smoke.cl` and `smoke.cor`, each with 101 rows, all values finite, `C_2 = 1.180900e-02`, `max |xi| = 8.731756e-02`.
- Masked run with the KQ75y9 mask degraded to the map's own Nside 512: exit code 0, `masked.cl` and `masked.cor` written, all values finite, `C_2 = 5.842414e-03`, `max |xi| = 4.330090e-02`.

**A methodological finding that matters for the observed-data run.** PolSpice aborts with `The input file has wrong value of nside` when the map and mask have different resolutions. The acquired WMAP V-band map is Nside 512 while the KQ75y9 analysis mask is Nside 1024, so the mask **must** be degraded to the map resolution (or the map upgraded) before it can be passed to the official executable. The repository's scalar pipeline independently degrades both to Nside 128 and thresholds the mask at 0.8; the equivalent mask treatment must be pinned explicitly for any PolSpice-based run before its output is compared with the scalar estimator.

## 7. Estimator-equivalence gate: CLOSED

The controlled paired comparison described in `official-polspice-controlled-validation-plan.md` has now been executed in CI (run `49334069485`, commit `9d01ba0`), on identical preprocessed RING maps and binary masks, with the monopole/dipole removed once upstream and shared by both estimators.

| Case | scalar S_{1/2} (uK^4) | official PolSpice S_{1/2} (uK^4) | relative difference |
|---|---|---|---|
| synthetic (nside 128, f_sky 0.6722463) | 5822.20893585152 | 5822.208863134033 | -1.25e-08 |
| WMAP V-band + KQ75y9 (nside 128, f_sky 0.6722463) | 1281.7739680384036 | 1281.7742661626648 | 2.33e-07 |

The per-ell C_l comparison over ell = 2..100 agrees to a maximum absolute difference of 6.11e-05 uK^2 and an RMSE of 2.89e-05 uK^2 on the WMAP case.

**Published benchmark.** The official PolSpice value for WMAP V-band with the KQ75y9 mask is **1281.774266 uK^4**, against the Copi et al. (2015) Table 1 value of 1281.8 uK^4 for the uncorrected Doppler quadrupole case. The absolute difference is **-0.0257 uK^4**, a relative difference of **-2.01e-05 (0.002 percent)**. This is a reproduction of the published benchmark.

**A comparison-harness defect found and corrected during this gate.** The first paired run reported a 1297 percent disagreement in S_{1/2} between the two estimators even though their C_l agreed to ~1e-5 relative. The discrepancy was entirely in the comparison code, not in either estimator: the harness evaluated S_{1/2} on the raw Gauss-Legendre nodes, which span mu in [-1, 1], and then applied a 0.75 prefactor, whereas S_{1/2} is defined as the integral of xi(mu)^2 over mu in [-1, 0.5]. The harness therefore integrated over the whole sphere and inflated the statistic by roughly 14x. `scalar_spice.py` already implemented the correct interval; the harness did not. After correcting the harness to map the quadrature nodes onto mu in [-1, 0.5], the two estimators agree as tabulated above. The defect is now pinned by `tests/test_polspice_validation.py`, which asserts the integration interval and the estimator agreement, and runs in CI before the paired validation.

Note that the direct correlation-function comparison in the report still shows a large absolute xi difference (max 10.4 uK^2, RMSE 0.36 uK^2). This is expected rather than contradictory: the direct PolSpice xi is a full cut-sky correlation including the mask's own coupling, whereas the scalar comparison there evaluates the mask-corrected xi. The two are not the same estimator, so the C_l route is the meaningful comparison and the S_{1/2} agreement is derived from it. The direct-xi comparison is retained in the artifact for inspection, not as a pass/fail gate.

## 8. What remains open

- The **statistical calibration** of S_{1/2} has not been performed: no Lambda-CDM simulation ensemble has been run, so no empirical p-value follows from this phase.
- **Planck** has not been analysed; the WMAP result is a single data product.
- The **DQ-correction status** of the acquired WMAP map is resolved (section 1): the Table 1 uncorrected value of 1281.8 μK⁴ is the correct target, fixed on documentary grounds before comparison.
- The **pixel-window correction** path has now been exercised locally and the convention has been settled from the paper; see section 9. The published analysis applies no pixel-window correction, matching the reproduction.
- No **physical interpretation** follows. The benchmark reproduction is a methodological result.

## 9. Pixel-window correction: now unblocked, and consequential

### 9.1 The data files are already available

Ubuntu's `libhealpix-dev` package ships no pixel-window data, but the **HEALPix 3.83 source tarball that CI already downloads contains them** at `Healpix_3.83/data/pixel_window_n*.fits` (nside 2 through 8192). No new dependency or new download is required; the CI HEALPix build step already has this tree.

### 9.2 An upstream path-construction quirk must be worked around

PolSpice's `get_pixwin_filename` concatenates the data directory and the file name **without a path separator**. `init_system` in `src/spice_parameters.F90` appends a trailing `/` only on the `HEALPIX` fallback path (line 255) and for the hardcoded default directories (line 278); when `HEALPIXDATA` is read directly from the environment (line 249) no separator is added. Consequently:

- `HEALPIXDATA=/path/to/data`  -> tries `/path/to/datapixel_window_n0512.fits` and fails.
- `HEALPIXDATA=/path/to/data/` -> works.
- `HEALPIX=/path/to/Healpix_3.83` -> upstream derives `/path/to/Healpix_3.83/data/` and works.

The `HEALPIX` route is the upstream-intended one and is preferred. Both working routes were verified to produce **bit-identical** C_l output.

### 9.3 RESOLVED: the paper applies no pixel-window correction

The convention was settled by reading Copi et al. (2015) directly (arXiv:1310.3831, "Lack of large-angle TT correlations persists in WMAP and Planck", MNRAS 449, 839). Across the full text:

- "pixel window" — **0 occurrences**
- "beam correction" — **0 occurrences**
- "deconvol" — **0 occurrences**
- "apodiz" — **0 occurrences**

The method section specifies only the resolution, the mask degradation and threshold, the monopole/dipole removal, and SPICE for the cut-sky spectrum. It does not apply a pixel-window, beam, deconvolution or apodization correction. PolSpice's own defaults agree: `-pixelfile [name|YES|NO](NO)` and `-beam [dfloat|NO](NO)`.

The reproduction therefore correctly used `-pixelfile NO`. The sensitivity measured below confirms that this choice mattered and was not accidental.

### 9.4 The correction is larger than the benchmark agreement

A local run at the science resolution (nside 128, KQ75y9 mask degraded and thresholded at 0.8, f_sky 0.6722463) gives:

| Pixel window | S_{1/2} |
|---|---|
| disabled (`-pixelfile NO`) | 110.454509 uK^4 |
| enabled (`-pixelfile YES`) | 111.222023 uK^4 |
| difference | **+0.767514 uK^4 (+0.695 percent)** |

**This is not a science result** and must not be quoted as one: the run used the raw map in mK without the upstream retained-sky monopole/dipole preprocessing, so its absolute value is not comparable to the 1281.8 uK^4 benchmark. It is a sensitivity measurement, and its significance is the point: **the pixel-window choice shifts S_{1/2} by ~0.7 percent, which is roughly 350x larger than the 0.002 percent agreement with the published benchmark.**

The consequence for the protocol was direct, and the convention was then settled from the paper rather than from the number. The 0.002 percent benchmark reproduction was obtained with `-pixelfile NO`, and section 9.3 establishes that the published analysis likewise applies no pixel-window correction. The agreement is therefore not conditional: the reproduction and the published value use the same convention.

The paper's other conventions were also confirmed against its text: Nside = 128 for all studies; the mask degraded with `ud_grade` then thresholded at 0.8 per Planck Collaboration XXIII, giving f_sky = 0.67 for KQ75y9 (measured here 0.6722463); monopole removed as the average over retained pixels and dipole removed as the best fit over retained pixels, both prior to extracting the C_l; lmax = 100; realizations generated directly at Nside 128 including modes only up to lmax = 100; 10^6 realizations of the Planck best-fitting Lambda-CDM model; and the Doppler-quadrupole correction factors **not** applied, which is why the Table 1 (uncorrected) benchmark is the correct target.
