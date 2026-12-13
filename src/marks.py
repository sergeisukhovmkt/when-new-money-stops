"""How far do marks of the same loan differ between managers? Rules M in STRENGTHEN.md. First step: data/marks_pairs.csv from the raw holdings."""
import csv, re, sys
import numpy as np, pandas as pd
from sec import ROOT, RAW

DROP = re.compile(r"unfunded|revolv|delayed|ddtl|dd t/?l|\brcf?\b|\brev\b|undrawn|commitment", re.I)
LEGAL = re.compile(r"\b(inc|incorporated|llc|l l c|lp|l p|ltd|limited|corp|corporation|co|company|plc|sa|sarl|s a r l|bv|b v|gmbh|the|holdings?|holdco|group|intermediate|parent|buyer|bidco|midco|topco|acquisition|borrower|merger sub|us|usa|finco|term loan.*|tl ?b?.*|first lien.*|1st lien.*|\d+(st|nd)? lien.*|sr secd.*|senior secured.*)\b")
def issuer(x):
    x = re.sub(r"[^a-z0-9 ]", " ", re.sub(r"\(.*?\)", " ", x.lower().replace("&", " and "))); return re.sub(r"\s+", " ", LEGAL.sub(" ", x)).strip()
def family(name):
    w = re.sub(r"[^a-z0-9 ]", " ", name.lower()).split(); return " ".join(w[:2]) if w[0] in ("first", "the", "t", "john", "capital", "st", "one") else {"opportunistic": "bluerock?", "sweater": "cashmere"}.get(w[0], w[0])

def load():
    d = pd.read_csv(RAW / "holdings.csv.gz", dtype=dict(cusip=str, maturity=str, level=str, default=str, restricted=str, rate=str, kind=str, cat=str, issuer=str, title=str), keep_default_na=False)
    d["price"] = 100 * d.value / d.balance; d = d[(d.price >= 10) & (d.price <= 130) & d["level"].isin(["2", "3"])]
    txt = d.issuer + " " + d.title; u = pd.Series(txt.unique()); bad = set(u[u.str.contains(DROP)]); d = d[~txt.isin(bad)]
    n = pd.read_csv(ROOT / "data" / "nport.csv", usecols=["cik", "name"]).drop_duplicates("cik", keep="first").set_index("cik").name; d["family"] = d.cik.map(n).map(family)
    return d

if __name__ == "__main__":
    d = load(); print(len(d), "positions after filters", flush=True)
    cu = d.cusip.str.strip().str.upper(); ok = cu.str.fullmatch(r"[0-9A-Z]{9}") & ~cu.isin(["000000000", "999999999"]) & ~cu.str.contains("^0{6}"); d["cu"] = np.where(ok, cu, "")
    names = {x: issuer(x) for x in d.issuer.unique()}; d["iss"] = d.issuer.map(names)
    # a loan of one fund at one date: value-weighted price over its lots
    out = []
    for how, key, s in (("cusip", ["cu"], d[d.cu != ""]), ("name", ["iss", "maturity"], d[(d.iss.str.len() >= 4) & (d.maturity.str.len() == 10) & d.cat.isin(["LON", "DBT"])])):
        g = s.groupby(key + ["period", "cik", "family", "level"], as_index=False).agg(value=("value", "sum"), balance=("balance", "sum"), lo=("price", "min"), hi=("price", "max"), rate=("rate", "first"), cat=("cat", "first"), issuer=("issuer", "first"), default=("default", "max"))
        g["price"] = 100 * g.value / g.balance; g = g[g.hi - g.lo <= 1.0]                 # one fund, several tranches with different prices: ambiguous
        k = g.groupby(key + ["period"]).family.transform("nunique"); g = g[k >= 2]; g["how"] = how; g["key"] = g[key].agg("|".join, axis=1); out.append(g.drop(columns=key)); print(how, len(g), "fund marks of", g.key.nunique(), "loans", flush=True)
    m = pd.concat(out); m.to_csv(RAW / "marks_shared.csv.gz", index=False)
    print(m.groupby(["how", "level"]).size()); print(m.groupby("how").family.nunique())
