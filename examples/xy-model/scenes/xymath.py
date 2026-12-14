"""xymath: the exact XY-model toy, pure numpy. Every number on screen comes from here.

LOCK (storyboard.yaml):
    Grid n x n (n = 8), sites (c, r), c = column, r = row, origin bottom-left, PERIODIC edges.
    Arrays are indexed theta[c, r]. Angles in DEGREES, 0 = right, counterclockwise positive.
    Units J = kB = 1.

Catalogue
    N                               8 (grid size)
    A, B                            (6, 6), (7, 6): featured neighbour pair; A_DEG = 350, B_DEG = 10
    T_COLD, T_HOT, T_BKT_NEAR       0.8, 1.3, 0.9
    COLD, HOT, FROZEN               the locked (8, 8) angle grids (degrees in [0, 360))
    cold_grid(jitter_seed=8, override=True)   COLD recipe; other seeds give fresh-jitter variants
    COLD_VARIANTS                   10 grids: cold_grid(s) for s in 21..30 (s05 average / jiggle)
    HOT_SEED                        13; hot_grid(seed) = rng(seed).uniform(0, 360, (n, n))
    wrap(d)                         wrap degrees into (-180, 180]
    wrap360(a)                      wrap degrees into [0, 360)
    lerp_angle(a, b, u)             shortest-way interpolation (arrays OK), result in [0, 360)
    windings(theta)                 (n, n) int array w[c, r] for the square with lower-left (c, r),
                                    centre (c + .5, r + .5); loop (c,r)->(c+1,r)->(c+1,r+1)->(c,r+1)
    defects(theta)                  [(x, y, +1/-1), ...] square centres with nonzero winding, sorted
    count_defects(theta)            (n_vortices, n_antivortices)
    LOOP_SQUARE                     [(2,3), (3,3), (3,4), (2,4), (2,3)] (s04 walk around the vortex)
    loop_turns(theta, corners)      cumulative wrapped turn (deg) along a corner path (s04 counter)
    bond_energy(a, b)               -cos(a - b)  (bond_energy(350, 10) = -0.94)
    bonds(n)                        list of the 2 n^2 periodic bonds ((c, r), (c2, r2)), right then up
    energy(theta)                   total periodic energy (sum over 2 n^2 bonds)
    energy_per_site(theta)          energy / n^2
    score(theta, T)                 (n, n) theoretical score d log p / d theta_i (per radian)
                                    = (1/T) sum_nbrs sin(theta_j - theta_i); >0 = turn counterclockwise
    tug(a_deg, b_deg, T)            one-neighbour tug on a from b: sin(b - a) / T (tug(350, 10, .8) = 0.43)
    neighbours(c, r, n)             the 4 periodic nearest neighbours
    net_direction(theta)            (angle_deg, magnitude per site) of the summed needle vectors
    rotate_all(theta, deg)          global rotation (energy invariant)
    add_wrapped_noise(theta, sigma_rad, seed)   wrapped-normal noise (sigma in RADIANS like the paper)
    noising_sequence(theta, sigmas, seed)       list of progressively noised grids (same noise draw scaled)
    twist_curves(theta, T, site, watch, phis)   theory tug at each `watch` site as `site` rotates through phis
    TWIST_WATCH                     [B, (7, 7), (2, 1)]
    metropolis(n, T, sweeps, seed)  small checkerboard Metropolis Monte Carlo (thumbnails / mini-grids)
    Flat-space point picture:
    tip(deg)                        (cos, sin) of the needle tip on the unit circle
    TIP_A, TIP_B                    (0.985, -0.174), (0.985, 0.174)
    FLAT_KICK                       (1.25, -0.05); radius 1.25 (off the circle)
    CIRCLE_KICK_DEG                 +25 (A: 350 -> 15)
    BLOWUP_SIGMAS, BLOWUP_REL       (0.3, 0.1, 0.03, 0.01), (1, 3, 10, 30): PINK length relative to sigma=.3
    radial_tangential(p, target_deg)  split a flat point's return arrow into (radial, tangential) 2-vectors
    PAPER_SIGMAS                    the paper's 147 geometric noise levels 0.01..3.0
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

N = 8
A, B = (6, 6), (7, 6)
A_DEG, B_DEG = 350.0, 10.0
T_COLD, T_HOT, T_BKT_NEAR = 0.8, 1.3, 0.9
HOT_SEED, COLD_SEED = 13, 8
LOOP_SQUARE = [(2, 3), (3, 3), (3, 4), (2, 4), (2, 3)]
TWIST_WATCH = [B, (7, 7), (2, 1)]


# ----------------------------------------------------------------- angle helpers

def wrap(d):
    """Wrap degrees into (-180, 180]."""
    d = np.asarray(d, dtype=float)
    out = 180.0 - np.mod(180.0 - d, 360.0)
    return out if out.ndim else float(out)


def wrap360(a):
    out = np.mod(np.asarray(a, dtype=float), 360.0)
    return out if out.ndim else float(out)


def lerp_angle(a, b, u):
    """Shortest-way interpolation from a to b at fraction u (degrees)."""
    a = np.asarray(a, dtype=float)
    return wrap360(a + u * wrap(np.asarray(b, dtype=float) - a))


# ------------------------------------------------------------------------ grids

def cold_grid(jitter_seed: int = COLD_SEED, override: bool = True, n: int = N) -> np.ndarray:
    c, r = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")  # [c, r]
    base = np.degrees(np.arctan2(r - 3.5, c - 2.5) - np.arctan2(r - 3.5, c - 4.5))
    th = base + np.random.default_rng(jitter_seed).uniform(-10, 10, (n, n))
    if override:
        th[A] = A_DEG
        th[B] = B_DEG
    return wrap360(th)


def hot_grid(seed: int = HOT_SEED, n: int = N) -> np.ndarray:
    return np.random.default_rng(seed).uniform(0, 360, (n, n))


COLD = cold_grid()
HOT = hot_grid()
FROZEN = np.zeros((N, N))
COLD_VARIANTS = [cold_grid(s) for s in range(21, 31)]


# --------------------------------------------------------------------- topology

def windings(theta) -> np.ndarray:
    th = np.asarray(theta, float)
    p00 = th
    p10 = np.roll(th, -1, axis=0)                     # (c+1, r)
    p11 = np.roll(np.roll(th, -1, axis=0), -1, axis=1)  # (c+1, r+1)
    p01 = np.roll(th, -1, axis=1)                     # (c, r+1)
    tot = wrap(p10 - p00) + wrap(p11 - p10) + wrap(p01 - p11) + wrap(p00 - p01)
    return np.rint(tot / 360.0).astype(int)


def defects(theta):
    w = windings(theta)
    out = [(c + 0.5, r + 0.5, int(w[c, r])) for c in range(w.shape[0]) for r in range(w.shape[1]) if w[c, r]]
    return sorted(out)


def count_defects(theta):
    w = windings(theta)
    return int((w > 0).sum()), int((w < 0).sum())


def loop_turns(theta, corners=LOOP_SQUARE) -> np.ndarray:
    """Cumulative turn (deg) of the needle direction walking the corner path; last = 360 * winding."""
    th = np.asarray(theta, float)
    vals = [th[c, r] for c, r in corners]
    steps = [0.0] + [wrap(vals[i + 1] - vals[i]) for i in range(len(vals) - 1)]
    return np.cumsum(steps)


# ----------------------------------------------------------------------- energy

def bond_energy(a, b):
    return -np.cos(np.radians(np.asarray(a, float) - np.asarray(b, float)))


def neighbours(c: int, r: int, n: int = N):
    return [((c + 1) % n, r), ((c - 1) % n, r), (c, (r + 1) % n), (c, (r - 1) % n)]


def bonds(n: int = N):
    """All 2 n^2 periodic bonds: each site to its right neighbour, then to its up neighbour."""
    out = [((c, r), ((c + 1) % n, r)) for r in range(n) for c in range(n)]
    out += [((c, r), (c, (r + 1) % n)) for r in range(n) for c in range(n)]
    return out


def energy(theta) -> float:
    th = np.radians(np.asarray(theta, float))
    return float(-(np.cos(th - np.roll(th, -1, 0)).sum() + np.cos(th - np.roll(th, -1, 1)).sum()))


def energy_per_site(theta) -> float:
    return energy(theta) / np.asarray(theta).size


def score(theta, T: float) -> np.ndarray:
    """d log p / d theta_i = -(1/T) dE/dtheta_i = (1/T) sum_j sin(theta_j - theta_i) (per radian)."""
    th = np.radians(np.asarray(theta, float))
    s = sum(np.sin(np.roll(th, k, ax) - th) for ax in (0, 1) for k in (1, -1))
    return s / T


def tug(a_deg, b_deg, T: float):
    """Tug on needle a from a single neighbour b: sin(b - a) / T (>0 counterclockwise)."""
    return np.sin(np.radians(np.asarray(b_deg, float) - np.asarray(a_deg, float))) / T


def net_direction(theta):
    th = np.radians(np.asarray(theta, float))
    x, y = np.cos(th).sum(), np.sin(th).sum()
    return float(np.degrees(np.arctan2(y, x)) % 360), float(np.hypot(x, y) / th.size)


def rotate_all(theta, deg: float):
    return wrap360(np.asarray(theta, float) + deg)


# ------------------------------------------------------------------------ noise

PAPER_SIGMAS = np.geomspace(0.01, 3.0, 147)


def add_wrapped_noise(theta, sigma_rad: float, seed: int = 0):
    z = np.random.default_rng(seed).standard_normal(np.shape(theta))
    return wrap360(np.asarray(theta, float) + np.degrees(sigma_rad * z))


def noising_sequence(theta, sigmas=(0.01, 0.1, 0.4, 1.0, 3.0), seed: int = 0):
    """Grids noised with the SAME draw scaled by each sigma (radians): a smooth scramble."""
    z = np.random.default_rng(seed).standard_normal(np.shape(theta))
    return [wrap360(np.asarray(theta, float) + np.degrees(s * z)) for s in sigmas]


def twist_curves(theta, T: float = 0.1, site=A, watch=TWIST_WATCH, phis=None):
    """Theory tug (score per radian) on `site` and each `watch` site as `site` turns through phis.
    Returns (phis, {site: array, w1: array, ...})."""
    phis = np.linspace(0, 360, 181) if phis is None else np.asarray(phis, float)
    th = np.array(theta, float)
    out = {s: np.zeros(len(phis)) for s in [site, *watch]}
    for i, p in enumerate(phis):
        th[site] = p
        s = score(th, T)
        for k in out:
            out[k][i] = s[k]
    return phis, out


@lru_cache(maxsize=32)
def metropolis(n: int = 16, T: float = 0.8, sweeps: int = 300, seed: int = 0) -> np.ndarray:
    """Checkerboard Metropolis from a cold start; returns degrees [c, r]. Illustration / thumbnails."""
    rng = np.random.default_rng(seed)
    th = np.zeros((n, n))
    cc, rr = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    masks = [((cc + rr) % 2) == k for k in (0, 1)]
    for _ in range(sweeps):
        for m in masks:
            prop = th + rng.uniform(-1, 1, th.shape) * 1.2
            nb = [np.roll(th, k, ax) for ax in (0, 1) for k in (1, -1)]
            e_old = -sum(np.cos(th - x) for x in nb)
            e_new = -sum(np.cos(prop - x) for x in nb)
            acc = (rng.random(th.shape) < np.exp(-(e_new - e_old) / T)) & m
            th = np.where(acc, prop, th)
    return wrap360(np.degrees(th))


# ------------------------------------------------------------ flat-space picture

def tip(deg):
    a = np.radians(np.asarray(deg, float))
    return np.stack([np.cos(a), np.sin(a)], axis=-1)


TIP_A, TIP_B = tip(A_DEG), tip(B_DEG)
FLAT_KICK = np.array([1.25, -0.05])
CIRCLE_KICK_DEG = 25.0
BLOWUP_SIGMAS = (0.3, 0.1, 0.03, 0.01)
BLOWUP_REL = tuple(BLOWUP_SIGMAS[0] / s for s in BLOWUP_SIGMAS)  # 1, 3, 10, 30


def radial_tangential(p, target_deg: float = A_DEG):
    """Return arrow at flat point p toward the circle point at target_deg, split into
    (radial part back onto the circle, tangential part along the circle)."""
    p = np.asarray(p, float)
    r = np.linalg.norm(p)
    u_r = p / r
    u_t = np.array([-u_r[1], u_r[0]])
    d = tip(target_deg) - p
    return (d @ u_r) * u_r, (d @ u_t) * u_t


# ------------------------------------------------------------- v2 additions
# pair_grid(v, av, seed)       cold-like grid with one vortex at square centre v and antivortex at av
# FRESH                        diffusion's 'new grid, not a copy': pair at (1.5, 5.5) / (3.5, 5.5)
# POLISHED                     sample/evidence/close 'polished grid': pair at (5.5, 1.5) / (5.5, 3.5)
# AV_LOOP                      walk around the antivortex square (4.5, 3.5) (s04)
# twisted(theta, step=6)       stiffness twist: column c gets + c * step degrees (s04 LOCK)
# TWIST_STEP                   6
# stiffness_curve(T)           schematic stiffness vs temperature (falls sharply near 0.95)
# ruler(T)                     theory line 2T/pi
# crossing_T()                 where the schematic curve crosses the ruler (about 0.9)
# FIG9_SIZES, FIG9             Fig. 9 re-drawn: {name: (intercept, [T_c at sizes 8..64])} (approx. read-off)
# FIG9_X(L)                    1 / (ln L)^2

def pair_grid(v=(2.5, 3.5), av=(4.5, 3.5), seed: int = COLD_SEED, n: int = N) -> np.ndarray:
    c, r = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    base = np.degrees(np.arctan2(r - v[1], c - v[0]) - np.arctan2(r - av[1], c - av[0]))
    return wrap360(base + np.random.default_rng(seed).uniform(-10, 10, (n, n)))


FRESH = pair_grid((1.5, 5.5), (3.5, 5.5), 41)
POLISHED = pair_grid((5.5, 1.5), (5.5, 3.5), 42)
AV_LOOP = [(4, 3), (5, 3), (5, 4), (4, 4), (4, 3)]
TWIST_STEP = 6.0


def twisted(theta=None, step: float = TWIST_STEP):
    th = COLD if theta is None else np.asarray(theta, float)
    return wrap360(th + step * np.arange(th.shape[0])[:, None])


def stiffness_curve(T):
    """Schematic stiffness: gentle fall, sharp collapse near 0.95 (crosses 2T/pi near 0.9)."""
    T = np.asarray(T, float)
    return (1 - 0.32 * T) / (1 + np.exp((T - 0.95) / 0.03))


def ruler(T):
    return 2 * np.asarray(T, float) / np.pi


def crossing_T() -> float:
    T = np.linspace(0.5, 1.2, 7001)
    return float(T[np.argmin(np.abs(stiffness_curve(T) - ruler(T)))])


FIG9_SIZES = [8, 16, 24, 32, 48, 64]
FIG9 = {  # name: (printed intercept, approximate read-off per size)
    "mc": (0.902, [0.958, 0.9335, 0.927, 0.922, 0.9175, 0.9175]),
    "mala": (0.893, [0.959, 0.944, 0.930, 0.922, 0.9095, 0.903]),
    "ode": (0.871, [1.012, 0.955, 0.933, 0.925, 0.910, 0.904]),
}


def FIG9_X(L):
    return 1.0 / np.log(np.asarray(L, float)) ** 2


assert defects(FRESH) == [(1.5, 5.5, 1), (3.5, 5.5, -1)]
assert defects(POLISHED) == [(5.5, 1.5, 1), (5.5, 3.5, -1)]


# ----------------------------------------------------------------- self-check

assert defects(COLD) == [(2.5, 3.5, 1), (4.5, 3.5, -1)], defects(COLD)
assert count_defects(HOT) == (10, 10), count_defects(HOT)
assert defects(FROZEN) == []
assert abs(float(bond_energy(A_DEG, B_DEG)) + 0.94) < 0.005
assert abs(float(tug(A_DEG, B_DEG, T_COLD)) - 0.43) < 0.005
assert round(loop_turns(COLD)[-1]) == 360

if __name__ == "__main__":
    print("COLD defects", defects(COLD), "E", round(energy(COLD), 2))
    print("HOT counts", count_defects(HOT), "E", round(energy(HOT), 2))
    print("FROZEN E", energy(FROZEN))
    print("bond A-B", round(float(bond_energy(A_DEG, B_DEG)), 3), "tug", round(float(tug(A_DEG, B_DEG, T_COLD)), 3))
    print("variants E", [round(energy(g), 1) for g in COLD_VARIANTS])
    print("variant defects", [count_defects(g) for g in COLD_VARIANTS])
    print("loop turns", loop_turns(COLD).round(1))
    print("net dir COLD", net_direction(COLD))
    print("tips", TIP_A.round(3), TIP_B.round(3), "kick r", np.linalg.norm(FLAT_KICK))
    print("blowup", BLOWUP_REL)
    print("score A", round(float(score(COLD, T_COLD)[A]), 3))
    for T in (0.5, 0.8, 1.3):
        g = metropolis(16, T, 200, 0)
        print("MC16", T, count_defects(g), round(energy_per_site(g), 2))
