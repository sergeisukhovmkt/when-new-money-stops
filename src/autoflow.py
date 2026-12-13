"""Automatic and persistent subscriptions (rules A) and the timing of the fall (rules P) in STRENGTHEN.md. Writes results/autoflow.json."""
import json, statistics as st
import numpy as np
from datetime import date
from funds import ROOT, panel
from reality import flows, quarters
from funds import offers
from flowpanel import fit, wild
from funds import offer_in_force
days = lambda a, b: (date.fromisoformat(b) - date.fromisoformat(a)).days

if __name__ == "__main__":
    O = {int(c): o for c, o in offers().items() if o["window"] <= 1}; capof = lambda c, day: offer_in_force(O[c], day) * max(1 / O[c]["window"], 1); P = {(int(r["cik"]), r["period"]): r for v in panel().values() for r in v}; Q = sorted(quarters(), key=lambda q: (q["cik"], q["period"])); out = {}
    for q in Q: r = P[(q["cik"], q["period"])]; q["re"] = flows(r, "reinvestment") / q["nav"]; q["in"] = q["S"] * q["red"]
    s = lambda G, k: dict(n=len(G), funds=len({q["cik"] for q in G}), q=[round(float(v), 5) for v in np.percentile([q[k] for q in G], (10, 25, 50, 75, 90))], dollar=round(sum(q[k] * q["nav"] for q in G) / sum(q["nav"] for q in G), 5))
    L = [q for q in Q if q["limit"]]; out["reinvest_all"], out["reinvest_at_cap"], out["sales_at_cap"] = s(Q, "re"), s(L, "re"), s(L, "in")
    W, w, prev = [], [], None                                                                    # unbroken spells at the cap
    for q in Q:
        near = prev and prev["cik"] == q["cik"] and days(prev["period"], q["period"]) <= 100
        if q["limit"] and near and prev["limit"]: w.append(q)
        else: W.append(w); w = [q] if q["limit"] else []
        prev = q
    W = [w for w in W + [w] if len(w) >= 4]; lo = [min(q["in"] + q["re"] for q in w) for w in W]; lr = [min(q["re"] for q in w) for w in W]
    out["spell_minimum"] = dict(spells=len(W), total=[round(float(v), 5) for v in np.percentile(lo, (10, 25, 50, 75, 90))], reinvest=[round(float(v), 5) for v in np.percentile(lr, (10, 25, 50, 75, 90))], **{f"below_{k}": sum(x < t for x in lo) for k, t in (("0.6", .0056), ("1.2", .0123))})
    D = []
    for a, b in zip(Q, Q[1:]):
        if a["cik"] != b["cik"] or not 80 <= days(a["period"], b["period"]) <= 100 or a["nav"] < 25e6: continue
        y, m = int(b["period"][:4]), int(b["period"][5:7]); D.append((b["re"], float(a["limit"]), a["re"], a["cik"], y * 4 + (m - 1) // 3, b["in"], a["in"], a["red"], np.log(a["nav"]), min(a["red"] / capof(a["cik"], a["period"]), 1.5) if a["cik"] in O else np.nan))
    Z = np.array(D); cap = np.percentile(Z[:, 5], 99); Z[:, 5] = np.minimum(Z[:, 5], cap); Z[:, 6] = np.minimum(Z[:, 6], cap)
    def est(y, X, K=Z): b, se, _ = fit(K[:, y], K[:, X], K[:, 3], K[:, 4]); return dict(n=len(K), coef=[[round(float(v), 5) for v in (bb, bb - 1.98 * s, bb + 1.98 * s)] for bb, s in zip(b, se)])
    out["reinvest_after_cap"] = est(0, [1, 2]); out["inflow_after_cap_and_requests"] = est(5, [1, 6, 7]); out["inflow_on_repurchases_only"] = est(5, [7, 6])
    U = Z[~np.isnan(Z[:, 9])]; out["inflow_after_cap_and_used_share"] = est(5, [1, 6, 9], U); out["used_share_only"] = est(5, [9, 6], U); b9 = U[(U[:, 9] >= .7)]; out["inflow_after_cap, used 70% or more"] = est(5, [1, 6], b9)
    near = Z[(Z[:, 7] >= .035)]; out["inflow_after_cap, repurchases 3.5% of NAV or more"] = est(5, [1, 6], near)
    # first quarter at the cap after at least two quarters below it
    ev, by = {}, {}
    for q in Q: by.setdefault(q["cik"], []).append(q)
    for c, v in by.items():
        for i in range(2, len(v)):
            if v[i]["limit"] and not v[i - 1]["limit"] and not v[i - 2]["limit"] and days(v[i - 2]["period"], v[i]["period"]) < 200: ev[c] = i; break
    T = [-3, -2, 0, 1, 2, 3, 4]; R = []
    for c, v in by.items():
        for i, q in enumerate(v):
            if q["nav"] < 25e6: continue
            k = i - ev[c] if c in ev else None
            if k is not None and (k < -3 or k > 4): continue
            y, m = int(q["period"][:4]), int(q["period"][5:7]); R.append([min(q["in"], cap)] + [float(k == t) for t in T] + [c, y * 4 + (m - 1) // 3])
    E = np.array(R, float); b, se, _ = fit(E[:, 0], E[:, 1:8], E[:, 8], E[:, 9]); out["events"] = dict(events=len(ev), n=len(E), **{f"t{t:+d}": [round(float(x), 4) for x in (bb, bb - 1.98 * s, bb + 1.98 * s)] for t, bb, s in zip(T, b, se)}, seen={f"t{t:+d}": int(E[:, 1 + j].sum()) for j, t in enumerate(T)})
    (ROOT / "results" / "autoflow.json").write_text(json.dumps(out, indent=1), encoding="utf-8"); [print(k, v) for k, v in out.items()]
