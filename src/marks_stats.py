"""Mark differences between managers, rules M in STRENGTHEN.md. Reads data/marks_pairs.csv and data/mark_paths.csv if the raw files are absent. Writes results/marks.json."""
import json, sys
import numpy as np, pandas as pd
from funds import ROOT
RAW = ROOT / "data" / "raw"; PAIRS, PATHS = ROOT / "data" / "marks_pairs.csv", ROOT / "data" / "mark_paths.csv"

def build_pairs():
    """One row per loan, date and pair of managers (A holds at level 3)."""
    m = pd.read_csv(RAW / "marks_shared.csv.gz", dtype=dict(rate=str, default=str), keep_default_na=False); m["r"] = pd.to_numeric(m.rate, errors="coerce"); m["level"] = m["level"].astype(int)
    m = m.groupby(["how", "key", "period", "family", "level"], as_index=False).agg(price=("price", "mean"), r=("r", "mean"), cat=("cat", "first"), issuer=("issuer", "first"), value=("value", "sum"))
    A = m[m["level"] == 3]; P = A.merge(m, on=["how", "key", "period"], suffixes=("_a", "_b")); P = P[(P.family_a != P.family_b) & ((P.level_b == 2) | (P.family_a < P.family_b))]
    P = P[(P.r_a > 0) & (P.r_b > 0) & ((P.r_a - P.r_b).abs() <= .35)]; P["loan"] = P.cat_a.isin(["LON", "DBT"])
    P["iss"] = P.issuer_a.str.lower().str.replace(r"[^a-z0-9]", "", regex=True).str[:10]; P = P.sort_values("how").drop_duplicates(["iss", "period", "family_a", "family_b", "level_b"] + [], keep="first")
    P = P.rename(columns=dict(price_a="price3", price_b="price_other", level_b="other_level", issuer_a="issuer"))[["how", "key", "period", "issuer", "loan", "family_a", "family_b", "other_level", "price3", "price_other", "value_a"]]
    P.round(4).to_csv(PAIRS, index=False); return P

def mean_ci(x, g, B=4999, seed=3):
    """Mean with a bootstrap over managers."""
    U, inv = np.unique(g, return_inverse=True); s, n = np.bincount(inv, x), np.bincount(inv); r = np.random.default_rng(seed).integers(0, len(U), (B, len(U))); b = s[r].sum(1) / n[r].sum(1)
    return [round(float(v), 5) for v in (x.mean(), *np.percentile(b, [2.5, 97.5]))]
def describe(P):
    d = np.clip((P.price3 / P.price_other - 1).to_numpy(), -.3, .3); q = np.percentile(d, [10, 25, 50, 75, 90])
    one = P.assign(d=d).groupby("key").d.mean()                                       # every loan counts once
    return dict(pairs=len(P), loans=int(P.key.nunique()), managers=int(P.family_a.nunique()), mean=mean_ci(d, P.family_a.to_numpy()), loan_mean=round(float(one.mean()), 5), q=[round(float(v), 5) for v in q], above_1=round(float((d > .01).mean()), 3), above_3=round(float((d > .03).mean()), 3), below_1=round(float((d < -.01).mean()), 3), below_3=round(float((d < -.03).mean()), 3))

if __name__ == "__main__":
    if (RAW / "marks_shared.csv.gz").exists(): build_pairs()
    P = pd.read_csv(PAIRS); L, R = P[P.loan], {}                       # always from the saved, rounded file, so that both routes agree
    T = L[L.other_level == 2]; R["level3_vs_level2"] = describe(T); R["level3_vs_level2_all_debt"] = describe(P[P.other_level == 2]); mid = (T.price3 + T.price_other) / 2
    for n, s in (("98 and above", mid >= 98), ("90 to 98", (mid >= 90) & (mid < 98)), ("below 90", mid < 90)): R["level3_vs_level2 " + n] = describe(T[s])
    S = L[L.other_level == 3].copy(); hi, lo = S[["price3", "price_other"]].max(axis=1), S[["price3", "price_other"]].min(axis=1); g = np.clip((hi / lo - 1).to_numpy(), 0, .3); mid = (hi + lo) / 2
    f = lambda g: dict(pairs=len(g), mean=round(float(g.mean()), 5), q=[round(float(v), 5) for v in np.percentile(g, [10, 25, 50, 75, 90])], above_1=round(float((g > .01).mean()), 3), above_3=round(float((g > .03).mean()), 3))
    R["level3_vs_level3"] = dict(loans=int(S.key.nunique()), managers=len(set(S.family_a) | set(S.family_b)), **f(g)); R["level3_vs_level3 98 and above"] = f(g[mid >= 98]); R["level3_vs_level3 90 to 98"] = f(g[(mid >= 90) & (mid < 98)]); R["level3_vs_level3 below 90"] = f(g[mid < 90])
    o = pd.read_csv(PATHS); o = o[o["level"].astype(str) == "3"]; w = o.pivot_table(index=["cik", "family", "loan"], columns="quarter", values="price")
    for k in (-1, -2, -4): z = w.dropna(subset=[0, k]); R[f"default{k}"] = dict(loans=len(z), managers=z.index.get_level_values(1).nunique(), median_before=round(float(z[k].median()), 1), median_at=round(float(z[0].median()), 1))
    (ROOT / "results" / "marks.json").write_text(json.dumps(R, indent=1), encoding="utf-8"); [print(k, v) for k, v in R.items()]
