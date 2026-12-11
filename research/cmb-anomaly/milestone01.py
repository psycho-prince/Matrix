"""Milestone 01: simulated CMB Gaussian-null analysis.
This is a controlled simulation, NOT an analysis of observed Planck maps.
"""
from pathlib import Path
import json, platform
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import scipy
from scipy.special import eval_legendre
import camb
import healpy as hp

OUT = Path("cmb-research-output")
OUT.mkdir(exist_ok=True)
SEED = 20261212
NSIDE = 32
LMAX = 3 * NSIDE - 1
N_SIM = 500
np.random.seed(SEED)

# Representative flat-LCDM parameters; fixed for reproducibility.
pars = camb.CAMBparams()
pars.set_cosmology(H0=67.4, ombh2=0.0224, omch2=0.120,
                   mnu=0.06, omk=0.0, tau=0.054)
pars.InitPower.set_params(As=2.1e-9, ns=0.965)
pars.set_for_lmax(3 * 128, lens_potential_accuracy=0)
results = camb.get_results(pars)
spectra = results.get_cmb_power_spectra(pars, CMB_unit="muK", raw_cl=True)
cl = np.asarray(spectra["total"][:LMAX + 1, 0], dtype=float)
cl[:2] = 0.0

def corr_from_cl(c_ell, mu):
    ell = np.arange(len(c_ell))
    out = np.zeros_like(mu, dtype=float)
    for l in range(len(c_ell)):
        out += (2*l + 1) * c_ell[l] * eval_legendre(l, mu)
    return out / (4*np.pi)

def s12(c_ell, n_mu=1601):
    mu = np.linspace(-1.0, 0.5, n_mu)
    ctheta = corr_from_cl(c_ell, mu)
    return float(np.trapezoid(ctheta**2, mu)), mu, ctheta

sky = hp.synfast(cl, nside=NSIDE, lmax=LMAX, new=True, verbose=False)
cl_obs = hp.anafast(sky, lmax=LMAX)
s_obs, mu, ctheta = s12(cl_obs)

hp.mollview(sky, title="Simulated Gaussian LCDM-like TT sky (microK)",
            unit="microK", return_projected_map=False)
plt.savefig(OUT / "simulated_cmb_sky.png", dpi=160, bbox_inches="tight")
plt.close()

theta = np.degrees(np.arccos(mu))
plt.figure(figsize=(8, 4.5))
plt.plot(theta, ctheta)
plt.axvline(60, ls="--", label="60 degree boundary")
plt.xlabel("Angular separation (degrees)")
plt.ylabel("C(theta) (microK^2)")
plt.title("Angular correlation function")
plt.legend()
plt.grid(alpha=.25)
plt.savefig(OUT / "angular_correlation.png", dpi=160, bbox_inches="tight")
plt.close()

# Monte Carlo null distribution, processed identically.
sim_s12 = np.empty(N_SIM)
feature_rows = np.empty((N_SIM, 2))
for i in range(N_SIM):
    m = hp.synfast(cl, nside=NSIDE, lmax=LMAX, new=True, verbose=False)
    c = hp.anafast(m, lmax=LMAX)
    sim_s12[i] = s12(c, n_mu=1001)[0]
    feature_rows[i] = (sim_s12[i], c[2])

p_lower = float((1 + np.count_nonzero(sim_s12 <= s_obs)) / (N_SIM + 1))
plt.figure(figsize=(8, 4.5))
plt.hist(sim_s12, bins=35, density=True, alpha=.75)
plt.axvline(s_obs, ls="--", lw=2, label="Selected simulated sky")
plt.xlabel("S_1/2 (microK^4)")
plt.ylabel("Density")
plt.title(f"Gaussian-sky null distribution (N={N_SIM})")
plt.legend()
plt.grid(alpha=.2)
plt.savefig(OUT / "s12_null_distribution.png", dpi=160, bbox_inches="tight")
plt.close()

# Demonstration only: masked pseudo-Cl is biased; not a corrected cut-sky estimator.
def latitude_mask(nside, cut_deg):
    theta_pix, _ = hp.pix2ang(nside, np.arange(hp.nside2npix(nside)))
    latitude = np.pi/2 - theta_pix
    return (np.abs(np.degrees(latitude)) >= cut_deg).astype(float)

mask_diagnostic = []
for cut in (0, 10, 20, 30):
    mask = latitude_mask(NSIDE, cut)
    pseudo = hp.anafast(sky * mask, lmax=LMAX)
    val = s12(pseudo, n_mu=1001)[0]
    mask_diagnostic.append({"galactic_latitude_cut_deg": cut,
                            "f_sky": float(mask.mean()),
                            "naive_pseudo_s12_microK4": val})

cov = np.cov(feature_rows, rowvar=False)
corr = np.corrcoef(feature_rows, rowvar=False)
z = (feature_rows - feature_rows.mean(axis=0)) / feature_rows.std(axis=0, ddof=1)
evals = np.linalg.eigvalsh(np.cov(z, rowvar=False))[::-1]
explained = (evals / evals.sum()).tolist()

summary = {
    "status": "completed_simulation_prototype",
    "scope_warning": "Simulated Gaussian null only; not Planck observational analysis and not evidence for bubble collisions or a multiverse.",
    "seed": SEED, "nside": NSIDE, "lmax": LMAX, "n_simulations": N_SIM,
    "selected_simulated_s12_microK4": s_obs,
    "lower_tail_rank_p_value_vs_same_simulation_setup": p_lower,
    "minimum_rank_p_resolution": 1/(N_SIM+1),
    "mask_diagnostic_not_corrected": mask_diagnostic,
    "features": ["S_1/2_microK4", "C_2_microK2"],
    "covariance_matrix": cov.tolist(), "correlation_matrix": corr.tolist(),
    "pca_explained_variance_fraction": explained,
    "versions": {"python": platform.python_version(), "numpy": np.__version__,
                 "scipy": scipy.__version__, "healpy": hp.__version__,
                 "camb": camb.__version__}
}
(OUT / "summary.json").write_text(json.dumps(summary, indent=2))
np.savetxt(OUT / "monte_carlo_s12.csv", sim_s12, delimiter=",",
           header="S_1_2_microK4", comments="")
print(json.dumps(summary, indent=2))
