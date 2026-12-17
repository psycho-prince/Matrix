#!/usr/bin/env python3
"""The PUBLISHED de Oliveira-Costa (2003) quadrupole-octopole axis.

Published definition (de Oliveira-Costa, Tegmark, Zaldarriaga & Hamilton,
arXiv:astro-ph/0307282, ApJ 597, L21, section "The quadrupole-octopole
alignment"), quoted verbatim:

    "A simple way to quantify a preferred axis for arbitrary multipoles is to
    think of the CMB map as a wave function
        delta T / T (n) = psi(n)
    and find the axis n around which the angular momentum dispersion
        < psi | (n . L)^2 | psi > = sum_m m^2 |a_lm(n)|^2
    is maximized."

    "Here a_lm(n) denotes the spherical harmonic coefficients of the CMB map
    in a rotated coordinate system with its z-axis in the n direction."

    "In practice, we perform the maximization by evaluating (Leq) at all the
    unit vectors n corresponding to 3,145,728 HEALPix pixel centers at
    resolution nside=512, which pinpoints the maximum to within half the
    pixel spacing, about 0.06 degrees."

Published WMAP values from the same paper:

    n2 = (-0.1145, -0.5265, 0.8424)
    n3 = (-0.2578, -0.4207, 0.8698)
    "|n2 . n3| ~ 0.9838, corresponding to a separation of 10.3 degrees"

Null hypothesis, also verbatim:

    "Under the null hypothesis that the CMB is an isotropic random field, the
    quadrupole and octopole are statistically independent, with the unit
    vectors n2 and n3 being independently drawn from a distribution where
    all directions are equally likely. This means that the dot product
    n2 . n3 is a uniformly distributed random variable on the interval
    [-1,1]."

    "Eq(Leq) does not distinguish between n and -n (we find a preferred axis,
    not a preferred direction), so let us quantify the alignment by studying
    the quantity |n2 . n3| which has a uniform distribution on the unit
    interval [0,1]."

Full-sky requirement
--------------------
The statistic needs the full-sky coefficients: a masked cut-sky map's
a_lm are not the coefficients of a rotation of the full sky. Muir,
Adhikari & Huterer (2018), Phys. Rev. D 98, 023521, state it explicitly
when describing their quadrupole-octopole alignment statistic:

    "Because multipole vectors are defined in terms of a_lm, this measurement
    can only be done on full-sky maps."

This module therefore works on a full-sky map.

Implementation
--------------
The paper's brute-force scan over 3,145,728 pixel centres is equivalent to
an exact algebraic construction.

In the frame rotated so that z lies along n, the statistic is

    F(n) = sum_m m^2 |a_lm(n)|^2 = <a| (n . L)^2 |a> = n^T M n

where L_i are the angular-momentum generators in the |l,m> basis and

    M_ij = a^dagger L_i L_j a

is the angular-momentum density tensor of the multipole. Because M is
symmetric, F(-n) = F(n), which reproduces the paper's statement that the
statistic "does not distinguish between n and -n". The maximizing axis is
therefore the eigenvector of M with the largest eigenvalue.

This is exact, not an approximation, and it is O(l^3) instead of a scan over
three million pixel centres. The equivalence is pinned by
tests/test_qo_axis.py, which checks F(n) = n^T M n against healpy's own
rotate_alm at random axes, and checks the resulting axes against the
paper's published values.

Generator conventions
---------------------
The generators are the ones healpy's own ``rotate_alm`` implements, fixed
by differentiating it:

    L_z |l,m> = -m |l,m>            (a z-rotation by psi gives exp(-i m psi))
    L_x = (J_+ + J_-)/2
    L_y = -i(J_+ - J_-)/2
    J_+ |l,m> = sqrt((l-m)(l+m+1)) |l,m+1>

With these, F(n) = n^T M n reproduces healpy's rotated coefficients to
1e-15 relative.

healpy alm indexing
-------------------
healpy's ``Alm.getidx(lmax, l, m)`` returns

    m * (2*lmax + 1 - m) // 2 + l

which is NEGATIVE for m < 0, because the alm array stores only the m = 0,
+1, +2, ... blocks; there are no negative-m slots. Indexing ``alm[idx]``
with such a negative value either raises IndexError or silently reads a
different coefficient through Python's negative indexing.

The negative-m coefficients are recovered from the reality condition for a
real field,

    a_{l,-m} = (-1)^m * conj(a_{lm}),

which is what :func:`alm_coefficients` does.
"""
from __future__ import annotations

import numpy as np

try:
    import healpy as hp
except ImportError:  # pragma: no cover
    hp = None


def alm_coefficients(alm: np.ndarray, lmax: int, l: int) -> np.ndarray:
    """The coefficients a_{l,m} for m = -l..l, in order.

    Positive m is read directly from the healpy array; negative m comes
    from the reality condition a_{l,-m} = (-1)^m conj(a_{lm}).
    """
    out = np.zeros(2 * l + 1, dtype=complex)
    for m in range(0, l + 1):
        out[m + l] = alm[hp.Alm.getidx(lmax, l, m)]
    for m in range(1, l + 1):
        out[l - m] = ((-1) ** m) * np.conj(out[l + m])
    return out


