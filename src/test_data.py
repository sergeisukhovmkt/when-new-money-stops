"""Run: python -m unittest test_data"""
import unittest
from nport import parse
from notices import offer
X = b"""<?xml version="1.0"?><edgarSubmission xmlns="http://www.sec.gov/edgar/nport" xmlns:c="http://www.sec.gov/edgar/common"><formData><genInfo><regName>Test</regName><repPdEnd>2026-12-31</repPdEnd><repPdDate>2026-06-30</repPdDate></genInfo>
<fundInfo><totAssets>110</totAssets><totLiabs>10</totLiabs><netAssets>100</netAssets><amtPayOneYrBanksBorr>4</amtPayOneYrBanksBorr><amtPayAftOneYrBanksBorr>3</amtPayAftOneYrBanksBorr><cshNotRptdInCorD>2</cshNotRptdInCorD>
<returnInfo><monthlyTotReturns><monthlyTotReturn rtn1="0.5" rtn2="N/A" rtn3="-0.2" classId="A"/><monthlyTotReturn rtn1="0.7" rtn2="N/A" rtn3="-0.1" classId="B"/></monthlyTotReturns></returnInfo><mon1Flow redemption="1" reinvestment="2" sales="3"/><mon2Flow redemption="5" reinvestment="0" sales="0"/><mon3Flow redemption="N/A" reinvestment="0" sales="0"/></fundInfo>
<invstOrSecs><invstOrSec><valUSD>6</valUSD><assetCat>STIV</assetCat><issuerCat>RF</issuerCat><fairValLevel>1</fairValLevel></invstOrSec>
<invstOrSec><valUSD>60</valUSD><assetCat>LON</assetCat><issuerCat>CORP</issuerCat><fairValLevel>3</fairValLevel><debtSec><maturityDt>2027-03-31</maturityDt></debtSec></invstOrSec>
<invstOrSec><valUSD>30</valUSD><assetCat>DBT</assetCat><issuerCat>CORP</issuerCat><fairValLevel>2</fairValLevel><debtSec><maturityDt>2030-03-31</maturityDt></debtSec></invstOrSec>
<invstOrSec><valUSD>9</valUSD><assetCat>DBT</assetCat><issuerCat>UST</issuerCat><fairValLevel>2</fairValLevel><debtSec><maturityDt>2026-09-30</maturityDt></debtSec></invstOrSec><invstOrSec><valUSD>-8</valUSD><assetCat>RA</assetCat><issuerCat>CORP</issuerCat><repurchaseAgrmt><transCat>Reverse repurchase</transCat></repurchaseAgrmt></invstOrSec>
<invstOrSec><valUSD>3</valUSD><assetCat>RA</assetCat><issuerCat>CORP</issuerCat><repurchaseAgrmt><transCat>Repurchase</transCat></repurchaseAgrmt></invstOrSec></invstOrSecs></formData></edgarSubmission>"""
class D(unittest.TestCase):
    def test_parse(self):
        o = parse(X); self.assertEqual((o["nav"], o["cash"], o["mmf"], o["ust"], o["level3"], o["level2"], o["debt"], o["debt_12m"], o["borrowed"], o["holdings"]), (100, 2, 6, 9, 60, 30, 90, 60, 7, 6)); self.assertEqual((o["repo"], o["reverse_repo"]), (3, 8))
        self.assertEqual((o["ret1"], o["ret2"], o["redemption2"], o["redemption3"], o["sales1"]), (.7, "", 5, 0, 3))
    def test_share_classes(self):
        from nport import classes
        self.assertEqual(classes([["-2.0", "-1.9", "-1.4"], ["0.5", "0.6", "1.1"], ["-2.1", "-1.9", "-1.4"]]), [[.5, .6, 1.1]])      # two classes net of a sales load
        self.assertEqual(classes([["-0.8", "-0.9", "0.1"], ["0.0", "0.0", "0.0"]]), [[-.8, -.9, .1]]); self.assertEqual(len(classes([["0.5", "N/A", "1"], ["0.4", "0.2", "0.9"]])), 2); self.assertEqual(classes([["N/A", "N/A", "N/A"]]), [])
    def test_offer(self):
        for s, v in (("The Fund is offering to repurchase up to five percent (5%) of its outstanding shares at net asset value.", 5), ("The Fund may repurchase an additional 2% of shares. The Fund will repurchase up to 7.5% of its outstanding Shares.", 7.5),
                     ("Policy: between 5% and 25% of outstanding shares. This repurchase offer is for up to 10 percent of outstanding shares; a 2.00% early repurchase fee applies.", 10)): self.assertEqual(offer(s)[1], v)
    def test_request_ratios(self):
        import math, requests_table as T
        D = {(r["cik"], str(r["deadline"])): r for r in T.rows()}; g = lambda c, d: D[c, d]["x"]
        for c, d, v in ((1515001, "2026-07-31", 21728236 / 3093108), (1597634, "2026-08-04", 1 / .23), (1725472, "2026-04-07", 15.65 / 5), (1676197, "2024-08-06", 7 / .98 / 5), (1796242, "2023-10-18", 1.4), (1735964, "2024-02-20", .44)): self.assertAlmostEqual(g(c, d), v, places=6)
        self.assertIsNone(g(1735964, "2026-03-10")); self.assertIsNone(g(1658645, "2024-12-06"))          # bought at the limit, requests unknown; "requests" equal to the offer
    def test_flows_are_amounts(self):
        import funds
        self.assertTrue(all((r[f"{a}{k}"] or 0) >= 0 for v in funds.panel().values() for r in v for a in ("sales", "reinvestment", "redemption") for k in (1, 2, 3)))

