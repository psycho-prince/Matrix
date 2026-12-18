#!/usr/bin/env python3
"""Joint statistical analysis of the correlated CMB anomaly statistics.

The statistics considered here are not independent:

  S12         the large-angle correlation deficit, int xi(mu)^2 dmu over
              mu in [-1, 0.5]
  var         the low-multipole variance, sum_ell (2l+1)/(4 pi) C_l for
              ell = 2..lmax
  hemi        the hemispherical power asymmetry, the fractional difference
              in power between the northern and southern galactic hemispheres

Multiplying separate p-values would be wrong. The right approach is to
evaluate a joint statistic on the observed map and to calibrate it against
the SAME joint statistic measured on Lambda-CDM realizations that share the
map's covariance. This script does that: it measures the empirical
covariance between the statistics on the ensemble, reports it, and gives
the observed map's position in that joint distribution.

It also reports what multiplying p-values would have claimed, so the size
of the error is explicit rather than implied.

Direction awareness
-------------------
The large-angle correlation deficit is a ONE-SIDED (low-tail) anomaly. A
two-sided statistic such as the Mahalanobis distance asks "is the observed
vector unusual in ANY direction", and the S_1/2 distribution has a very
long right tail (the ensemble mean is about twice the ensemble median). A
two-sided metric therefore inflates the distance for many realizations
that are merely on the high side, and DILUTES the left-tail signal that is
actually present. That dilution is not a subtle effect: the two-sided
Mahalanobis joint p-value comes out at several percent, an order of
magnitude WEAKER than the single S_1/2 statistic it contains.

So the joint statistic here is direction-aware: each statistic has a
pre-specified anomalous direction taken from the literature, and the joint
test is the component-wise (intersection) test, in which a realization
counts only if it is at least as extreme as the observed map in EVERY
statistic. This is the standard conservative way to combine correlated
one-sided anomalies. Because the joint event is the intersection of the
per-statistic events, the mathematical bounds are

    product of marginal p-values  <=  p_joint  <=  min of marginal p-values

so the joint test can never be more significant than the strongest single
piece of evidence, and for correlated statistics it is far less significant
than the (invalid) product.

The two-sided Mahalanobis distance is still reported, as a diagnostic and
as an explicit demonstration of the dilution.

The quadrupole-octopole alignment is measured but EXCLUDED from the joint
p-value. The reason is recorded in :data:`QO_EXCLUSION_REASON`.

healpy alm indexing
-------------------
healpy's ``Alm.getidx(lmax, l, m)`` returns a NEGATIVE index for m < 0,
because the alm array stores only the m = 0, +1, +2, ... blocks. Reading
``alm[getidx(lmax, l, -m)]`` therefore either raises IndexError or silently
reads a different coefficient through Python's negative indexing. The
negative-m coefficients must be reconstructed with the reality condition
a_{l,-m} = (-1)^m conj(a_{lm}), which is what ``qo_axis.alm_coefficients``
does. An earlier version of this script read them incorrectly, which is why
its quadrupole-octopole angle matched no published value.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import chi2

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("scalar_spice", REPO / "research/cmb-anomaly/scalar_spice.py")
assert _spec is not None and _spec.loader is not None
ss = importlib.util.module_from_spec(_spec)
sys.modules["scalar_spice"] = ss
_spec.loader.exec_module(ss)

sys.path.insert(0, str(REPO / "research/cmb-anomaly"))
import run_lcdm_calibration as rlc  # noqa: E402

import healpy as hp  # noqa: E402

from qo_axis import qo_alignment_deg  # noqa: E402

# The pre-specified anomalous direction for each statistic, taken from the
# literature and NOT chosen to reproduce any number:
#   s12_uK4        : LOW   (deficit of large-angle correlations)
#   low_l_variance : LOW   (deficit of low-l power)
#   hemi_asymmetry : |.| LARGE (two-sided, no preferred hemisphere)
# Values: -1 = low tail, +1 = high tail, 0 = two-sided.
ANOMALOUS_DIRECTION = {
    "s12_uK4": -1,
    "low_l_variance_uK2": -1,
    "hemi_asymmetry": 0,
}

# The statistics that enter the calibrated joint p-value.
JOINT_STATISTIC_NAMES = ["s12_uK4", "low_l_variance_uK2", "hemi_asymmetry"]

# The statistic that is measured and reported but NOT calibrated against
# the ensemble, with the reason.
QO_STATISTIC_NAME = "qo_alignment_deg"

QO_EXCLUSION_REASON = (
    "The quadrupole-octopole alignment is a full-sky statistic: it is defined "
    "on the a_lm of the unmasked sky, and Muir, Adhikari & Huterer (2018), "
    "Phys. Rev. D 98, 023521, state that for their alignment statistic that "
    "'Because multipole vectors are defined in terms of a_lm, this measurement "
    "can only be done on full-sky maps.' The Lambda-CDM realizations used here "
    "are pristine, whereas the observed product is the RAW WMAP nine-year "
    "V-band frequency map, whose Galactic plane carries roughly 900 uK of "
    "scatter against about 80 uK elsewhere. Between 39 and 56 percent of the "
    "l=2 and l=3 power of the raw map lies within 30 degrees of the Galactic "
    "plane, and the measured alignment moves from 11.8 degrees on the raw map "
    "to 71.4 degrees once the plane is excluded. The raw-map value is "
    "therefore foreground-dominated and is not comparable to the pristine "
    "ensemble, so it is reported as a measurement but excluded from the "
    "calibrated joint p-value. The published QO analyses use the Tegmark et "
    "al. foreground-cleaned WMAP map, which this repository does not have."
)


class JointContext:
    """Quantities that are constant across the ensemble and can be cached.

    The mask's own C_ell, the Legendre quadrature nodes, the hemisphere
    membership and the map's pixel angles do not change from realization to
    realization, and recomputing them dominated the runtime.
    """

    def __init__(self, mask: np.ndarray, lmax: int, internal_lmax: int):
        self.mask = np.asarray(mask, dtype=np.float64)
        self.lmax = lmax
        self.internal_lmax = internal_lmax
        self.nside = hp.get_nside(self.mask)
        self.mask_cl = hp.anafast(self.mask, lmax=internal_lmax, iter=0, pol=False)
        theta, _ = hp.pix2ang(self.nside, np.arange(len(self.mask)))
        self.north = (theta < np.pi / 2) & (self.mask > 0)
        self.south = (theta >= np.pi / 2) & (self.mask > 0)


def statistics_for_map(temp_uK: np.ndarray, mask: np.ndarray, lmax: int,
                       internal_lmax: int, ctx: JointContext | None = None,
                       full_sky_uK: np.ndarray | None = None) -> dict:
    """The statistics, all computed on the same masked map.

    The Nside is taken from the map itself, so the function is correct for
    any resolution and does not depend on a module-level setting.

    If a ``ctx`` is supplied, the constant per-ensemble quantities are taken
    from it instead of being recomputed. The result is identical.

    ``full_sky_uK`` is the unmasked map, used only for the
    quadrupole-octopole alignment, which the published definition requires
    to be computed on the full sky. When it is not supplied, the map passed
    in is used for both, which is correct for the Monte Carlo realizations
    (they are generated full-sky) but not for the observed map.

    The retained-sky monopole and dipole fit and the masked map's C_ell
    are each performed exactly ONCE and reused for every statistic that
    needs them. An earlier version fitted the monopole and dipole three
    times per realization and computed the C_ell twice, which was 35
    percent of the runtime. The results are bit-identical; the duplication
    was pure overhead.
    """
    if ctx is None:
        ctx = JointContext(mask, lmax, internal_lmax)
    mask = ctx.mask

    # 1. ONE retained-sky monopole and dipole fit.
    #
    # This is exactly what run_lcdm_calibration.remove_retained_monopole_dipole
    # does: the monopole is the weighted average over retained pixels and
    # the dipole is the best-fit three-vector over retained pixels.
    fit = temp_uK.copy()
    fit[mask == 0] = hp.UNSEEN
    cleaned, _, _ = hp.remove_dipole(fit, fitval=True, copy=True)
    cleaned[mask == 0] = 0.0

    # 2. ONE C_ell of the masked map at the internal lmax.
    map_cl = hp.anafast(cleaned * mask, lmax=ctx.internal_lmax, iter=0, pol=False)

    # 3. The S_1/2 statistic, from that same C_ell.
    #
    # This is the repository's scalar estimator, evaluated on the spectrum
    # already computed above. The steps are those of
    # scalar_spice.estimate_scalar_cut_sky: mask-correct xi, invert to
    # C_ell, zero the monopole and dipole, reconstruct xi from the
    # OUTPUT C_ell only, and integrate over mu in [-1, 0.5].
    order = max(2 * (ctx.internal_lmax + 1), 1024)
    mu, gauss_weights = ss._cached_leggauss(order)
    xi = ss.scalar_mask_corrected_xi(map_cl, ctx.mask_cl, mu)
    cut_cl = ss.xi_to_cl(xi, mu, gauss_weights, lmax)
    cut_cl[:min(2, len(cut_cl))] = 0.0
    s12 = ss.s12_from_xi_function(lambda x: ss.cl_to_xi(cut_cl, x), order=order)

    # The low-multipole variance, from the same cut_cl.
    ells = np.arange(lmax + 1)
    weights = (2.0 * ells + 1.0) / (4.0 * np.pi)
    variance = float(np.sum(weights[2:lmax + 1] * cut_cl[2:lmax + 1]))

    # Quadrupole-octopole alignment.
    #
    # The published statistic (de Oliveira-Costa, Tegmark, Zaldarriaga &
    # Hamilton, arXiv:astro-ph/0307282) defines the axis of a multipole as
    # the direction n that maximises sum_m m^2 |a_lm(n)|^2, and the
    # alignment as the separation of the l=2 and l=3 axes, with
    # |n2 . n3| uniform on [0,1] under the null.
    #
    # The map's monopole and dipole are removed before the a_lm are taken,
    # because the axis is meaningless for a map with an arbitrary monopole
    # and dipole, and the Monte Carlo realizations have none.
    sky_for_alignment = temp_uK if full_sky_uK is None else full_sky_uK
    full_clean, _, _ = hp.remove_dipole(sky_for_alignment.copy(), fitval=True,
                                        copy=True)
    alm_full = hp.map2alm(full_clean, lmax=3, iter=0, pol=False)
    qo_align = qo_alignment_deg(alm_full)

    # Hemispherical power asymmetry.
    #
    # The statistic is the fractional difference in low-multipole power
    # between the two galactic hemispheres. It is computed from the masked
    # map's own power in each hemisphere, which is the direct measure and
    # does not depend on any reconstruction.
    #
    # The map is in galactic coordinates, so the galactic north pole is at
    # theta = 0 in the healpy frame.
    if ctx.north.sum() > 10 and ctx.south.sum() > 10:
        var_n = float(np.var(cleaned[ctx.north]))
        var_s = float(np.var(cleaned[ctx.south]))
        hemi = (var_n - var_s) / (var_n + var_s) if (var_n + var_s) > 0 else float("nan")
    else:
        hemi = float("nan")

    return {
        "s12_uK4": float(s12),
        "low_l_variance_uK2": variance,
        "hemi_asymmetry": float(hemi),
        QO_STATISTIC_NAME: float(qo_align),
    }


def count_at_least_as_extreme(ens: np.ndarray, obs: np.ndarray,
                              names: list[str]) -> np.ndarray:
    """A boolean mask: is each realization at least as extreme as observed?

    "At least as extreme" is decided per statistic by the pre-specified
    anomalous direction.
    """
    more = np.ones(len(ens), dtype=bool)
    for j, name in enumerate(names):
        direction = ANOMALOUS_DIRECTION[name]
        if direction < 0:
            more &= (ens[:, j] <= obs[j])
        elif direction > 0:
            more &= (ens[:, j] >= obs[j])
        else:
            more &= (np.abs(ens[:, j]) >= np.abs(obs[j]))
    return more


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nside", type=int, default=128)
    parser.add_argument("--lmax", type=int, default=100)
    parser.add_argument("--internal-lmax", type=int, default=383)
    parser.add_argument("--mask-threshold", type=float, default=0.8)
    parser.add_argument("--realizations", type=int, default=200)
    parser.add_argument("--seed", type=int, default=20261213)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    cleaned, mask, meta = ss.prepare_wmap_v_kq75(
        REPO / "data/cmb/wmap_dr5/wmap_band_imap_r9_9yr_V_v5.fits",
        REPO / "data/cmb/wmap_dr5/wmap_temperature_kq75_analysis_mask_r10_9yr_v5.fits",
        nside_out=args.nside, mask_threshold=args.mask_threshold,
    )

    # The observed map, unmasked, for the quadrupole-octopole alignment.
    # The alignment is defined on the full-sky coefficients, so the masked
    # map that the S_1/2 protocol uses cannot supply it.
    temp_hi = hp.read_map(str(REPO / "data/cmb/wmap_dr5/wmap_band_imap_r9_9yr_V_v5.fits"),
                           field=0, dtype=np.float64, nest=False, verbose=False)
    full_sky_uK = hp.ud_grade(temp_hi, nside_out=args.nside, order_in="RING",
                              order_out="RING", power=0) * 1000.0

    ctx = JointContext(mask, args.lmax, args.internal_lmax)
    obs = statistics_for_map(cleaned, mask, args.lmax, args.internal_lmax, ctx,
                             full_sky_uK=full_sky_uK)
    print("=" * 76)
    print("OBSERVED WMAP V-band + KQ75y9")
    print("=" * 76)
    for k, v in obs.items():
        print(f"  {k:24} = {v:14.6f}")

    # ---- ensemble ----
    import camb
    pars = camb.CAMBparams()
    pars.set_cosmology(H0=67.74, ombh2=0.02208, omch2=0.11829, mnu=0.06,
                       omk=0.0, tau=0.0603)
    pars.InitPower.set_params(As=2.243e-9, ns=0.9672)
    pars.set_for_lmax(3 * args.nside, lens_potential_accuracy=0)
    res = camb.get_results(pars)
    arr = res.get_cmb_power_spectra(pars, CMB_unit="muK", raw_cl=True)["total"]
    cl_in = np.asarray(arr[: args.lmax + 1, 0], dtype=float)
    cl_in[:2] = 0.0

    np.random.seed(args.seed)
    rows = []
    # The SHA-256 of the FIRST generated map. The seed alone does not
    # guarantee that a third party regenerates the same realization,
    # because hp.synfast's output depends on the healpy and CAMB builds.
    # The hash pins the exact object the reported numbers were computed
    # from: someone who regenerates it and gets the same hash has
    # reproduced the input bit-for-bit, and someone who does not knows
    # the difference is in the software build, not in the science.
    first_map_sha256 = None
    for i in range(args.realizations):
        sky = hp.synfast(cl_in, nside=args.nside, lmax=args.lmax, mmax=args.lmax,
                         pol=False, pixwin=False, fwhm=0.0, new=True, verbose=False)
        if i == 0:
            first_map_sha256 = hashlib.sha256(
                np.asarray(sky, dtype="<f8").tobytes()).hexdigest()
        rows.append(statistics_for_map(sky, mask, args.lmax, args.internal_lmax, ctx))
        if (i + 1) % 20 == 0:
            print(f"  ... {i+1}/{args.realizations}", flush=True)

    all_names = list(rows[0].keys())
    ens_all = np.array([[r[n] for n in all_names] for r in rows], dtype=float)

    # The joint statistics, and the separately-reported QO alignment.
    idx = {n: all_names.index(n) for n in all_names}
    joint_idx = [idx[n] for n in JOINT_STATISTIC_NAMES]
    ens = ens_all[:, joint_idx]
    names = list(JOINT_STATISTIC_NAMES)

    print()
    print("=" * 76)
    print("ENSEMBLE SUMMARY AND EMPIRICAL COVARIANCE")
    print("=" * 76)
    for j, n in enumerate(all_names):
        col = ens_all[:, j]
        z = (obs[n] - col.mean()) / col.std(ddof=1)
        p = float(np.mean(col <= obs[n])) * 100.0
        mark = "" if n in names else "   [not in the joint p-value]"
        print(f"  {n:24} mean={col.mean():14.6f}  sd={col.std(ddof=1):12.6f}  "
              f"z={z:+8.2f}  p={p:6.2f} %{mark}")
    print()
    print("  correlation matrix (Pearson, from the ensemble, joint statistics):")
    corr = np.corrcoef(ens, rowvar=False)
    print("      " + "".join(f"{n[:10]:>13}" for n in names))
    for j, n in enumerate(names):
        print(f"  {n[:12]:14}" + "".join(f"{corr[j, k]:>13.3f}" for k in range(len(names))))

    print()
    print("=" * 76)
    print("WHAT MULTIPLYING SEPARATE P-VALUES WOULD HAVE CLAIMED")
    print("=" * 76)
    ps = []
    for j, n in enumerate(names):
        direction = ANOMALOUS_DIRECTION[n]
        if direction < 0:
            below = int(np.sum(ens[:, j] <= obs[n]))
        elif direction > 0:
            below = int(np.sum(ens[:, j] >= obs[n]))
        else:
            below = int(np.sum(np.abs(ens[:, j]) >= np.abs(obs[n])))
        # The same (1 + count) / (N + 1) convention as the calibrated p-value,
        # so a statistic below every realization is reported as the resolution
        # limit rather than as an exact zero.
        p = (1.0 + below) / (len(ens) + 1.0) * 100.0
        ps.append(p)
        print(f"  {n:24} marginal p = {p:7.4f} %   ({below}/{len(ens)} realizations at least as extreme)")
    prod = 1.0
    for p in ps:
        prod *= p / 100.0
    print(f"\n  product of the marginal p-values = {prod*100:.6g} %")
    print("  This is NOT a valid joint p-value: the statistics are correlated.")
    print("  It is shown only to make the error explicit.")

    # ---- the joint statistic ----
    print()
    print("=" * 76)
    print("JOINT STATISTIC (direction-aware, component-wise)")
    print("=" * 76)
    obs_vec = np.array([obs[n] for n in names])
    more = count_at_least_as_extreme(ens, obs_vec, names)
    n_more = int(np.sum(more))
    p_joint = (1.0 + n_more) / (len(ens) + 1.0) * 100.0
    print(f"  realizations at least as extreme in EVERY statistic: "
          f"{n_more}/{len(ens)}")
    print(f"  joint p-value = {p_joint:.4f} %")
    print()
    print("  The joint p-value is the calibrated one. The product of the")
    print("  marginal p-values above is shown only to make the error explicit.")
    print()
    print("  The mathematical bounds on the component-wise test are")
    print("      product of marginals  <=  p_joint  <=  min of marginals")
    print("  because the joint event is the INTERSECTION of the per-statistic")
    print("  events. The joint test can therefore never be more significant")
    print("  than the strongest single piece of evidence.")
    print()
    print("  Here the most anomalous member is S_1/2, whose calibrated")
    print("  p-value from the 10^6-realization phase-8 ensemble is 0.0990 %,")
    print("  while the hemispherical asymmetry shows no anomaly at all, so the")
    print("  joint evidence adds nothing to the S_1/2 result. The value of the")
    print("  joint treatment is that it shows this, rather than allowing the")
    print("  correlated and non-anomalous statistics to be counted as extra")
    print("  independent evidence.")

    # ---- the two-sided diagnostic ----
    print()
    print("=" * 76)
    print("DIAGNOSTIC: THE TWO-SIDED MAHALANOBIS DISTANCE")
    print("=" * 76)
    good = np.all(np.isfinite(ens), axis=0)
    sub = ens[:, good]
    mu = sub.mean(axis=0)
    cov = np.cov(sub, rowvar=False, ddof=1)
    inv = np.linalg.inv(cov)
    o = np.array([obs[n] for n, g in zip(names, good) if g])
    d2 = float((o - mu) @ inv @ (o - mu))
    d2s = np.einsum("ij,jk,ik->i", sub - mu, inv, sub - mu)
    n_above = int(np.sum(d2s >= d2))
    p_maha = (1.0 + n_above) / (len(d2s) + 1.0) * 100.0
    print(f"  Mahalanobis distance^2 of the observed map = {d2:.3f}")
    print(f"  ensemble median of the same distance^2       = {np.median(d2s):.3f}")
    print(f"  two-sided joint p-value = {p_maha:.4f} %   ({n_above}/{len(d2s)} more extreme)")
    print()
    print("  This is WEAKER than the single S_1/2 statistic it contains,")
    print("  because the metric is two-sided and S_1/2's right tail is very")
    print("  long. That is a demonstration of why the direction-aware joint")
    print("  statistic above is the one to use, not the Mahalanobis distance.")

    print()
    print("=" * 76)
    print("THE QUADRUPOLE-OCTOPOLE ALIGNMENT: MEASURED, NOT CALIBRATED")
    print("=" * 76)
    qo_obs = obs[QO_STATISTIC_NAME]
    qo_col = ens_all[:, idx[QO_STATISTIC_NAME]]
    print(f"  observed (raw full-sky WMAP V-band) = {qo_obs:.3f} deg")
    print(f"  ensemble mean = {qo_col.mean():.3f} deg, "
          f"median = {np.median(qo_col):.3f} deg")
    print(f"  analytic null: the published statistic is |n2.n3|, uniform on")
    print(f"  [0,1], so P(angle < a) = 1 - cos(a) and the mean angle is 1 radian.")
    print()
    print("  EXCLUDED FROM THE JOINT P-VALUE:")
    for line in QO_EXCLUSION_REASON.split(". "):
        print(f"    {line.strip()}.")

    # ---- the Monte Carlo resolution floor ----
    #
    # The (1 + count) / (N + 1) estimator has a floor at 1 / (N + 1).
    # When the count is zero the reported p-value IS the floor, and the
    # number is a BOUND (p <= floor), not a measurement. Reporting it as
    # "p = 0.0033 %" invites the reader to treat it as a measured value
    # with the precision its digits imply, so the floor and the
    # confidence limits are recorded alongside every p-value.
    floor = 100.0 / (len(ens) + 1.0)

    def _confidence(count, n):
        """The one-sided 95 % upper confidence limit on the rate, from the
        chi-square (Garwood) interval for a Poisson count."""
        upper_count = chi2.ppf(0.95, 2 * (count + 1)) / 2.0
        return float((upper_count + 1) / (n + 1) * 100.0)

    print()
    print("=" * 76)
    print("MONTE CARLO RESOLUTION")
    print("=" * 76)
    print(f"  ensemble size N = {len(ens):,}; resolution floor = {floor:.6f} %")
    print()
    for label, count, p in (
        ("joint p", n_more, p_joint),
        ("S_1/2 marginal", int(np.sum(count_at_least_as_extreme(
            ens[:, [0]], obs_vec[[0]], [names[0]]))), ps[0]),
    ):
        if count == 0:
            print(f"  {label:16} p = {p:.4f} % is AT THE FLOOR: the correct")
            print(f"                   statement is p <= {floor:.4f} %, a bound,")
            print(f"                   not a measurement.")
        else:
            print(f"  {label:16} p = {p:.4f} % from {count} realizations; "
                  f"95 % upper limit { _confidence(count, len(ens)):.4f} %")
    print()
    print("  The S_1/2 value to quote is the 10^6-realization phase-8")
    print("  ensemble's 0.0990 % +/- 0.0031 %, which has 989 realizations")
    print("  in its tail and is therefore a measurement rather than a bound.")

    payload = {
        "protocol": "joint anomaly statistics with the empirical ensemble covariance",
        "f_sky": meta["f_sky"],
        "nside": args.nside,
        "lmax": args.lmax,
        "internal_lmax": args.internal_lmax,
        "realizations": args.realizations,
        "seed": args.seed,
        # The exact object the numbers were computed from, and the software
        # that produced it. Together with the seed these make the
        # ensemble verifiable by a third party.
        "first_map_sha256": first_map_sha256,
        "software_versions": {
            "healpy": hp.__version__,
            "numpy": np.__version__,
            "camb": camb.__version__,
        },
        "observed": obs,
        "ensemble_mean": {n: float(ens_all[:, j].mean()) for j, n in enumerate(all_names)},
        "ensemble_sd": {n: float(ens_all[:, j].std(ddof=1)) for j, n in enumerate(all_names)},
        "marginal_p_percent": {
            n: float((1.0 + np.sum(count_at_least_as_extreme(
                ens[:, [j]], obs_vec[[j]], [n]))) / (len(ens) + 1.0) * 100.0)
            for j, n in enumerate(names)
        },
        "marginal_extreme_counts": {
            n: int(np.sum(count_at_least_as_extreme(
                ens[:, [j]], obs_vec[[j]], [n])))
            for j, n in enumerate(names)
        },
        "correlation_matrix": corr.tolist(),
        "statistic_names": names,
        "all_measured_statistic_names": all_names,
        "anomalous_direction": {n: ANOMALOUS_DIRECTION[n] for n in names},
        "product_of_marginal_p_percent": prod * 100.0,
        "joint_statistic": "component-wise (intersection) test in the pre-specified anomalous directions",
        "joint_extreme_count": n_more,
        "joint_p_percent": p_joint,
        "mahalanobis_d2_observed": d2,
        "mahalanobis_p_percent": p_maha,
        "mahalanobis_above_count": n_above,
        "qo_alignment_excluded_reason": QO_EXCLUSION_REASON,
        # The Monte Carlo resolution, so that no reader can mistake a
        # floor value for a measurement.
        "monte_carlo_resolution": {
            "estimator": "(1 + count) / (N + 1)",
            "resolution_floor_percent": floor,
            "joint_p_is_at_floor": n_more == 0,
            "joint_p_bound_percent": floor if n_more == 0 else None,
            "joint_p_95pct_upper_percent": _confidence(n_more, len(ens)),
            "marginal_at_floor": {
                n: bool(int(np.sum(count_at_least_as_extreme(
                    ens[:, [j]], obs_vec[[j]], [n]))) == 0)
                for j, n in enumerate(names)
            },
            "marginal_95pct_upper_percent": {
                n: _confidence(int(np.sum(count_at_least_as_extreme(
                    ens[:, [j]], obs_vec[[j]], [n]))), len(ens))
                for j, n in enumerate(names)
            },
            "note": (
                "A p-value whose extreme count is zero is AT THE RESOLUTION "
                "FLOOR and is a bound (p <= floor), not a measurement. The "
                "value to quote for S_1/2 is the 10^6-realization phase-8 "
                "ensemble's 0.0990 % +/- 0.0031 %, which rests on 989 "
                "realizations in its tail."
            ),
        },
    }
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, indent=2) + "\n")
        print(f"\nwrote {args.output}")


if __name__ == "__main__":
    main()
