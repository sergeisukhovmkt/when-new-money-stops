"""The run-proof buffer when repayments and inflows take values seen in filings. Baseline calibration otherwise. Appends to results/reality.json."""
import json
from inflow import omega_n, pars, raw
from model import *
from sec import ROOT

if __name__ == "__main__":
    p = ROOT / "results" / "reality.json"; out = json.loads(p.read_text(encoding="utf-8")); g = []
    for mu in (.0032, .004):
        for m in (.015, .025, .035, .05):
            for n in (0, .01, .014, .02, .035):
                f = Fund(mu=mu, m=m)
                if f.muhat <= 0: w = None                         # excess return does not cover the loss on repayments at overstated marks
                elif n + f.m1 >= f.kappa: w = 0.0                 # repayments and inflows pay for every fill: nothing is sold
                else: w = omega_n(f, n); assert w < 1e-9 or abs(raw(f, n, w)) < 2e-3, (mu, m, n, w, raw(f, n, w))
                g.append(dict(mu=mu, m=m, n=n, buffer=w))
    out["model"] = g; p.write_text(json.dumps(out, indent=1), encoding="utf-8"); f = Fund(); print("cap rate", round(f.kappa, 4), "delta", f.delta, "beta", f.beta)
    for mu in (.0032, .004):
        print(f"mu={mu:.2%}  rows repayments, columns inflow 0, 1, 1.4, 2, 3.5% per quarter")
        for m in (.015, .025, .035, .05): print(f"  {m:.1%}", *[("  none" if r["buffer"] is None else f"{r['buffer']:6.1%}") for r in g if r["mu"] == mu and r["m"] == m])