class Inflow(unittest.TestCase):
    def test_sources_add_up(self):
        from reality import quarters
        for q in quarters(): self.assertAlmostEqual(q["S"] + q["dB"] + q["use"] + q["rest"], 1, 9)
    def test_runway_by_hand(self):
        from runway import quarters
        sell, cash = (1, 1, 0), (1, 0, 0)                                                              # without borrowing
        self.assertAlmostEqual(quarters(100, 5, 0, 95, 0, .05, 0, use=sell), 1.0)                      # one full offer in cash
        self.assertAlmostEqual(quarters(100, 5 + 4.75 / 2, 0, 90, 0, .05, 0, use=sell), 1.5)           # half of the second offer
        self.assertAlmostEqual(quarters(100, 0, 5, 95, 0, .05, 0, use=sell), 1.0); self.assertAlmostEqual(quarters(100, 0, 5, 95, 0, .05, 0, use=cash), 0.0)
        self.assertEqual(quarters(100, 0, 0, 100, 0, .05, .06, use=sell), 40.0)                        # repayments exceed the offer
        self.assertGreater(quarters(100, 5, 0, 95, 0, .05, 0, n=.02, use=sell), 1.0)
        self.assertEqual(int(quarters(100, 0, 0, 100, 0, .05, 0)), 7)                                  # debt reaches half of net assets when 0.95**q = 2/3
    def test_break_even_discount(self):
        from discount import largest_discount
        from model import Fund
        for mu, m, k in ((.0032, .015, .05), (.009, .01, .05), (.004, 0.0, .06)):                     # at the break-even discount the cap equals the floor of the model
            D = largest_discount(mu, m, k); f = Fund(cap=k, mu=mu, m=m, delta=.0035, h=1 - (1 - D) * 1.0035); self.assertAlmostEqual(f.kappa, f.floor, 9)
        self.assertEqual(largest_discount(.004, .06, .05), 1.0)                                       # repayments cover the cap
        for mu in (-.08, -.03, 0.0): self.assertEqual(largest_discount(mu, .015, .05), 0.0); self.assertEqual(largest_discount(mu, .06, .05), 0.0)      # a loss-making fund is never safe
    def test_marks_pairs(self):
        import pandas as pd, funds
        P = pd.read_csv(funds.ROOT / "data" / "marks_pairs.csv"); self.assertTrue((P.family_a != P.family_b).all()); self.assertTrue(P.price3.between(10, 130).all() and P.price_other.between(10, 130).all())
    def test_newcomers(self):
        import numpy as np
        from check_newcomers import simulate
        from model import Fund, omega_C
        F = [Fund(), Fund(mu=.004)] * 3; w = np.array([omega_C(f) for f in F]); no = lambda t, y: np.zeros(len(y)); some = lambda t, y: np.array([0, 0, .03, .03, .08, .08]) * (t < 20)
        self.assertTrue((simulate(F, w * .95, no)[0] < 0).all()); self.assertTrue((simulate(F, w * 1.05, some)[0] > 0).all())

if __name__ == "__main__": unittest.main()
