# Scalar-temperature PolSpice-style adapter — implementation note

**Status:** experimental scalar implementation and mathematical unit tests added; not yet validated against official PolSpice or an observed WMAP result.

## Motivation

NASA LAMBDA's `nasa-lambda/cmb_analysis` repository describes its `powerspectrum/pyspice.py` module as a Python port of PolSpice. Its public `spice()` wrapper documents filename input as three HEALPix maps (I, Q, U), so the WMAP scalar temperature map cannot be passed through that wrapper unchanged.

The source's scalar temperature path can be isolated conceptually: compute the masked-map angular spectrum, compute the mask angular spectrum, transform both to real-space correlation functions, divide the map correlation by the mask correlation where defined, and integrate the corrected correlation.

## Added implementation

- `research/cmb-anomaly/scalar_spice.py`
- Implements scalar (C_\ell \leftrightarrow \xi(\mu)) transforms.
- Implements scalar mask-correlation correction.
- Implements direct (S_{1/2}=\int_{-1}^{1/2}\xi_{cut}(\mu)^2d\mu).
- Uses HEALPix `anafast` with `iter=0` explicitly recorded.
- Rejects non-binary masks and mismatched/non-finite arrays.
- Observed-map CLI is deliberately disabled until two open gates are resolved.

## Tests

- Full-sky unit mask leaves the correlation unchanged.
- Scalar (\xi\leftrightarrow C_\ell) round trip for a finite low-order spectrum.
- Constant-correlation (S_{1/2}) integral is analytically correct.

## Important scientific limitations

This is a scalar adaptation inspired by the NASA port's correlation/mask-correction structure. It is **not** the official Fortran PolSpice executable and no numerical equivalence to that executable has been demonstrated. It is not yet a validated reproduction of Copi et al. (2015).

Before enabling the WMAP run, resolve:

1. **Map downgrade:** establish the exact map degradation convention used for the published WMAP V-band comparison. The current code does not choose one.
2. **DQ lineage:** establish whether `wmap_band_imap_r9_9yr_V_v5.fits` corresponds to the DQ-corrected or uncorrected table row.
3. **Monopole/dipole:** implement and record residual monopole/dipole fitting on retained pixels in the confirmed coordinate frame.
4. **Estimator equivalence:** compare this implementation against official PolSpice on controlled scalar maps, including a nontrivial mask, before calling it PolSpice-equivalent.
5. **Independent cross-check:** compare with a distinct scalar cut-sky estimator such as NaMaster, documenting that it is a different estimator.

No observed (S_{1/2}), significance, or physical interpretation is reported by this implementation note.
