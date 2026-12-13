"""How long each interval fund can pay full offers once subscriptions stop. Rules A in INFLOW.md (written first). Writes results/runway.json and data/runway.csv."""
import csv, json, statistics as st
from datetime import date
import numpy as np
from funds import ROOT, debt, liquid, panel, read

END = 40
def quarters(nav, L, T, X, D, k, rm, n=0.0, use=(1, 1, 1), end=END):
    """Quarters until assets without a market price must be sold. use: repayments, priced securities, borrowing up to 300% asset coverage."""
    lim = max(.5, D / nav)                     # borrowing limit: half of net assets, or the starting ratio if that is higher
    for q in range(end):
        nav += n * nav; L += n * nav / (1 + n) if n else 0.0
        if use[0]: r = rm * (T + X); T -= rm * T; X -= rm * X; L += r
        pay = k * nav; nav -= pay; need = pay + max(D - lim * nav, 0); D = min(D, lim * nav); room = max(lim * nav - D, 0) if use[2] else 0.0
        have = L + (T if use[1] else 0) + room
        if have < need: return q + max(have, 0) / need
        x = min(L, need); L -= x; need -= x
        if use[1]: x = min(T, need); T -= x; need -= x
        D += need
    return float(end)

SC = dict(cash=((0, 0, 0), 0), repayments=((1, 0, 0), 0), priced=((1, 1, 0), 0), borrowing=((1, 1, 1), 0), priced_inflow=((1, 1, 0), .014), all_inflow=((1, 1, 1), .014))
def funds():
    P, out = panel(), []; last = {r["cik"]: r["last_notice"] for r in read("funds.csv")}
    for f in read("fund_results.csv"):
        if (date(2026, 12, 10) - date.fromisoformat(last[f["cik"]])).days > max(100, float(f["window"]) * 119): continue      # no longer offers repurchases
        r = next(x for x in reversed(P[int(f["cik"])]) if x["period"] == f["period"]); k = float(f["offer"]) / float(f["window"]); T, X = r["level1"] + r["level2"] + r["ust"], r["level3"] + r["nolevel"]; gap = liquid(r) + T + X - debt(r) - r["nav"]; D = debt(r) + max(gap, 0); X += max(-gap, 0); pre = max(.03, r["debt_12m"] / 4 / (T + X)) if r["debt"] > .5 * r["nav"] else None; rm = r["debt_12m"] / 4 / (T + X) if T + X > 0 else 0
        S = sum(r[f"sales{j}"] or 0 for j in (1, 2, 3)); R = sum(r[f"redemption{j}"] or 0 for j in (1, 2, 3))
        out.append(dict(cik=r["cik"], name=r["name"], nav=r["nav"], per_quarter=k, inflow=S / r["nav"], repurchased=R / r["nav"], unpriced=X / r["nav"], debt=D / r["nav"], **{s: round(quarters(r["nav"], liquid(r), T, X, D, k, rm, n, u), 2) for s, (u, n) in SC.items()}, priced_prepay=round(quarters(r["nav"], liquid(r), T, X, D, k, rm if pre is None else pre, 0.0, (1, 1, 0)), 2)))
    return out

if __name__ == "__main__":
    F = funds(); nav = sum(f["nav"] for f in F); R = dict(funds=len(F), nav_bn=round(nav / 1e9, 1))
    with open(ROOT / "data" / "runway.csv", "w", newline="", encoding="utf-8") as h: w = csv.DictWriter(h, F[0].keys(), lineterminator="\n"); w.writeheader(); w.writerows(F)
    def s(G): t = sum(f["nav"] for f in G); return {k: dict(q=[round(float(x), 1) for x in np.percentile([f[k] for f in G], (10, 25, 50, 75, 90))], under4=sum(f[k] < 4 for f in G), under8=sum(f[k] < 8 for f in G), nav_under4=round(sum(f["nav"] for f in G if f[k] < 4) / t, 3), nav_under8=round(sum(f["nav"] for f in G if f[k] < 8) / t, 3)) for k in (*SC, "priced_prepay")}
    R["no_cliffwater"] = s([f for f in F if "liffwater" not in f["name"]]); R["all"] = s(F); H = [f for f in F if f["unpriced"] > .5]; R["mostly_unpriced"] = dict(funds=len(H), nav_bn=round(sum(f["nav"] for f in H) / 1e9, 1), **s(H)); R["inflow_median"] = round(st.median(f["inflow"] for f in F), 4); R["inflow_covers_full_offer"] = sum(f["inflow"] >= f["per_quarter"] for f in F)
    (ROOT / "results" / "runway.json").write_text(json.dumps(R, indent=1), encoding="utf-8")
    for a in ("all", "no_cliffwater", "mostly_unpriced"): print(a); [print("  ", k, v) for k, v in R[a].items()]
    print({k: v for k, v in R.items() if not isinstance(v, dict)})
    for f in sorted(F, key=lambda f: -f["nav"])[:20]: print(f"{f['name'][:40]:40} {f['nav']/1e9:6.1f}bn in={f['inflow']:.3f} out={f['repurchased']:.3f}", *[f"{k}={f[k]:.1f}" for k in SC])
