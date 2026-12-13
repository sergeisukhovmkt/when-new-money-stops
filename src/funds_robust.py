"""Checks added AFTER the first look at the results (so labelled in DATA.md): outliers, large buffers, capacity-adjusted cash-first path, long spells at the limit."""
import csv, json
from collections import defaultdict
import numpy as np
from funds import ROOT, fl, ols, panel, offers, liquid

if __name__ == "__main__":
    E = [{k: (v if k in ("name", "period") else fl(v)) for k, v in r.items()} for r in csv.DictReader(open(ROOT / "data" / "limit_quarters.csv", encoding="utf-8"))]
    Z = [e for e in E if e["net"] < 0]; R = {}
    def slope(S, x, y="dL"): b, s, i = map(float, ols(np.array([x(e) for e in S]), np.array([e[y] for e in S]), [e["cik"] for e in S])); return dict(n=len(S), funds=len({e["cik"] for e in S}), slope=round(b, 3), se=round(s, 3), intercept=round(i, 4))
    net = lambda e: e["net"]; cf = lambda e: -min(e["w0"], -e["net"])
    R["all"] = slope(Z, net); T = [e for e in Z if e["net"] > -.25 and abs(e["dL"]) < .25]; R["trimmed"] = slope(T, net)
    B = [e for e in T if e["w0"] >= -e["net"]]; R["buffer covers the outflow"] = slope(B, net); R["trimmed, against cash-first path with limited cash"] = slope(T, cf)
    R["borrowing, trimmed"] = slope([e for e in T if abs(e["dB"]) < .5], net, "dB")
    q = lambda v: [round(float(x), 4) for x in np.percentile(v, (25, 50, 75))]
    R["share of outflow met by the fall in liquid assets, buffer covers the outflow"] = q([-e["dL"] / -e["net"] for e in B if e["net"] < -.01]); R["largest outflows"] = sorted(((round(e["net"], 3), e["name"], e["period"]) for e in Z))[:5]
    P, O = panel(), offers(); key = {(int(e["cik"]), e["period"]): e for e in E}; S = []
    for c, rows in P.items():
        run = []
        for r in rows + [dict(period="end")]:
            if (c, r["period"]) in key: run.append(r)
            else:
                if len(run) >= 4: S.append((run[0]["name"], len(run), key[(c, run[0]["period"])]["w0"], liquid(run[-1]) / run[-1]["nav"], sum(key[(c, x["period"])]["net"] for x in run), run[-1]["nav"] / run[0]["nav"]))
                run = []
    R["spells of 4+ quarters"] = dict(n=len(S), median_length=float(np.median([s[1] for s in S])), start=q([s[2] for s in S]), end=q([s[3] for s in S]), net=q([s[4] for s in S]), outflow_above_buffer=[sum(-s[4] > s[2] for s in S), q([s[2] for s in S if -s[4] > s[2]]), q([s[3] for s in S if -s[4] > s[2]]), q([-s[4] for s in S if -s[4] > s[2]])], at_least_8=sum(s[1] >= 8 for s in S), fell_by_half=sum(s[3] < .5 * s[2] for s in S))
    json.dump(R, open(ROOT / "results" / "funds_robust.json", "w"), indent=1, default=str)
    for k, v in R.items(): print(k, v)
    for s in sorted(S, key=lambda s: -s[1])[:25]: print([s[0][:40], s[1]] + [round(x, 3) for x in s[2:]])
