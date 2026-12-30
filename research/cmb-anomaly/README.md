# CMB anomaly research — Milestone 01

This branch contains an isolated research track for simulated CMB Gaussian-null analysis.

## Scope

- Generate a theoretical flat-ΛCDM TT spectrum with CAMB.
- Simulate a Gaussian statistically isotropic full-sky map with HEALPix.
- Compute the angular correlation function and S_1/2 statistic.
- Estimate a Monte Carlo null distribution.
- Demonstrate mask sensitivity using naive pseudo-C_ell (diagnostic only).
- Estimate a small feature covariance matrix and PCA fractions.

This is a simulation prototype, not a Planck data replication and not evidence for bubble collisions or a multiverse. The cut-sky mask demonstration is not a corrected estimator.

Run locally with `pip install -r research/cmb-anomaly/requirements.txt` then `python research/cmb-anomaly/milestone01.py`. GitHub Actions runs the same pipeline and uploads outputs as an artifact.