"""Level 3 marks before a default flag, rule M3 in STRENGTHEN.md. Needs data/raw/holdings.csv.gz; writes data/mark_paths.csv."""
import numpy as np, pandas as pd
from marks import load, issuer
from sec import ROOT
if __name__ == "__main__":
    d = load(); d = d[d["cat"].isin(["LON", "DBT"])]; flag = d[d.default.eq("Y")][["cik", "issuer"]].drop_duplicates(); d = d.merge(flag, on=["cik", "issuer"])
    d = d[(d.issuer.str.len() >= 4)]; big = d.groupby(["cik", "issuer", "period"]).value.transform("size") <= 5; d = d[big]          # leaves out pools of consumer loans
    d["loan"] = d.issuer.str.lower() + "|" + d.maturity
    g = d.groupby(["cik", "family", "loan", "period"], as_index=False).agg(value=("value", "sum"), balance=("balance", "sum"), level=("level", "max"), default=("default", "max")); g["price"] = 100 * g.value / g.balance
    g["t"] = pd.PeriodIndex(g.period, freq="M").map(lambda p: p.year * 12 + p.month); out = []
    for (c, fam, loan), x in g.sort_values("period").groupby(["cik", "family", "loan"]):
        y = x[x.default == "Y"]; first = y.t.min(); n = x[(x.t < first) & (x.default == "N")]
        if not len(n): continue
        for _, r in x.iterrows(): out.append((c, fam, loan, r.period, int(round((r.t - first) / 3)), r.level, round(r.price, 3), round(r.value)))
    o = pd.DataFrame(out, columns=["cik", "family", "loan", "period", "quarter", "level", "price", "value"]); o = o[(o.groupby(["cik", "loan"]).value.transform("max") >= 1e5) & ~o.family.isin(["stone", "neuberger", "john hancock"])]      # corporate loans; these three hold pools of consumer and small business loans
    o.to_csv(ROOT / "data" / "mark_paths.csv", index=False); print(len(o), o.groupby(["cik", "loan"]).ngroups)
