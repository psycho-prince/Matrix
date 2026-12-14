# Official PolSpice v03-08-03 controlled validation plan

**Status:** official release acquisition route located; build workflow updated. No archive has yet been downloaded by CI, no executable has been built, and no controlled comparison has run.

## 1. Official release acquisition

The official PolSpice project page identifies v03-08-03 dated 2024-09-18 as the current release. A public container build recipe independently references the archive at the official IAP host's `/ftp/` path:

`https://www2.iap.fr/users/hivon/software/PolSpice/ftp/PolSpice_v03-08-03.tar.gz`

**RESOLVED.** The official host does not respond from either the workstation or the GitHub Actions runner, so the archive was obtained from the Internet Archive's capture of this same official `/ftp/` URL:

`https://web.archive.org/web/20250322180447id_/https://www2.iap.fr/users/hivon/software/PolSpice/ftp/PolSpice_v03-08-03.tar.gz`

The workflow tries the official URLs first and falls back to the pinned capture. It then enforces two independent checks before building:

- SHA-256 `7fba193e1b9a0173af559ac0df314ab0e5e9b3aa1a5bb2ff123a5b7557c60f86`;
- SHA-1 in base32 `37ZYBG62WOC3TGEU5BZ4YWKIQC3MCGWP`, which is the Internet Archive's own recorded payload digest for the official URL at that capture.

The archive hash is still **not** a checksum published by the PolSpice maintainers, and must not be described as one. Upstream publishes no checksum; authenticity rests on the Internet Archive payload-digest match plus the archive's own embedded version markers (`INSTALL` header `v03-08-03 (2024-09-18)`, `HISTORY` `version 3.83`, gzip mtime `Sep 18 2024`). The executable reports `3.8.3_DP` and its SHA-256 is retained in the artifact.

Official release page: https://www2.iap.fr/users/hivon/software/PolSpice/

## 2. Controlled comparison design

Use one deterministic full-sky scalar temperature realization and one fixed binary KQ75y9 mask, both at Nside=128, as the exact same FITS inputs for:
- official PolSpice v03-08-03;
- the repository's experimental scalar mask-correlation adapter.

The synthetic sky must be reproducible from a fixed random seed and a documented input C_ell, with no monopole or dipole injected. Retain the full map, mask, seed, input spectrum, and SHA-256 checksums as artifacts. The mask is the Nside=128 KQ75y9 mask produced by the already documented ud_grade + 0.8 threshold convention.

## 3. Matched PolSpice settings to test

The official README documents:
- `mapfile`: HEALPix scalar map;
- `maskfile`: binary zero/one mask;
- `subav=YES`: subtract the retained-sky average;
- `subdipole=YES`: fit and subtract the retained-sky dipole; this implies `subav=YES`;
- `nlmax`: maximum output multipole, defaulting to 3*Nside-1;
- `clfile` and `corfile`: output spectrum and correlation function.

For the first matched run:
- map and mask: identical Nside=128 RING-order FITS inputs;
- `subav=YES`, `subdipole=YES`;
- `nlmax=383` (3*128-1), retaining the internal spectrum required for the mask correction;
- `apodizesigma=NO`, `thetamax=NO` (no extra correlation taper for the baseline);
- no beam or pixel-window correction;
- temperature-only mode.

The primary statistic must then be evaluated from the cut-sky spectrum over **ell=2..100** only:
`S_1/2 = integral_{-1}^{1/2} [sum_{ell=2}^{100} (2ell+1) C_ell^cut P_ell(mu)/(4pi)]^2 dmu`.

Do not compare a PolSpice result integrated through ell=383 with a scalar result truncated at ell=100. Preserve the raw full output spectrum and record the exact ell range used for S_1/2.

## 4. Algorithm audit checklist

The Copi et al. (2015) definition of the cut-sky correlation is the pair-weighted correlation over retained pixels. Their paper describes the SPICE estimator as deriving the cut-sky spectrum from the masked map and mask correlation functions. It also explicitly states that residual monopole and dipole are removed after masking, and that S_1/2 uses ell=2..ell_max with ell_max=100.

Audit the following separately:
1. Is the scalar adapter's mask-correlation normalization identical to the official PolSpice mask correction, including its treatment where the mask correlation approaches zero?
2. Are both codes subtracting the retained-sky mean and best-fit dipole on exactly the same pixels and with the same weighting?
3. Are map/mask ordering, coordinate frame, units, and Nside identical?
4. Are correlation apodization and angular cutoff disabled in both paths for the baseline?
5. Are beam and pixel-window corrections disabled in both paths?
6. Are both S_1/2 calculations based on cut-sky C_ell for ell=2..100, not full-sky C_ell and not the internal ell=383 range?
7. Compare both the recovered cut-sky C_ell and xi(mu), not just the final scalar S_1/2. Report absolute and relative residuals by multipole and across the angular integration interval.

