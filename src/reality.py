"""How interval funds paid for repurchases: sources of cash per quarter from adjacent N-PORT reports. Rules in REALITY.md. Writes results/reality.json."""
import csv, json, statistics as st
from datetime import date
from funds import ROOT, debt, liquid, panel

flows = lambda r, k: sum(r[f"{k}{j}"] or 0 for j in (1, 2, 3))

def quarters():
    lim = {(int(r["cik"]), r["period"]) for r in csv.DictReader(open(ROOT / "data" / "limit_quarters.csv", encoding="utf-8"))}; out = []
    for c, v in panel().items():
        for a, b in zip(v, v[1:]):
            if not 80 <= (date.fromisoformat(b["period"]) - date.fromisoformat(a["period"])).days <= 100 or min(a["nav"], b["nav"]) <= 0: continue
            R = flows(b, "redemption")
            if R <= 0: continue
            S, dB, dL = flows(b, "sales"), debt(b) - debt(a), liquid(b) - liquid(a)
            out.append(dict(cik=c, name=b["name"], period=b["period"], limit=(c, b["period"]) in lim, nav=a["nav"], red=R / a["nav"], S=S / R, dB=dB / R, use=-dL / R, rest=1 - S / R - dB / R + dL / R, debt0=debt(a) / a["nav"], w0=liquid(a) / a["nav"]))
    return out

def summary(Q):
    m = lambda k, f=st.median: round(f([q[k] for q in Q]), 3); share = lambda g: round(sum(map(g, Q)) / len(Q), 3); tot = sum(q["red"] * q["nav"] for q in Q)
    w = lambda k: round(sum(q[k] * q["red"] * q["nav"] for q in Q) / tot, 3)
    return dict(n=len(Q), funds=len({q["cik"] for q in Q}), repurchases_bn=round(tot / 1e9, 2), median={k: m(k) for k in ("red", "S", "dB", "use", "rest", "debt0", "w0")}, dollar_weighted={k: w(k) for k in ("S", "dB", "use", "rest")},
                inflow_covers_all=share(lambda q: q["S"] >= 1), inflow_over_20=share(lambda q: q["S"] > .2), has_debt=share(lambda q: q["debt0"] > .005), debt_rose_over_20=share(lambda q: q["dB"] > .2), debt_fell_over_20=share(lambda q: q["dB"] < -.2), cash_over_20=share(lambda q: q["use"] > .2), portfolio_over_20=share(lambda q: q["rest"] > .2))

def waves(Q):
    """Quarters at the limit by position in an unbroken run of such quarters (7 stands for 7 and later)."""
    pos, k, prev = {}, 0, None
    for q in sorted(Q, key=lambda q: (q["cik"], q["period"])):
        near = prev and prev["cik"] == q["cik"] and prev["limit"] and (date.fromisoformat(q["period"]) - date.fromisoformat(prev["period"])).days <= 100
        if q["limit"]: k = k + 1 if near else 1; pos.setdefault(min(k, 7), []).append(q)
        prev = q
    return {i: dict(n=len(v), inflow=round(st.median(q["S"] * q["red"] for q in v), 4), repurchased=round(st.median(q["red"] for q in v), 4), cash=round(st.median(q["w0"] for q in v), 4)) for i, v in sorted(pos.items())}

def spells(Q, least=4):
    """Subscriptions in the first and last quarter of unbroken runs of at least four quarters at the limit."""
    W, w, prev = [], [], None
    for q in sorted(Q, key=lambda q: (q["cik"], q["period"])):
        near = prev and prev["cik"] == q["cik"] and (date.fromisoformat(q["period"]) - date.fromisoformat(prev["period"])).days <= 100
        if q["limit"] and near and prev["limit"]: w.append(q)
        else: W.append(w); w = [q] if q["limit"] else []
        prev = q
    W = [w for w in W + [w] if len(w) >= least]; i = lambda q: q["S"] * q["red"]
    return dict(n=len(W), fell=sum(i(w[-1]) < i(w[0]) for w in W), first=round(st.median(i(w[0]) for w in W), 4), last=round(st.median(i(w[-1]) for w in W), 4), last_below_1=sum(i(w[-1]) < .01 for w in W))

def statements():
    """Cash flow statements that agree with N-PORT, at the limit at least half of the period, without overlapping periods."""
    f = lambda x: float(x) if x else 0.0; day = date.fromisoformat
    lim = [(r["cik"], day(r["period"])) for r in csv.DictReader(open(ROOT / "data" / "limit_quarters.csv", encoding="utf-8"))]; keep, last = [], {}
    for r in sorted(csv.DictReader(open(ROOT / "data" / "cashflows.csv", encoding="utf-8")), key=lambda r: (r["cik"], r["end"]), reverse=True):
        e, n = day(r["end"]), int(r["quarters"])
        if r["ok"] != "1" or sum(c == r["cik"] and 0 <= (e - d).days < n * 91 for c, d in lim) < n / 2: continue
        if r["cik"] in last and (last[r["cik"]][0] - e).days < last[r["cik"]][1] * 88: continue
        keep.append(r); last[r["cik"]] = (e, n)
    gap = [f(r["red"]) + f(r["dist"]) - f(r["sold"]) for r in keep]; short = [r for r, g in zip(keep, gap) if g > 0]
    return dict(periods=len(keep), funds=len({r["cik"] for r in keep}), purchases_cover_repurchases=sum(f(r["buy"]) >= f(r["red"]) for r in keep), short_of_inflow=len(short), short_but_buying=sum(f(r["buy"]) > .2 * f(r["red"]) for r in short),
                drew_and_repaid=sum(f(r["draw"]) > 0 and f(r["repay"]) > 0 for r in keep), total_bn={k: round(sum(f(r[k]) for r in keep) / 1e9, 1) for k in ("red", "sold", "dist", "buy", "sell", "draw", "repay")})

if __name__ == "__main__":
    Q = quarters(); L = [q for q in Q if q["limit"]]; out = dict(all=summary(Q), other=summary([q for q in Q if not q["limit"]]), limit=summary(L), limit_net_out=summary([q for q in L if q["S"] < 1]), limit_low_inflow=summary([q for q in L if q["S"] < .5]), limit_no_cliffwater=summary([q for q in L if "liffwater" not in q["name"]]), by_position=waves(Q), spells=spells(Q), statements=statements())
    (ROOT / "results" / "reality.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k, v in out.items(): print(k, json.dumps(v))
    by = {}
    for q in L: by.setdefault(q["name"], []).append(q)
    print()
    for n, v in sorted(by.items(), key=lambda x: -sum(q["red"] * q["nav"] for q in x[1]))[:22]: t = sum(q["red"] * q["nav"] for q in v); print(f"{n[:44]:44} {len(v):2} {t/1e6:8.0f}m", *[f"{k}={sum(q[k]*q['red']*q['nav'] for q in v)/t:6.2f}" for k in ("S", "dB", "use", "rest")])
