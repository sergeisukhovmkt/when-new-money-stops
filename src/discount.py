"""Largest discount to reported value at which a fund's cap stays below its floor, rules in section S of STRENGTHEN.md. Writes results/discount.json."""
import json, re
import numpy as np
from funds import ROOT, read
DELTA = .0035                                                         # mean overstatement where a level 2 mark of the same loan exists, results/marks.json

def largest_discount(mu, m, kappa, delta=DELTA):
    """Solves kappa * eta = mu + beta * m with 1 + eta = (1 + beta)(1 + delta); returns 1 - 1/(1 + eta). 1.0 if no discount is large enough, 0.0 if the return does not even cover the mark error, so that no cap is safe."""
    if mu <= delta * m / (1 + delta): return 0.0
    need = (1 + delta) * kappa - m
    if need <= 0: return 1.0                                          # repayments alone cover the cap
    b = (mu - delta * kappa) / need; return max(1 - 1 / ((1 + b) * (1 + delta)), 0.0)

def kind(f, debt):
    if debt >= .5: return "credit"
    n = f["name"].lower()                                             # by name: the filings have no field for the strategy
    if re.search(r"infra|infastructure|real asset", n): return "infrastructure and real assets"
    if re.search(r"real estate|property|odce|usq core|predex", n): return "real estate"
    return "private equity and other"

