"""Does the next repurchase offer keep its size after an oversubscribed one?
Current size: shareholder reports (request_pairs.csv). Next size: the next Form N-23C3 (offers.csv)."""
import json
import pathlib

import pandas as pd

R = pathlib.Path(__file__).resolve().parents[1]
o = pd.read_csv(R / "data/offers.csv", parse_dates=["filed"]).dropna(subset=["offer"])
r = pd.read_csv(R / "data/request_pairs.csv", parse_dates=["deadline"])
rows = []
for a in r[r.x > 1].itertuples():
    g = o[(o.cik == a.cik) & (o.filed > a.deadline)].sort_values("filed")
    if len(g):
        rows.append((a.cik, a.x, round(g.offer.iloc[0] - 100 * a.offer, 2)))
t = pd.DataFrame(rows, columns=["cik", "x", "change"])
same, big = t.change == 0, t.x >= 2
out = dict(offers=len(t), funds=int(t.cik.nunique()), same=int(same.sum()), larger=int((t.change > 0).sum()),
           smaller=int((t.change < 0).sum()), funds_never_changed=int(same.groupby(t.cik).all().sum()),
           requests_twice_offer=int(big.sum()), of_them_same=int((big & same).sum()))
assert out["same"] + out["larger"] + out["smaller"] == out["offers"]
(R / "results/next_offer.json").write_text(json.dumps(out, indent=1))
print(out)
