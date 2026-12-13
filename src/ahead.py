"""Sell-ahead rule: table of run thresholds and tolerated forced sellers; solver check of the sufficient condition."""
import json, math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from check_ahead import margin, smallest_start
from discrete import *
from model import *

ROOT = Path(__file__).resolve().parent.parent
W = (0, .05, .10, .20)
STEP = .01

def target(f): return min(omega_discrete(f) + .005, .99)
def climb_time(f, w0, w1, step=STEP): return f.window * math.ceil(math.log((1 + f.eta * w1) / (1 + f.eta * w0)) / -math.log1p(-step) + 1) if w1 > w0 else 0.0

def full_target(f, w, l, step, t0):
    """Target that meets the backlog condition of the theorem as well: survival time of the discrete run-proof buffer, one window,
    and the time needed to clear the shocked investors who pile up during the climb."""
    t = t0
    for _ in range(60):
        new = buffer_for_time(f, survival_time(f, t0) + f.window + l * climb_time(f, w, t, step) / (f.kappa - l))
        if new > .95: return None
        if new <= t + 1e-9: return t
        t = new
    return None

def job(a):
    mu, nm, K, D, w = a; f = Fund(mu=mu, cap=K, window=D); l = -math.log(1 - f.lam); t = target(f)
    return dict(mu=mu, cap=nm, w=w, target=t, margin=margin(f, w, t, l, climb_time(f, w, t)),
                phi=phi_star(f, w, "sell_ahead", 8, target=t, step=STEP), tip=tipping(f, w, "sell_ahead", target=t, step=STEP),
                phi_cash=phi_star(f, w, "cash_first", 8), tip_cash=tipping(f, w, "cash_first"))

def random_job(seed):
    """One random fund that meets both conditions of the theorem and can be run under cash first; returns the number of runs found, or None if the draw does not qualify."""
    r = np.random.default_rng(seed); l = -math.log(.97)
    f = Fund(cap=r.uniform(.01, .1), window=r.choice([1/3, 1.0]), mu=r.uniform(.002, .008), delta=r.uniform(0, .05), h=r.uniform(.03, .15), m=r.uniform(.005, .025))
    if f.kappa <= max(f.floor, 1.05 * l) or f.kappa > .2 or f.muhat <= 0 or f.m1 > l or f.floor <= l: return None
    if margin(f, .5 * omega_C(f), omega_C(f), l) <= 0: return None      # cheap closed-form screen
    t0 = target(f); w = r.uniform(0, .5) * t0; best = None
    for step in (.005, .01, .02, .04, .08):
        t = full_target(f, w, l, step, t0)
        if t is not None:
            g = margin(f, w, t, l, climb_time(f, w, t, step))
            if g > 0 and (best is None or g > best[0]): best = (g, t, step)
    if best is None or phi_star(f, w, "cash_first", 1) is None: return None
    return sum(len(runs(f, x, w, policy="sell_ahead", target=best[1], step=best[2])) for x in (.05, .1, .2, .4, .6, .8, .9, .97, .99))

if __name__ == "__main__":
    A = [(mu, nm, K, D, w) for mu in (.0032, .004) for nm, K, D in CAPS[:2] for w in W]
    with ProcessPoolExecutor(6) as ex: R = list(ex.map(job, A)); Q = [x for x in ex.map(random_job, range(4000), chunksize=10) if x is not None]
    json.dump(dict(cells=R, random_checked=len(Q), random_runs=sum(Q)), open(ROOT / "results" / "sell_ahead.json", "w"), indent=0)
    for r in R: print({k: (round(float(v), 4) if isinstance(v, float) else v) for k, v in r.items()})
    print("cells where the franchise condition holds:", sum(r["margin"] > 0 for r in R), "| runs there:", sum(r["margin"] > 0 and r["phi"] is not None for r in R))
    print("random funds that meet both conditions and can be run under cash first:", len(Q), "| runs found:", sum(Q))
    assert sum(Q) == 0