The official PolSpice README describes the masked-map sequence as mask/weight multiplication, weighted average subtraction, map and mask spectra, correlation-function ratio, optional apodization, then transformation back to C_ell. The exact output file convention and numerical settings must be verified from the downloaded v03-08-03 release and its own help output before the controlled run is accepted.

## 5. Validation decision

A controlled comparison passes only if:
- the exact same FITS inputs and settings are recorded;
- the official executable reports v03-08-03 and its binary hash is retained;
- all output spectra and correlations are parsed and compared;
- any differences are explained by identified settings or numerical precision, not hidden by tuning to the WMAP benchmark.

A pass on a synthetic map is necessary but not sufficient for the WMAP reproduction. Afterward, run the same official binary on the WMAP V-band/KQ75y9 inputs and compare with the published uncorrected Table 1 target, without tuning.

**OUTCOME: PASSED.** CI run `49382965751` (commit `11b492f`).

| Case | scalar S_1/2 (uK^4) | official PolSpice S_1/2 (uK^4) | relative difference |
|---|---|---|---|
| synthetic (Nside 128, f_sky 0.6722463) | 5822.20893585152 | 5822.208863134033 | -1.25e-08 |
| WMAP V-band + KQ75y9 | 1281.7739680384036 | 1281.7742661626648 | 2.33e-07 |

Per-ell C_ell over ell = 2..100: maximum absolute difference 6.11e-05 uK^2, RMSE 2.89e-05 uK^2. The official WMAP value is **1281.774266 uK^4** against the published Table 1 target of 1281.8 uK^4, a relative difference of **-2.01e-05**.

The residual differences are explained by numerical precision and by the fact that the two codes use different but equivalent mask-correction formulations; they are not hidden by tuning. No parameter was adjusted to reach the published value.

Two defects in the comparison harness were found and fixed during this gate, and are now regression-tested: the S_1/2 integration interval was wrong (whole sphere instead of mu in [-1, 0.5]), producing a spurious 1297 percent disagreement; and the first version of the regression test could not fail for that reason because it duplicated the harness arithmetic instead of calling it. See `tests/test_polspice_validation.py`.

The paper's conventions were confirmed against its text: Nside 128, mask degraded then thresholded at 0.8 (f_sky 0.67), retained-sky monopole and best-fit dipole removed prior to extracting the C_l, lmax 100, and no pixel-window, beam, deconvolution or apodization correction (PolSpice's own defaults are `-pixelfile NO` and `-beam NO`).

## 6. Significance gate

Do not run the final significance ensemble until the estimator validation and WMAP reproduction pass. Then generate Gaussian statistically isotropic Lambda-CDM skies using a documented best-fit temperature C_ell, Nside=128 and ell_max=100; apply the same mask downgrade/threshold, retained-sky monopole/dipole subtraction, and identical estimator settings to every realization. Use enough realizations to resolve the lower tail (the reference Copi et al. analysis used 10^6). Record the empirical p-value as (1 + number of realizations with S_1/2 <= observed)/(N + 1), with Monte Carlo uncertainty, and check convergence as N increases. **EXECUTED.** The ensemble is implemented in `research/cmb-anomaly/run_lcdm_calibration.py` and its result is recorded in `research/cmb-anomaly/observational-evidence-phase-8-lambda-cdm-calibration.md`. The implementation follows every clause of the protocol above: Lambda-CDM skies generated directly at Nside 128 with modes only up to lmax 100, the same mask downgrade and 0.8 threshold, the same retained-sky monopole and best-fit dipole removal, and the same estimator settings as the observed-data run. The observed value used in the comparison is the official PolSpice result, 1281.774266 uK^4.


## 7. Python integration driver added (2026-12-13)

The archived `zonca/python_spice` wrapper was reviewed as a historical interface reference, but not adopted because it relies on Python-2-era constructs and has defaults that do not match this validation (notably `polarization=YES` and `dry=YES`). The official v03-08-03 README defines `dry=YES` as permissive reading of partly corrupted FITS headers; it is not a dry-run switch.

Matrix now includes `research/cmb-anomaly/polspice_runner.py`, which writes an explicit temperature-only parameter file and invokes an installed official `spice` executable. It sets `subav=YES`, `subdipole=YES`, `nlmax=383`, no apodization, no beam/pixel correction, `polarization=NO`, and `dry=NO`. It records the executable, input and output hashes and exact settings in a JSON manifest. The driver tests are included in CI.

This is integration plumbing only. It does not download/build PolSpice, parse the output FITS tables, or establish numerical equivalence. The controlled comparison described above remains outstanding until the official executable is available.
