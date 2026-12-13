"""Produces every number, table and figure of the paper: results/*.json, paper/tables/*.tex, paper/figures/*.pdf"""
import json, sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from discrete import *
from model import *

ROOT = Path(__file__).resolve().parent.parent
RES, TAB, FIG = ROOT / "results", ROOT / "paper" / "tables", ROOT / "paper" / "figures"
for d in (RES, TAB, FIG): d.mkdir(parents=True, exist_ok=True)
WP = (0, .02, .05, .10, .15, .20, .25, .30, .40, .50)
WT = (0, .02, .05, .10, .20, .30)

def job_phi(a): mu, K, D, pol, w = a; return phi_star(Fund(mu=mu, cap=K, window=D), w, pol, 8)
def job_tip(a): mu, K, D, pol, w = a; return tipping(Fund(mu=mu, cap=K, window=D), w, pol)

def compute():
    mus = (.0032, .004); pols = ("cash_first", "slice", "reserve")
    A = [(mu, K, D, p, w) for mu in mus for _, K, D in CAPS[:2] for p in pols for w in WP]
    B = [(mu, K, D, p, w) for mu in mus for _, K, D in CAPS for p in pols for w in WT]
    with ProcessPoolExecutor(6) as ex:
        phi = list(ex.map(job_phi, A)); tip = list(ex.map(job_tip, B))
    json.dump([[*a, r] for a, r in zip(A, phi)], open(RES / "phi_star.json", "w"), indent=0)
    json.dump([[*a, r] for a, r in zip(B, tip)], open(RES / "tipping.json", "w"), indent=0)
    disc = [[mu, kap, [omega_discrete(Fund(mu=mu, cap=kap * D, window=D)) for D in (1, 1/3, 1/13)], omega_C(Fund(mu=mu, cap=kap))]
            for mu in mus for kap in (.045, .05, .06, .15)]
    json.dump(disc, open(RES / "discrete_buffer.json", "w"), indent=0)

pc = lambda x, n=1: "--" if x is None else f"{100*x:.{n}f}"
def tables():
    L = []
    for mu in (.0032, .004, .006):
        for d in (0, .01, .03, .05):
            row = [f"{mu*100:.2f}", f"{d*100:.0f}", pc(Fund(mu=mu, delta=d).floor, 2)]
            for _, K, D in CAPS:
                f = Fund(cap=K, window=D, mu=mu, delta=d)
                row += [f"{T_star(f):.1f}", pc(omega_C(f))]
            L.append(" & ".join(row) + r" \\")
        if mu < .006: L.append(r"\addlinespace")
    (TAB / "buffer.tex").write_text("\n".join(L))
    disc = json.load(open(RES / "discrete_buffer.json"))
    (TAB / "discrete.tex").write_text("\n".join(" & ".join([f"{m*100:.2f}", pc(k), *[pc(x) for x in v], pc(c)]) + r" \\" for m, k, v, c in disc))
    phi = {tuple(r[:5]): r[5] for r in json.load(open(RES / "phi_star.json"))}
    names = {"cash_first": "cash first", "slice": "pro rata slice", "reserve": "reserve"}
    L = []
    for mu in (.0032, .004):
        for nm, K, D in CAPS[:2]:
            for p in names:
                v = [phi[(mu, K, D, p, w)] for w in WP]
                L.append(f"{mu*100:.2f} & {nm.replace('%', chr(92)+'%')} & {names[p]} & " + " & ".join("none" if x is None else f"{x:.2f}" for x in v) + r" \\")
            L.append(r"\addlinespace")
    (TAB / "policies.tex").write_text("\n".join(L[:-1]))
    tip = {tuple(r[:5]): r[5] for r in json.load(open(RES / "tipping.json"))}
    L = []
    for mu in (.0032, .004):
        for nm, K, D in CAPS:
            for p in ("cash_first", "slice", "reserve"):
                L.append(f"{mu*100:.2f} & {nm.replace('%', chr(92)+'%')} & {names[p]} & " + " & ".join("none" if tip[(mu, K, D, p, w)] is None else pc(tip[(mu, K, D, p, w)]) for w in WT) + r" \\")
            L.append(r"\addlinespace")
    (TAB / "tipping.tex").write_text("\n".join(L[:-1]))