def real_to_complex(a_real: np.ndarray, lmax: int, l: int) -> np.ndarray:
    """Convert the paper's real-valued a_lm into the healpy complex alm.

    The paper (Appendix A of arXiv:astro-ph/0307282) defines the real-valued
    coefficients by

        "the vector of 2l+1 complex numbers a_lm (m=-l,...,l) specifying the
        lth harmonic is replaced by a vector of 2l+1 real numbers a_lm given
        by sqrt(2) Im a_lm, a_00, sqrt(2) Re a_lm"

    so, for m > 0:

        Re a_lm = a_real[l+m] / sqrt(2)
        Im a_lm = a_real[l-m] / sqrt(2)

    and a_l0 = a_real[l]. This is the inverse of
    :func:`complex_to_real`.
    """
    alm = np.zeros(hp.Alm.getsize(lmax), dtype=complex)
    alm[hp.Alm.getidx(lmax, l, 0)] = a_real[l]
    for m in range(1, l + 1):
        re = a_real[l + m] / np.sqrt(2.0)
        im = a_real[l - m] / np.sqrt(2.0)
        alm[hp.Alm.getidx(lmax, l, m)] = re + 1j * im
    return alm


def complex_to_real(alm_complex: np.ndarray, lmax: int, l: int) -> np.ndarray:
    """Convert the complex a_lm into the paper's real-valued a_lm.

    Ordering is m = -l ... +l, matching the paper's Table 3.
    """
    out = np.zeros(2 * l + 1, dtype=float)
    out[l] = np.real(alm_complex[hp.Alm.getidx(lmax, l, 0)])
    for m in range(1, l + 1):
        a = alm_complex[hp.Alm.getidx(lmax, l, m)]
        out[l + m] = np.sqrt(2.0) * np.real(a)
        out[l - m] = np.sqrt(2.0) * np.imag(a)
    return out


def _generators(l: int):
    """The angular-momentum generators, in healpy's rotate_alm convention.

        L_z |l,m> = -m |l,m>
        L_x = (J_+ + J_-)/2
        L_y = -i(J_+ - J_-)/2
    """
    size = 2 * l + 1
    lz = np.zeros((size, size), dtype=complex)
    lx = np.zeros((size, size), dtype=complex)
    ly = np.zeros((size, size), dtype=complex)
    for i, m in enumerate(range(-l, l + 1)):
        lz[i, i] = -m
        if m < l:
            # J_+ |l,m> = sqrt((l-m)(l+m+1)) |l,m+1>
            s = np.sqrt((l - m) * (l + m + 1))
            lx[i, i + 1] = s / 2.0
            lx[i + 1, i] = s / 2.0
            ly[i, i + 1] = -1j * s / 2.0
            ly[i + 1, i] = +1j * s / 2.0
    return lx, ly, lz


def angular_momentum_tensor(alm: np.ndarray, l: int) -> np.ndarray:
    """M_ij = a^dagger L_i L_j a for multipole l.

    The maximizing axis of the published statistic is the eigenvector of this
    tensor with the largest eigenvalue.
    """
    lmax = hp.Alm.getlmax(len(alm))
    a = alm_coefficients(alm, lmax, l)
    lx, ly, lz = _generators(l)
    gens = (lx, ly, lz)
    M = np.zeros((3, 3), dtype=complex)
    for i in range(3):
        for j in range(3):
            M[i, j] = np.vdot(a, gens[i] @ gens[j] @ a)
    # The tensor is real and symmetric; symmetrise away numerical noise.
    M = 0.5 * (M + M.conj().T)
    return np.real(M)


def preferred_axis(alm: np.ndarray, l: int) -> np.ndarray:
    """The published preferred axis of multipole l (unit vector).

    The axis is the eigenvector of the angular-momentum density tensor with
    the largest eigenvalue. Its sign is arbitrary, matching the paper's
    statement that the statistic does not distinguish n from -n.
    """
    M = angular_momentum_tensor(alm, l)
    evals, evecs = np.linalg.eigh(M)
    axis = np.real(evecs[:, int(np.argmax(evals))])
    norm = np.linalg.norm(axis)
    return axis / norm if norm > 0 else axis


def qo_alignment_deg(alm: np.ndarray) -> float:
    """The published quadrupole-octopole separation, in degrees.

    The statistic is |n2 . n3|, uniform on [0,1] under the null, and the
    angle is arccos of that. Using |.| is what makes the null uniform:
    the axes are headless, so a dot product of -0.98 is exactly as aligned
    as one of +0.98.
    """
    n2 = preferred_axis(alm, 2)
    n3 = preferred_axis(alm, 3)
    cos_abs = float(abs(np.clip(np.dot(n2, n3), -1.0, 1.0)))
    return float(np.degrees(np.arccos(cos_abs)))


def qo_alignment_from_map(map_uK: np.ndarray, lmax: int = 3) -> float:
    """The published quadrupole-octopole separation of a FULL-SKY map.

    The map must be full-sky: the statistic is defined on the a_lm of the
    full sky, and a masked cut-sky map's coefficients are not a rotation of
    the full sky's.
    """
    alm = hp.map2alm(map_uK, lmax=lmax, iter=0, pol=False)
    return qo_alignment_deg(alm)
