"""Attacks the theorem on newcomers: above the zero-inflow buffer no subscription path n>=0 can make a place in line worth less than the exit price.
Cash first, full line; also the partial integrals G(t), which cover lines of any size. All cases are integrated together. Writes results/newcomers.json."""
import json, math
import numpy as np
from model import *
from sec import ROOT

def simulate(F, w, plan, dt=.02):
    """F: funds, one per case; w: starting liquid shares; plan(step time, y) -> subscriptions. Returns G at the end and its minimum over time."""
    g = lambda k: np.array([getattr(f, k) for f in F]); ka, k, mh, nu, eta, mu, m = map(g, ("kappa", "k", "muhat", "nu", "eta", "mu", "m"))
    a, c = np.ones(len(F)), w / (1 - w); G = np.zeros(len(F)); low = G.copy(); t = 0.0; D = np.exp(-ka * dt)
    for i in range(int(min(18 / ka.min(), 450) / dt)):
        v = plan(t, c / a); need = (k - v) * a; burn = np.where(need > 0, c / np.maximum(need, 1e-300), np.inf); d = np.minimum(burn, dt)      # time with cash in this step
        e = np.exp(-ka * t); G += e * mh * a * d; a1 = a * np.exp((ka - v + mu - m) * d); c = np.where(burn <= dt, 0.0, c - need * d)
        r = nu - eta * (ka - v); G += e * np.exp(-ka * d) * r * a1 * (dt - d); a = a1 * np.exp(r * (dt - d)); t += dt; low = np.minimum(low, G)
    return G, low

if __name__ == "__main__":
    rng = np.random.default_rng(5); F = []
    while len(F) < 200:
        f = Fund(cap=rng.uniform(.04, .15), mu=rng.uniform(.0025, .008), delta=rng.uniform(0, .05), h=rng.uniform(.03, .2), m=rng.uniform(.003, .03))
        if f.s > 0 and 0 < f.muhat < f.kappa and f.k > 0 and not math.isinf(T_star(f)) and .005 < omega_C(f) < .9: F.append(f)
    w = np.array([omega_C(f) for f in F]); none = lambda t, y: np.zeros(len(y)); below, _ = simulate(F, w * .95, none); above, _ = simulate(F, w + .05 * np.minimum(w, 1 - w), none)
    P = 60; FF = [f for f in F for _ in range(P)]; W = np.repeat(w + .05 * np.minimum(w, 1 - w), P); n = len(FF); ka = np.array([f.kappa for f in FF]); kind = np.tile(np.arange(P), len(F)) % 3
    Z = rng.uniform(0, 2, (60, n)) * ka * (rng.random((60, n)) < rng.uniform(.1, .9, n)); L = rng.uniform(1, 12, n); lo, wide, lev, stop = rng.uniform(0, 1, n), rng.uniform(0, 4, n), rng.uniform(0, 2, n) * ka, rng.uniform(1, 60, n)
    def plan(t, y):                                                # random steps; subscriptions only in a band of y; subscriptions that stop suddenly
        s = np.minimum((t / L).astype(int), 59); return np.where(kind == 0, Z[s, np.arange(n)] * (t / L < 60), np.where(kind == 1, lev * ((y > lo) & (y < lo + wide)), lev * (t < stop)))
    G, low = simulate(FF, W, plan); out = dict(funds=len(F), paths=n, broken=int(((G <= 0) | (low < -1e-4)).sum()), lowest=float(G.min()), lowest_partial=float(low.min()), zero_inflow_negative_just_below=int((below < 0).sum()), zero_inflow_positive_just_above=int((above > 0).sum()),
        critical_inflow={f"{mu:.2%}": round(Fund(mu=mu).kappa - Fund(mu=mu).floor, 5) for mu in (.0032, .004)})
    (ROOT / "results" / "newcomers.json").write_text(json.dumps(out, indent=1), encoding="utf-8"); print(out)
