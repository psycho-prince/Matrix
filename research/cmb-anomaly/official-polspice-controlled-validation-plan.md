# Official PolSpice v03-08-03 controlled validation plan

**Status:** official release acquisition route located; build workflow updated. No archive has yet been downloaded by CI, no executable has been built, and no controlled comparison has run.

## 1. Official release acquisition

The official PolSpice project page identifies v03-08-03 dated 2024-09-18 as the current release. A public container build recipe independently references the archive at the official IAP host's `/ftp/` path:

`https://www2.iap.fr/users/hivon/software/PolSpice/ftp/PolSpice_v03-08-03.tar.gz`

This is a better acquisition route than the previously attempted top-level archive URL, which timed out. The repository build workflow now uses the `/ftp/` URL and the upstream CMake configuration documented by a public container recipe. It records the downloaded archive SHA-256 as a provenance fingerprint, the executable SHA-256, and the installed dependency versions. The archive hash is not yet independently authenticated by a checksum published by the PolSpice maintainers; do not describe it as a maintainer-verified checksum unless one is obtained.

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

## 6. Significance gate

Do not run the final significance ensemble until the estimator validation and WMAP reproduction pass. Then generate Gaussian statistically isotropic Lambda-CDM skies using a documented best-fit temperature C_ell, Nside=128 and ell_max=100; apply the same mask downgrade/threshold, retained-sky monopole/dipole subtraction, and identical estimator settings to every realization. Use enough realizations to resolve the lower tail (the reference Copi et al. analysis used 10^6). Record the empirical p-value as (1 + number of realizations with S_1/2 <= observed)/(N + 1), with Monte Carlo uncertainty, and check convergence as N increases. This significance stage is deliberately not implemented or launched yet.


## 7. Python integration driver added (2026-12-13)

The archived `zonca/python_spice` wrapper was reviewed as a historical interface reference, but not adopted because it relies on Python-2-era constructs and has defaults that do not match this validation (notably `polarization=YES` and `dry=YES`). The official v03-08-03 README defines `dry=YES` as permissive reading of partly corrupted FITS headers; it is not a dry-run switch.

Matrix now includes `research/cmb-anomaly/polspice_runner.py`, which writes an explicit temperature-only parameter file and invokes an installed official `spice` executable. It sets `subav=YES`, `subdipole=YES`, `nlmax=383`, no apodization, no beam/pixel correction, `polarization=NO`, and `dry=NO`. It records the executable, input and output hashes and exact settings in a JSON manifest. The driver tests are included in CI.

This is integration plumbing only. It does not download/build PolSpice, parse the output FITS tables, or establish numerical equivalence. The controlled comparison described above remains outstanding until the official executable is available.