if __name__ == "__main__":
    U = {r["cik"]: float(r["unpriced"]) for r in read("runway.csv")}; F = []
    for f in read("fund_results.csv"):
        if f["mu"] == "" or f["cik"] not in U: continue
        k = float(f["offer"]) / float(f["window"]); mu, se, m = (float(f[x] or 0) for x in ("mu", "mu_se", "m")); ill = max(1 - float(f["omega"]), 1e-9) + float(f["borrowed"] or 0)
        F.append(dict(cik=int(f["cik"]), mu=mu, name=f["name"], nav=float(f["nav"]), unpriced=U[f["cik"]], kind=kind(f, float(f["debt"]) / ill), m=m, D=largest_discount(mu, m, k), lo=largest_discount(mu - 1.96 * se, m, k), hi=largest_discount(mu + 1.96 * se, m, k)))
    json.dump(F, open(ROOT / "results" / "discount_funds.json", "w"), indent=0)
    M = {"credit": .11, "private equity and other": .09, "infrastructure and real assets": .09, "real estate": .32}                    # 1 - LP portfolio price, Jefferies (July 2026), p. 5
    def s(G, d=None):
        x = [d if d is not None else M[f["kind"]] for f in G]; t = sum(f["nav"] for f in G); c = lambda g: [sum(g(f, v) for f, v in zip(G, x)), round(sum(f["nav"] for f, v in zip(G, x) if g(f, v)) / t, 3)]
        return dict(funds=len(G), q=[round(float(v), 3) for v in np.percentile([f["D"] for f in G], (10, 25, 50, 75, 90))], exposed=c(lambda f, v: f["D"] < v), exposed_surely=c(lambda f, v: f["hi"] < v), safe_surely=c(lambda f, v: f["lo"] >= v), unclear=c(lambda f, v: f["lo"] < v <= f["hi"]))
    R = dict(delta=DELTA, market=M, all=s(F), mostly_unpriced=s([f for f in F if f["unpriced"] > .5]), **{k: s([f for f in F if f["kind"] == k]) for k in M}, grid={f"{d:.2f}": s(F, d)["exposed"] + s(F, d)["exposed_surely"] for d in (.02, .05, .10, .15, .20, .30)})
    from reality import quarters
    Q = {}
    for q in quarters(): Q.setdefault(q["cik"], []).append(q["limit"])
    def behave(G, B=9999):
        G = [f for f in G if len(Q.get(f["cik"], [])) >= 3]; x = np.array([np.mean(Q[f["cik"]]) for f in G]); e = np.array([f["D"] < M[f["kind"]] for f in G]); d = x[e].mean() - x[~e].mean(); r = np.random.default_rng(5)
        p = (1 + sum(abs(x[z].mean() - x[~z].mean()) >= abs(d) for z in (r.permutation(e) for _ in range(B)))) / (B + 1); ever = x > 0
        return dict(exposed=int(e.sum()), other=int((~e).sum()), at_cap=[round(float(x[e].mean()), 3), round(float(x[~e].mean()), 3)], ever=[round(float(ever[e].mean()), 3), round(float(ever[~e].mean()), 3)], p=round(float(p), 4))
    R["behaviour"] = dict(all=behave(F), credit=behave([f for f in F if f["kind"] == "credit"]), positive_return=behave([f for f in F if f["mu"] > 0])); R["at_cap_by_kind"] = {k: round(float(np.mean([np.mean(Q[f["cik"]]) for f in F if f["kind"] == k and len(Q.get(f["cik"], [])) >= 3])), 3) for k in M}; R["no_excess_return"] = dict(funds=sum(f["mu"] <= 0 for f in F), real_estate=sum(f["mu"] <= 0 for f in F if f["kind"] == "real estate"), credit=sum(f["mu"] <= 0 for f in F if f["kind"] == "credit"))
    from model import Fund, omega_C
    for d in (.05, .08, .11, .15): f = Fund(h=1 - (1 - d) * (1 + Fund().delta)); g = Fund(h=f.h, mu=.004); R.setdefault("buffer_at_discount", {})[f"{d:.2f}"] = [round(omega_C(x), 4) if x.s > 0 else 0.0 for x in (f, g)] + [round(max(x.kappa - x.floor, 0), 5) for x in (f, g)]
    E = [f for f in F if f["kind"] == "real estate"]; R["real_estate_at"] = {f"{d:.2f}": [sum(f["D"] < d for f in E), sum(f["hi"] < d for f in E)] for d in (.05, .10, .32)}
    C = [f for f in F if f["kind"] == "credit"]; t = sum(f["nav"] for f in C); B0 = Fund()
    R["credit_at"] = {f"{d:.2f}": dict(exposed=sum(f["D"] < d for f in C), no_return=sum(f["D"] < d and f["mu"] <= 0 for f in C), surely=sum(f["hi"] < d for f in C), nav=round(sum(f["nav"] for f in C if f["D"] < d) / t, 3)) for d in (.02, .05, .08, .11, .15, .20)}
    R["credit_no_return"] = sum(f["mu"] <= 0 for f in C); x = max(C, key=lambda f: f["nav"]); R["largest_credit"] = dict(name=x["name"], D=round(x["D"], 4), share=round(x["nav"] / t, 3))
    for d in (.20,): f = Fund(h=1 - (1 - d) * (1 + B0.delta)); g = Fund(h=f.h, mu=.004); R["buffer_at_discount"][f"{d:.2f}"] = [round(omega_C(x), 4) if x.s > 0 else 0.0 for x in (f, g)] + [round(max(x.kappa - x.floor, 0), 5) for x in (f, g)]
    R["baseline_break_even"] = [round(largest_discount(mu, B0.m, B0.kappa, B0.delta), 4) for mu in (.0032, .004)]
    for k in ("all", *M): assert R[k]["funds"] == R[k]["exposed_surely"][0] + R[k]["unclear"][0] + R[k]["safe_surely"][0], k
    assert all(0 <= f["lo"] <= f["D"] <= f["hi"] <= 1 for f in F)
    R["baseline_discount"] = round(1 - (1 - Fund().h) / (1 + Fund().delta), 4)
    def floor_at(f, D, delta=DELTA):
        """Floor nu/eta of a fund at total discount D; the model needs it above the shock rate."""
        eta = D / (1 - D); beta = (1 + eta) / (1 + delta) - 1; return (f["mu"] + beta * f["m"]) / eta
    lam = -np.log(1 - B0.lam)
    R["floor_below_shock"] = {k: [int(sum(f["D"] < M[k] and f["mu"] > 0 for f in F if f["kind"] == k)), int(sum(f["D"] < M[k] and f["mu"] > 0 and floor_at(f, M[k]) <= lam for f in F if f["kind"] == k))] for k in M}
    (ROOT / "results" / "discount.json").write_text(json.dumps(R, indent=1), encoding="utf-8"); [print(k, v) for k, v in R.items()]