def ahead_table():
    R = {(r["mu"], r["cap"], r["w"]): r for r in json.load(open(RES / "sell_ahead.json"))["cells"]}; L = []
    for mu in (.0032, .004):
        for nm, _, _ in CAPS[:2]:
            for lab, a, b in (("cash first", "phi_cash", "tip_cash"), ("sell ahead", "phi", "tip")):
                c = [R[(mu, nm, w)] for w in (0, .05, .10, .20)]
                L.append(" & ".join([f"{mu*100:.2f}", nm.replace("%", chr(92) + "%"), lab, *["none" if x[a] is None else f"{x[a]:.2f}" for x in c], *[pc(x[b]) for x in c]]) + r" \\")
            L.append(r"\addlinespace")
    (TAB / "ahead.tex").write_text("\n".join(L[:-1]))

def numbers():
    f, g = Fund(), Fund(mu=.004); tip = {tuple(r[:5]): r[5] for r in json.load(open(RES / "tipping.json"))}
    M = {"floorA": pc(f.floor, 2), "floorB": pc(g.floor, 2), "TstarA": f"{T_star(f):.1f}", "TstarB": f"{T_star(g):.1f}", "omA": pc(omega_C(f)), "omB": pc(omega_C(g)),
         "Tfive": f"{survival_time(f, .05):.1f}", "etaA": f"{f.eta:.3f}", "sA": pc(f.s, 2), "muhatA": pc(f.muhat, 2), "lossZero": pc(1 - line_value(f, 0)), "lossFive": pc(1 - line_value(f, .05)),
         "ceilFive": pc(f.eta * .05, 1), "carryA": pc(f.mu * omega_C(f), 2), "monthTwo": pc(omega_C(Fund(cap=.02, window=1/3))), "monthFive": pc(omega_C(Fund(cap=.05, window=1/3))),
         "monthFiveT": f"{T_star(Fund(cap=.05, window=1/3)):.1f}", "omAdisc": pc(omega_discrete(f)), "omBdisc": pc(omega_discrete(g)), "omHonest": pc(omega_C(Fund(delta=.01))),
         "tipZero": pc(tip[(.0032, .05, 1.0, "cash_first", 0)]), "tipFive": pc(tip[(.0032, .05, 1.0, "cash_first", .05)]), "tipTwenty": pc(tip[(.0032, .05, 1.0, "cash_first", .2)]),
         "thumbA": f"{f.eta / f.muhat * (1 - f.floor / f.kappa):.1f}"}
    import inflow, math
    from check_review import time_to_drift
    M["driftForty"] = f"{time_to_drift(f, .4, omega_C(f), -math.log(1 - f.lam)):.1f}"
    from check_ahead import smallest_start
    ah = json.load(open(RES / "sell_ahead.json")); M["startA"] = pc(smallest_start(f, -math.log(1 - f.lam)))
    M["aheadTipZero"] = pc(next(r["tip"] for r in ah["cells"] if (r["mu"], r["cap"], r["w"]) == (.0032, CAPS[0][0], 0))); M["aheadChecked"] = str(ah["random_checked"])
    for nm, n in (("half", .005), ("one", .01)): M["inflow" + nm] = pc(inflow.omega_n(f, n))
    (TAB / "numbers.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in M.items()))

def sample_total(first, last):
    """Net assets (bn) and number of funds: latest N-PORT report of each fund between two months, no size limit."""
    import csv
    last_nav = {}
    for r in sorted(csv.DictReader(open(ROOT / "data" / "nport.csv", encoding="utf-8")), key=lambda r: r["period"]):
        if first <= r["period"][:7] <= last and r["nav"]: last_nav[r["cik"]] = float(r["nav"])
    return f"{sum(last_nav.values())/1e9:.0f}", len(last_nav)

def funds_tables():
    """Tables and numbers of the data section; needs results/funds.json and results/funds_robust.json."""
    R, B = json.load(open(RES / "funds.json")), json.load(open(RES / "funds_robust.json")); p1 = lambda v: " & ".join(pc(x) for x in v); bs = chr(92)
    rows = [("Cash and short-term investments, " + bs + "% of NAV", p1(R["omega"])), ("\\quad plus Treasuries and Level 1 assets", p1(R["broad"])), ("Time the buffer lasts at the cap, quarters", " & ".join(f"{x:.1f}" for x in R["lasts"])),
            ("Borrowing, " + bs + "% of NAV", p1(R["borrowed"])), ("Excess return $\\mu$, " + bs + "% per quarter", " & ".join(f"${100*x:.2f}$" for x in R["mu"]["mean"])), ("\\quad its standard error", " & ".join(f"{100*x:.2f}" for x in R["mu"]["se"]))]
    (TAB / "funds.tex").write_text("\n".join(f"{a} & {b} " + bs * 2 for a, b in rows))
    L = []
    for k, (safe, zero, med) in R["safe"].items(): _, mu, _, d = k.split(); L.append(f"{mu[:-1]} & {d[:-1]} & {pc(med)} & {zero} & {safe - zero} & {R['funds'] - safe} " + bs * 2)
    (TAB / "funds_safe.tex").write_text("\n".join(L))
    l, m, s = R["limit"], R["mu"]["delta 3%"], B["spells of 4+ quarters"]; t = B["trimmed, against cash-first path with limited cash"]; h = B["share of outflow met by the fall in liquid assets, buffer covers the outflow"]; o = s["outflow_above_buffer"]
    M = {"dN": R["funds"], "dNav": f"{R['nav']/1e9:.0f}", "dOm": pc(R["omega"][2]), "dLast": f"{R['lasts'][2]:.1f}", "dBelow": R["below_one_offer"], "dFive": R["offers"]["5.0% every 1.00q"], "dMu": f"{100*R['mu']['mean'][2]:.2f}", "dMuN": R["mu"]["funds"], "dSe": f"{100*R['mu']['se'][2]:.2f}",
         "dSeBig": R["se_above_8bp"], "dEven": f"{100*R['even']['3%']:.2f}", "dAbove": m["above"], "dUnder": m["below"], "dUnknown": m["unknown"], "dDecisive": max(a - b for a, b, _ in R["safe"].values()), "dQ": f"{l['quarters']:,}", "dQF": l["all_funds"], "dLim": l["at_limit"], "dLimF": l["funds"], "dOut": l["net_outflow"], "dOutF": l["net_outflow_funds"],
         "dSl": f"{l['slope_dL'][0]:.2f}", "dSlSe": f"{l['slope_dL'][1]:.2f}", "dCf": f"{t['slope']:.2f}", "dCfSe": f"{t['se']:.2f}", "dShare": f"{100*h[1]:.0f}", "dShareA": f"{100*h[0]:.0f}", "dShareB": f"{100*h[2]:.0f}",
         "dSp": s["n"], "dSpEight": s["at_least_8"], "dSpO": o[0], "dSpStart": pc(o[1][1]), "dSpEnd": pc(o[2][1]), "dSpNet": f"{100*o[3][1]:.0f}", "dWa": pc(l["w0"][2]), "dWb": pc(l["w1"][2])}
    Q = json.load(open(ROOT / "results" / "requests_panel.json")); C = json.load(open(ROOT / "results" / "requests_check.json")); ci = lambda e, c="omega": [f"{v:.1f}" for v in e["coef"][c]]; a, b, v = ci(Q["main"]), ci(Q["omega below 20%"]), Q["waves"]; mi = Q["mild waves (requests up to 160% of the offer)"]
    M |= {"rqRows": C["rows"], "rqNum": C["numbers"], "rqCmp": C["redemptions_compared"], "rqDiff": len(C["redemptions_differ"]), "rqOver": Q["oversubscribed"], "rqPairs": Q["pairs"], "rqFunds": Q["main"]["funds"], "rqMed": f"{Q['x'][2]:.1f}", "rqNext": f"{Q['next_over_this'][2]:.2f}", "rqA": a[0], "rqAse": a[1], "rqAl": a[2], "rqAh": a[3],
          "rqB": b[0], "rqBl": b[2], "rqBh": b[3], "rqBn": Q["omega below 20%"]["pairs"], "rqHigh": Q["pairs"] - Q["omega below 20%"]["pairs"], "rqHighEnd": Q["by buffer"]["20%-100%"]["fell_below_offer"], "rqW": v["n"], "rqWa": v["above"][0], "rqWan": v["above"][1], "rqWb": v["below"][0], "rqWbn": v["below"][1], "rqMl": mi["low"][0], "rqMln": mi["low"][1], "rqMh": mi["high"][0], "rqMhn": mi["high"][1]}
    lab = ["below 2", "2 to 5", "5 to 10", "10 to 20", "20 and above"]; (TAB / "requests.tex").write_text("\n".join(f"{l} & {r['pairs']} & {r['funds']} & {r['next_over_this']:.2f} & {r['fell_below_offer']}" + bs * 2 for l, r in zip(lab, Q["by buffer"].values())))
    (M["dEndA"], M["dEndAn"]), (M["dEndB"], M["dEndBn"]) = sample_total("2024-11", "2025-01"), sample_total("2025-11", "2026-01")  # the window used by ICI
    (TAB / "funds_numbers.tex").write_text("\n".join(f"{bs}newcommand{{{bs}{k}}}{{{v}}}" for k, v in M.items())); print(M)

def figures():
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
    col = ["#1b3a5c", "#b5472f", "#5b7f4e", "#8a6d3b"]
    f = Fund(); t = np.linspace(0, 40, 801)
    def path(w, pol):
        c, a, dt = w, 1 - w, t[1]; P = []
        for _ in t:
            P.append(a + c)
            if c > 0 and pol == "cash_first": c, a = c - f.k * a * dt, a + f.b * a * dt; c = max(c, 0)
            else: a -= f.s * a * dt
        return np.array(P)
    fig, ax = plt.subplots(1, 2, figsize=(6.6, 2.7))
    for w, c in zip((0, .05, .15, omega_C(f)), col): ax[0].plot(t, 100 * path(w, "cash_first"), color=c, label=f"{100*w:.0f}%" if w < .2 else f"{100*w:.1f}% (run-proof)")
    ax[0].set(xlabel="quarters since requests exceed the cap", ylabel="exit price (start = 100)", title="Cash first"); ax[0].set_ylim(90, 103.5); ax[0].legend(frameon=False, title="buffer", fontsize=7.5, title_fontsize=7.5, loc="lower left", ncol=2)
    k = np.linspace(.03, .10, 400)
    for d, c in zip((0, .01, .03, .05), col): ax[1].plot(100 * k, [100 * omega_C(Fund(cap=x, delta=d)) for x in k], color=c, label=f"$\\delta$ = {100*d:.0f}%")
    ax[1].axhline(5, color="grey", lw=.8, ls=":"); ax[1].text(8.6, 7, "5% buffer", fontsize=8, color="grey")
    ax[1].set(xlabel="cap, % of shares per quarter", ylabel="run-proof buffer, % of NAV", ylim=(0, 100), title="Cap against cash"); ax[1].legend(frameon=False, fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / "paths_frontier.pdf", metadata={"CreationDate": None})
    if (FIG.parent.parent / "docs").is_dir(): fig.savefig(FIG.parent.parent / "docs" / "figure1.png", dpi=200)   # picture for the README
    plt.close(fig)
    phi = {tuple(r[:5]): r[5] for r in json.load(open(RES / "phi_star.json"))}
    fig, ax = plt.subplots(1, 2, figsize=(6.6, 2.6), sharey=True)
    for x, (nm, K, D) in zip(ax, CAPS[:2]):
        for p, c, l in zip(("cash_first", "slice", "reserve"), col, ("cash first", "pro rata slice", "reserve")):
            v = [phi[(.0032, K, D, p, w)] for w in WP]; x.plot([100*w for w in WP], [1.0 if y is None else y for y in v], "o-", ms=3, color=c, label=l)
        x.set(title=nm.replace("qtr", "quarter").replace("mo", "month"), xlabel="buffer, % of NAV", ylim=(.4, 1.03))
    ax[0].set_ylabel("smallest attentive share\nthat can run the fund"); fig.legend(*ax[0].get_legend_handles_labels(), frameon=False, fontsize=8, loc="lower center", ncol=3)
    fig.tight_layout(rect=(0, .08, 1, 1)); fig.savefig(FIG / "policies.pdf", metadata={"CreationDate": None}); plt.close(fig)

def inflow_tables():
    """Numbers and tables on subscriptions: reality.json, flowpanel.json, runway.json, newcomers.json."""
    ld = lambda n: json.load(open(RES / n)); R, F, W, N = ld("reality.json"), ld("flowpanel.json"), ld("runway.json"), ld("newcomers.json"); bs = chr(92); e = " " + bs * 2; p0 = lambda v: f"{v*100:.0f}"; p1 = lambda v: f"{v*100:.1f}"
    L, X, S, T = R["limit"], R["limit_low_inflow"], R["spells"], R["statements"]; B = T["total_bn"]
    M = dict(sbQ=L["n"], sbF=L["funds"], sbBn=L["repurchases_bn"], sbMed=p0(L["median"]["S"]), sbUsd=p0(L["dollar_weighted"]["S"]), sbUsdNoC=p0(R["limit_no_cliffwater"]["dollar_weighted"]["S"]), sbCash=p0(L["dollar_weighted"]["use"]), sbLowN=X["n"], sbLowF=X["funds"], sbLowRest=p0(X["dollar_weighted"]["rest"]),
             sbSp=S["n"], sbSpFell=S["fell"], sbSpA=p1(S["first"]), sbSpB=p1(S["last"]), sbSpLow=S["last_below_1"], sbSt=T["periods"], sbStF=T["funds"], sbShort=T["short_of_inflow"], sbBuying=T["short_but_buying"], sbRev=T["drew_and_repaid"], sbBuyBn=B["buy"], sbSellBn=B["sell"], sbRedBn=B["red"], sbSoldBn=B["sold"], sbDistBn=B["dist"],
             fpN=F["base"]["n"], fpF=F["base"]["funds"], fpB=p1(-F["base"]["limit"]), fpL=p1(-F["base"]["high"]), fpH=p1(-F["base"]["low"]), fpP=("<0.001" if F["base"]["p_wild"] <= 1 / 2000 + 1e-12 else "=" + str(F["base"]["p_wild"])), fpSlow=p1(-F["no_fast_growers"]["limit"]), fpSlowL=p1(-F["no_fast_growers"]["high"]), fpSlowH=p1(-F["no_fast_growers"]["low"]), fpSlowF=F["no_fast_growers"]["funds"],
             rwN=W["funds"], rwBn=f"{W['nav_bn']:.0f}", rwCash=W["all"]["cash"]["q"][2], rwPr=W["all"]["priced"]["q"][2], rwFour=W["all"]["priced"]["under4"], rwEight=W["all"]["priced"]["under8"], rwFourNav=p0(W["all"]["priced"]["nav_under4"]), rwFourNavNoC=p0(W["no_cliffwater"]["priced"]["nav_under4"]), rwBo=W["all"]["borrowing"]["under4"], rwBoEight=W["all"]["borrowing"]["under8"], rwPre=W["all"]["priced_prepay"]["under4"], rwPreEight=W["all"]["priced_prepay"]["under8"], rwMedIn=p1(W["inflow_median"]), rwCover=W["inflow_covers_full_offer"],
             ncPaths=f"{N['paths']:,}", ncFunds=N["funds"], ncA=f"{N['critical_inflow']['0.32%']*100:.1f}", ncB=f"{N['critical_inflow']['0.40%']*100:.1f}", sbLong=p1(R["by_position"]["7"]["inflow"]))
    (TAB / "inflow_numbers.tex").write_text("\n".join(f"{bs}newcommand{{{bs}{k}}}{{{v}}}" for k, v in M.items()))
    G = [("All quarters at the cap", L), ("Without Cliffwater funds", R["limit_no_cliffwater"]), ("Subscriptions below 50" + bs + "%", X)]
    (TAB / "sources.tex").write_text("\n".join(" & ".join([n, str(g["n"]), str(g["funds"]), *[p0(g["dollar_weighted"][k]).replace("-", "$-$") for k in ("S", "use", "dB", "rest")], p0(g["median"]["S"])]) + e for n, g in G))
    (TAB / "position.tex").write_text("\n".join(" & ".join([a] + [f(r) for r in R["by_position"].values()]) + e for a, f in (("Fund-quarters", lambda r: str(r["n"])), ("Subscriptions, " + bs + "% of NAV", lambda r: p1(r["inflow"])), ("Repurchases, " + bs + "% of NAV", lambda r: p1(r["repurchased"])), ("Liquid share, " + bs + "%", lambda r: p1(r["cash"])))))
    lab = [("cash", "Cash and short-term investments"), ("repayments", "+ contractual repayments"), ("priced", "+ sale of Level 1 and 2 assets"), ("borrowing", "+ borrowing to the legal limit"), (None, None), ("priced_prepay", "Third line with faster repayments"), ("priced_inflow", "Third line with subscriptions of 1.4" + bs + "%")]; q = lambda x: "40+" if x >= 40 else f"{x:.1f}"
    (TAB / "runway.tex").write_text("\n".join(bs + "midrule" if k is None else " & ".join([n, *[q(x) for x in W["all"][k]["q"][1:4]], str(W["all"][k]["under4"]), str(W["all"][k]["under8"]), p0(W["all"][k]["nav_under4"]), p0(W["all"][k]["nav_under8"])]) + e for k, n in lab))
    g = {(r["mu"], r["m"], r["n"]): r["buffer"] for r in R["model"]}; ns = (0, .01, .014, .02)
    (TAB / "inflow_model.tex").write_text("\n".join(" & ".join([f"{m*100:.1f}", *[p1(g[mu, m, n]) for mu in (.0032, .004) for n in ns]]) + e for m in (.015, .025, .035)))

def exposure_tables():
    """Numbers and tables on marks, automatic subscriptions and break-even discounts: marks.json, autoflow.json, discount.json."""
    ld = lambda n: json.load(open(RES / n)); K, A, D = ld("marks.json"), ld("autoflow.json"), ld("discount.json"); bs = chr(92); e = " " + bs * 2; p = lambda v, k=1: f"{v*100:.{k}f}"; neg = lambda t: t.replace("-", "$-$")
    T, G3, U, O, E = K["level3_vs_level2"], K["level3_vs_level3"], A["inflow_after_cap_and_used_share"]["coef"], A["used_share_only"]["coef"], A["events"]; X, B, C = D["all"], D["behaviour"], D["credit"]; n = X["funds"]; q = lambda k: neg(p(E[k][0]))
    M = dict(mkLoans=T["loans"], mkPairs=T["pairs"], mkMgr=T["managers"], mkMean=p(T["mean"][0], 2), mkLo=p(T["mean"][1], 2), mkHi=p(T["mean"][2], 2), mkBad=p(K["level3_vs_level2 below 90"]["mean"][0]), mkBadLo=p(K["level3_vs_level2 below 90"]["mean"][1]), mkBadHi=p(K["level3_vs_level2 below 90"]["mean"][2]), mkGood=neg(p(K["level3_vs_level2 98 and above"]["mean"][0])), mkGapLoans=G3["loans"], mkGapBad=p(K["level3_vs_level3 below 90"]["mean"]), mkGapGood=p(K["level3_vs_level3 98 and above"]["mean"]),
             mkDefN=K["default-4"]["loans"], mkDefA=f"{K['default-4']['median_before']:.0f}", mkDefB=f"{K['default-4']['median_at']:.0f}",
             afCap=neg(p(U[0][0], 2)), afCapL=neg(p(U[0][1])), afCapH=p(U[0][2]), afUse=p(-O[0][0] / 10, 2), afUseL=p(-O[0][2] / 10, 2), afUseH=p(-O[0][1] / 10, 2), afEv=E["events"], afPre=q("t-2"), afPost=q("t+1"), afRe=p(A["reinvest_at_cap"]["q"][2], 2), afMin=p(A["spell_minimum"]["total"][2]), afMinLow=A["spell_minimum"]["below_1.2"],
             dcN=n, dcExp=X["exposed"][0], dcExpNav=p(X["exposed"][1], 0), dcSure=X["exposed_surely"][0], dcSafe=X["safe_surely"][0], dcSafeNav=p(X["safe_surely"][1], 0), dcUnclear=X["unclear"][0], dcMed=p(X["q"][2], 0), dcRE=D["real estate"]["funds"], dcREExp=D["real estate"]["exposed"][0], dcRESure=D["real estate"]["exposed_surely"][0], dcCr=C["funds"], dcCrExp=C["exposed"][0], dcCrSure=C["exposed_surely"][0], dcNeg=D["no_excess_return"]["funds"], dcNegRE=D["no_excess_return"]["real_estate"], dcBase=p(D["baseline_discount"]),
             dcBehE=p(B["all"]["at_cap"][0], 0), dcBehO=p(B["all"]["at_cap"][1], 0), dcBehP=f"{B['all']['p']:.2f}", dcBehCE=p(B["credit"]["at_cap"][0], 0), dcBehCO=p(B["credit"]["at_cap"][1], 0), dcREfive=D["real_estate_at"]["0.05"][0], dcREten=D["real_estate_at"]["0.10"][0], dcREtenSure=D["real_estate_at"]["0.10"][1], dcREcap=p(D["at_cap_by_kind"]["real estate"], 0), dcCrcap=p(D["at_cap_by_kind"]["credit"], 0), dcBufLow=p(D["buffer_at_discount"]["0.08"][0], 0), dcBufF=p(D["buffer_at_discount"]["0.15"][0], 0))
    Y, Z, N = D["credit_at"], D["buffer_at_discount"], ld("next_offer.json"); own = lambda d: Y[d]["exposed"] - Y[d]["no_return"]
    fb = D["floor_below_shock"]; M.update(fbCr=fb["credit"][1], fbCrN=fb["credit"][0], fbRE=fb["real estate"][1], fbREN=fb["real estate"][0])
    M.update(cdNeg=D["credit_no_return"], cdTwo=Y["0.02"]["exposed"], cdTwoOwn=own("0.02"), cdFiveOwn=own("0.05"), cdElevenOwn=own("0.11"), cdTwenty=Y["0.20"]["exposed"], cdTwentyOwn=own("0.20"), cdNavFifteen=p(Y["0.15"]["nav"], 0), cdNavTwenty=p(Y["0.20"]["nav"], 0), cdBigShare=p(D["largest_credit"]["share"], 0), cdBigD=p(D["largest_credit"]["D"], 0), cdBreakA=p(D["baseline_break_even"][0]), cdBreakB=p(D["baseline_break_even"][1]),
             noN=N["offers"], noF=N["funds"], noSame=N["same"], noUp=N["larger"], noDown=N["smaller"])
    import csv; S = {r["seller"].split()[0]: r for r in csv.DictReader(open(RES.parent / "data" / "loan_sales.csv", encoding="utf-8"))}; cost = lambda k: float(S[k]["nav_loss_per_share"]) * float(S[k]["shares_m"]) / float(S[k]["assets_musd"])
    M.update(lsOwl=S["Blue"]["price_pct"], lsNew=S["New"]["price_pct"], lsTcp=S["BlackRock"]["price_pct"], lsNewAll=p(cost("New"), 0), lsTcpAll=p(cost("BlackRock"), 0))
    (TAB / "credit_discount.tex").write_text("\n".join(" & ".join([p(float(d), 0), str(v["exposed"]), str(v["exposed"] - v["no_return"]), str(v["surely"]), p(v["nav"], 0), *([p(Z[d][0], 0), p(Z[d][1], 0)] if d in Z else ["--", "--"])]) + e for d, v in Y.items()))
    (TAB / "exposure_numbers.tex").write_text("\n".join(f"{bs}newcommand{{{bs}{k}}}{{{v}}}" for k, v in M.items()))
    L = [("All loans and bonds", ""), ("Average price 98 and above", " 98 and above"), ("Average price 90 to 98", " 90 to 98"), ("Average price below 90", " below 90")]
    (TAB / "marks.tex").write_text("\n".join(" & ".join([lab, str(r["pairs"]), neg(p(r["mean"][0], 2)), neg(f"{p(r['mean'][1], 2)} to {p(r['mean'][2], 2)}"), p(r["above_3"], 0), str(g["pairs"]), p(g["mean"], 2), p(g["above_3"], 0)]) + e for lab, k in L for r, g in [(K["level3_vs_level2" + k], K["level3_vs_level3" + k])]))
    R = [("Credit", "credit"), ("Private equity and other", "private equity and other"), ("Infrastructure and real assets", "infrastructure and real assets"), ("Real estate", "real estate"), (None, None), ("All", "all")]
    (TAB / "exposure.tex").write_text("\n".join(bs + "midrule" if k is None else " & ".join([lab, str(D[k]["funds"]), p(D["market"][k], 0) if k in D["market"] else "", *[p(v, 0) for v in D[k]["q"][1:4]], str(D[k]["exposed_surely"][0]), str(D[k]["unclear"][0]), str(D[k]["safe_surely"][0]), p(D[k]["exposed"][1], 0)]) + e for lab, k in R))

if __name__ == "__main__":
    if "--fast" not in sys.argv:
        compute()
        import rebuild
    tables(); ahead_table(); funds_tables(); inflow_tables(); exposure_tables(); numbers(); figures()
