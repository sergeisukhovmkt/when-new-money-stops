"""Checks prompted by the author's review of Theorem 1: sign of theta, rule of thumb (Corollary 2), buffer upkeep in normal times."""
import math
import numpy as np
from model import *

def growth_kept(f, w, x):
    """Price growth when fills run at rate x <= cap and sales keep the liquid share at w."""
    return (f.nu - f.eta * x) / (1 + (1 + f.eta) * w / (1 - w))

def time_to_drift(f, w0, w1, lam):
    """Quarters for shocks at rate lam, paid from cash with no upkeep, to take the liquid share from w0 to w1."""
    k = lam - f.m1; b = k + f.muhat; c0, c1 = w0 / (1 - w0), w1 / (1 - w1)
    return math.log((k + b * c0) / (k + b * c1)) / b

def drift_raw(f, w0, w1, lam, dt=.001):
    c, a, t = w0, 1 - w0, 0.0
    while c / (a + c) > w1: c, a, t = c - (lam - f.m1) * a * dt, a * (1 + (lam - f.m1 + f.muhat) * dt), t + dt
    return t

def kept_raw(f, w, x, dt=.001, n=4000):
    """Raw balance sheet: true assets, cash, shares; sales restore the liquid share at each step."""
    N, C, A = 1.0, w, (1 - w) / (1 + f.delta); od = 1 + f.delta; p0 = 1.0
    for _ in range(n):
        p = (C + od * A) / N; rep = f.m * A * dt; C += rep - x * N * p * dt; A += f.mu * A * dt - rep; N *= math.exp(-x * dt)
        y = (w * (C + od * A) - C) / (1 - w + w * od * (1 + f.beta)); C += y; A -= y * (1 + f.beta)
    return math.log((C + od * A) / N / p0) / (n * dt)

if __name__ == "__main__":
    rng = np.random.default_rng(3); n = neg = 0; slack = np.inf; dmin = np.inf
    while n < 200000:
        f = Fund(cap=rng.uniform(.005, .3), mu=rng.uniform(.0005, .03), delta=rng.uniform(0, .08), h=rng.uniform(.005, .3), m=rng.uniform(0, .03))
        if f.s <= 0 or f.muhat <= 0 or f.k <= 0: continue
        n += 1; th = f.m1 - f.muhat; neg += th < 0
        dmin = min(dmin, (f.muhat + th * f.s / (f.kappa + f.s)) / f.muhat)
        slack = min(slack, f.eta / f.muhat * (1 - f.floor / f.kappa) / T_star(f))
    print(f"{n} funds, {neg} with theta<0: min slope factor {dmin:.4f} (>0), min bound/T* {slack:.6f} (>=1)")
    f = Fund(); l = -math.log(.97)
    print(f"upkeep: formula {growth_kept(f,.3,l):.6f} raw {kept_raw(f,.3,l):.6f}; at the floor {growth_kept(f,.3,f.floor):.1e} raw {kept_raw(f,.3,f.floor):.1e}; above {kept_raw(f,.3,.045):.1e}")
    for w0 in (.35, .40, .50): print(f"no upkeep: {w0:.0%} -> omega* in {time_to_drift(f,w0,omega_C(f),l):.2f} quarters (raw {drift_raw(f,w0,omega_C(f),l):.2f})")
