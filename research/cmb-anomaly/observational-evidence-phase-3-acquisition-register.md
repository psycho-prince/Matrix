# CMB observational evidence — Phase 3 acquisition register

**Status:** archive products identified and download endpoints resolved; binary downloads could not be completed in this execution environment because outbound DNS/network access was unavailable. No map has been analysed.
**Target:** reproduce the Copi et al. (2015) WMAP nine-year V-band cut-sky result using the paper's actual mask resolution and preprocessing, then cross-check against Planck PR3.

## 1. Source verification

### WMAP nine-year V-band temperature map

- Archive: NASA LAMBDA WMAP DR5.
- Product page: https://lambda.gsfc.nasa.gov/product/wmap/dr5/maps_band_r9_i_9yr_get.html
- Exact FITS filename: `wmap_band_imap_r9_9yr_V_v5.fits`
- Direct download endpoint: https://lambda.gsfc.nasa.gov/data/map/dr5/skymaps/9yr/raw/wmap_band_imap_r9_9yr_V_v5.fits
- Archive page lists the coadded nine-year temperature frequency maps at resolution 9 (Nside=512), with 24.01 MB per band.
- Use this as a frequency-map cross-check, not as a substitute for the WMAP nine-year ILC map if reproducing the ILC row of Copi et al.

Source: https://lambda.gsfc.nasa.gov/product/wmap/dr5/maps_band_r9_i_9yr_get.html

### WMAP extended temperature mask (KQ75y9)

- Archive: NASA LAMBDA WMAP DR5 masks.
- Product page: https://lambda.gsfc.nasa.gov/product/wmap/dr5/masks_get.html
- Exact paper-relevant filename: `wmap_temperature_kq75_analysis_mask_r10_9yr_v5.fits`
- Direct endpoint: https://lambda.gsfc.nasa.gov/data/map/dr5/ancillary/masks/wmap_temperature_kq75_analysis_mask_r10_9yr_v5.fits
- This is the high-resolution extended temperature mask, Nside=1024. The paper says it degrades this mask to Nside=128 using HEALPix `ud_grade`, then thresholds at 0.8.
- The archive also lists `wmap_temperature_kq75_analysis_mask_r9_9yr_v5.fits` at Nside=512. Do not silently substitute r9 for the paper's stated Nside=1024 input; record it as a separate compatibility check only.

The LAMBDA mask description reports 68.8% admitted sky for the r9/r10 KQ75 extended temperature mask. Copi et al. report a degraded Nside=128 KQ75y9 sky fraction of 0.67 after their specified degradation and thresholding. These are not contradictory: the mask resolution and thresholding operation differ.

Sources:
- https://lambda.gsfc.nasa.gov/product/wmap/dr5/masks_info.html
- https://lambda.gsfc.nasa.gov/product/wmap/dr5/masks_get.html
- Copi et al. (2015): https://academic.oup.com/mnras/article/451/3/2978/1192426

## 2. Important correction to the acquisition plan

The paper's Table 1 includes WMAP nine-year V and W frequency maps, WMAP seven- and nine-year ILC maps, Planck 70 and 100 GHz maps, and Planck NILC/SEVEM/SMICA maps. It uses two masks:

- KQ75y9: WMAP extended temperature mask, Nside=1024 before degradation.
- U74: a mask constructed by the authors from a union of Planck validity masks; the paper states that this exact U74 mask was not publicly available as a single product.

For the paper's KQ75y9 reproduction, do not assume a generic Planck common mask or a different WMAP KQ85/KP mask is equivalent. The paper reports that the two masks are not nested and that their differences affect the statistic.

The paper's stated processing:
1. Degrade map to Nside=128 (verify the precise map degradation convention against the paper and archive metadata).
2. Degrade the high-resolution mask to Nside=128 with HEALPix `ud_grade`.
3. Set mask pixels below 0.8 to zero and the others to one.
4. Apply the mask.
5. Subtract residual monopole and dipole after masking.
6. Compute cut-sky S1/2 with ell_max=100.
7. For null calibration in the paper, compare with 10^6 realizations of the Planck best-fit Lambda-CDM model treated in the same way. This calibration is a later step, not part of this data-acquisition phase.

Do not claim to reproduce the paper until the exact map version, mask, downgrade, monopole/dipole treatment, and statistic are all matched.

## 3. Planck PR3 candidate products

The NASA/IPAC Planck PR3 public archive lists full-mission CMB intensity and polarization maps from Commander, NILC, SEVEM, and SMICA, plus half-mission and odd/even-ring splits. It also lists common intensity masks UT78 and UTA76 at Nside=2048, and polarization masks UP78, UPA77, UPB77 at Nside=1024. Split maps have documented caveats, including correlated half-ring noise and missing pixels in other splits.

- PR3 CMB product matrix: https://irsa.ipac.caltech.edu/data/Planck/release_3/all-sky-maps/matrix_cmb.html
- PR3 README / data inventory: https://irsa.ipac.caltech.edu/data/Planck/release_3/docs/README.html

These products are candidates for the later Planck cross-check. The U74 mask in Copi et al. must not be represented as identical to the standard UT78/UTA76 masks without a pixel-level comparison and documentation.

## 4. Download / verification status

| Asset | Source identified | Exact filename / product | Binary retrieved here | FITS metadata inspected |
|---|---|---|---|---|
| WMAP V nine-year map | NASA LAMBDA | `wmap_band_imap_r9_9yr_V_v5.fits` | No — outbound network/DNS unavailable | No |
| WMAP KQ75y9 mask | NASA LAMBDA | `wmap_temperature_kq75_analysis_mask_r10_9yr_v5.fits` | No — outbound network/DNS unavailable | No |
| Planck PR3 SMICA | NASA/IPAC IRSA | PR3 full-mission CMB intensity map, SMICA | Not yet downloaded | No |
| Planck PR3 common intensity mask | NASA/IPAC IRSA | UT78 / UTA76 candidates; not asserted equivalent to U74 | Not yet downloaded | No |

A direct download attempt of the official WMAP V-band FITS endpoint failed in this execution environment with a DNS resolution error. This is an environment/network limitation, not evidence that the archive file is missing. No checksum is recorded because no bytes were obtained.

## 5. Reproducible manifest schema

For every future file, record:
- archive URL and retrieval timestamp (UTC);
- filename and byte size;
- SHA-256 checksum;
- FITS HDU/extension and column names;
- HEALPix NSIDE, ORDERING, INDXSCHM;
- TUNIT / map units and any temperature convention;
- coordinate frame;
- beam / smoothing / deconvolution metadata;
- mask semantics and measured retained-sky fraction;
- mission release, pipeline, frequency/component and split;
- any downgrade, smoothing, monopole/dipole subtraction, or filtering applied.

## 6. Evidence status

**Verified from archive documentation:** the named WMAP V-band map and high-resolution KQ75 extended temperature mask are published products; Planck PR3 provides multiple component-separated CMB maps, split maps and common masks.

**Not yet verified:** downloaded bytes, file integrity, FITS headers, pixel values, actual sky fractions, map/mask compatibility, or any independently measured S1/2 value.

**Next action:** obtain the two WMAP FITS files in a network-enabled environment, verify their FITS headers and checksums, and only then start the observational reproduction. No simulations or physical interpretation in this phase.
