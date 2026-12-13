"""Lemma 2 and Theorem 1 by brute force: for random queue paths (any timing, partial, mixed requests) joining the line at the
first strategic date is worth more than today's price whenever the buffer exceeds omega*. Just below omega*, a full queue breaks this."""
import numpy as np
from model import *
rng = np.random.default_rng(7); dt = .01; worst = np.inf; n = 0; t = np.arange(0, 500, dt)
while n < 400:
    f = Fund(cap=rng.uniform(.03, .16), mu=rng.uniform(.0015, .007), delta=rng.uniform(0, .05), h=rng.uniform(.03, .15), m=rng.uniform(.003, .02))
    if f.s <= 0 or f.muhat <= 0: continue
    w = omega_C(f) * 1.02 + 1e-3
    if w >= .995: continue
    T = survival_time(f, w)
    drift = np.where(t < T, f.muhat * (1 - w) * np.exp(f.b * np.minimum(t, T)), -f.s * (1 - w) * np.exp(f.b * T - f.s * np.maximum(t - T, 0)))
    knots = rng.uniform(.02, 1, 60) ** rng.choice([.2, 1, 3]); q = np.interp(t, np.linspace(0, 500, 60) * rng.uniform(.05, 1), knots)
    S = np.exp(-np.cumsum(f.kappa / q) * dt)
    worst = min(worst, float((drift * S).sum() * dt) / (1 - w)); n += 1
print(f"{n} random funds and queue paths above omega*: smallest (value in line - price) = {worst:.2e} (theory: > 0)")
f = Fund(); print(f"just below omega*, full queue: {line_value(f, omega_C(f) * .98) - 1:.2e} (theory: < 0)")
