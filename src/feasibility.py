"""Is there enough data to compare how funds fared at the cap? Counts against the criteria fixed in DATA.md.
OVER lists quarters with more requests than the offer that were read by eye in data/tender_passages.csv (latest reports only, a lower bound)."""
import csv, json, math
import numpy as np
import funds
from sec import ROOT
# cik: share of requests that was filled (or offer / requests), one number per oversubscribed quarter
OVER = {1515001: [.166, .143], 1551047: [.213, .200, .203, .250], 1557265: [.585], 1581005: [.744], 1597634: [.30, .27, .27, .23], 1644771: [.087, .091, .109, .113, .168, .119], 1658645: [.293, .280, .103, .190], 1676197: [.27], 1687898: [.508],
        1725472: [.423], 1752019: [.275], 1794041: [.228, .294], 1796242: [.315, .293, .291, .283], 1818416: [.329, .253], 1892443: [.504, .232, .238, .226]}
NOT_DATA = {1777677, 1783964, 1885551, 1929777}       # passages that do not give the number of shares requested
if __name__ == "__main__":
    T = {int(r["cik"]) for r in csv.DictReader(open(ROOT / "data" / "tender_passages.csv", encoding="utf-8")) if r["kind"] in ("table", "fraction")} - NOT_DATA
    L = list(csv.DictReader(open(ROOT / "data" / "limit_quarters.csv", encoding="utf-8"))); C = {int(r["cik"]) for r in L}; O, P = funds.offers(), funds.panel(); key = {(int(r["cik"]), r["period"]) for r in L}; S = []
    for c in C & T:
        rows, run = P[c], []
        for i, r in enumerate(rows + [None]):
            if r and (c, r["period"]) in key: run.append(i)
            else:
                if run and run[0] > 0: S.append(dict(cik=c, n=len(run), ended=run[-1] < len(rows) - 1, w0=funds.liquid(rows[run[0] - 1]) / rows[run[0] - 1]["nav"]))
                run = []
    v = [x for q in OVER.values() for x in q]; w = np.array([s["w0"] for s in S]); hi = w > np.median(w); e = np.array([s["ended"] for s in S]); n = min(hi.sum(), (~hi).sum())
    R = dict(funds_at_cap=len(C), funds_with_request_passages=len(C & T), quarters_at_cap_in_them=sum(int(r["cik"]) in T for r in L), read_by_eye=dict(funds=len(OVER), quarters=len(v), median_filled=round(float(np.median(v)), 3)),
             caps_other_than_5=sum(abs(O[c]["offer"] * max(1 / O[c]["window"], 1) - .05) > .001 for c in C & T), spells_start_seen=len(S), ended=int(e.sum()), ongoing=int((~e).sum()), start_buffer=[round(float(x), 3) for x in np.percentile(w, (12.5, 25, 50, 75, 87.5))],
             smallest_detectable_difference=round(2.8 * math.sqrt(2 * e.mean() * (1 - e.mean()) / n), 2))
    json.dump(R, open(ROOT / "results" / "feasibility.json", "w"), indent=1); print(json.dumps(R, indent=1))
