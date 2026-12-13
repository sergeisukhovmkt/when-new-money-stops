"""Run: python -m unittest test_theory"""
import unittest, math
import numpy as np
from model import *
from discrete import *
from check_ct import raw_value

class T(unittest.TestCase):
    def test_floor_matches_companion(self):
        self.assertAlmostEqual(Fund().floor, 0.037673, 5)
    def test_closed_form_is_indifference(self):
        rng = np.random.default_rng(0); n = 0
        while n < 300:
            f = Fund(cap=rng.uniform(.03, .2), mu=rng.uniform(.001, .008), delta=rng.uniform(0, .06), h=rng.uniform(.02, .2), m=rng.uniform(.002, .025))
            if f.s <= 0 or f.muhat <= 0 or math.isinf(T_star(f)): continue
            n += 1; w = omega_C(f)
            self.assertAlmostEqual(line_value(f, w), 1, 9)
            if w < .999: self.assertGreater(line_value(f, w + .0005), 1); 
            self.assertLess(line_value(f, w * .99), 1)
    def test_identity_idle_cash(self):
        """W = kappa/(kappa+s) * (Y0 - nu * discounted cash) for arbitrary sale policies."""
        rng = np.random.default_rng(2)
        for _ in range(20):
            f = Fund(cap=rng.uniform(.045, .12), mu=rng.uniform(.002, .006)); w = rng.uniform(.05, .5)
            sg = rng.uniform(0, 1, 50); c, a, dt = w, 1 - w, .002; W = ct = 0.; Y0 = a + (1 + f.eta) * c
            for i in range(int(400 / dt)):
                e = math.exp(-f.kappa * (i + .5) * dt); W += f.kappa * e * (a + c) * dt; ct += e * c * dt
                sale = f.k * a * (sg[min(int(i * dt / 4), 49)] if c > 1e-9 else 1)
                a, c = a + ((f.kappa + f.mu - f.m) * a - (1 + f.eta) * sale) * dt, max(c + (sale - f.k * a) * dt, 0)
                if e < 1e-8: break
            self.assertAlmostEqual(W, f.kappa / (f.kappa + f.s) * (Y0 - f.nu * ct), 3)
    def test_slice_neutral(self):
        f = Fund()
        for phi in (.4, .53, .8):
            base = runs(f, phi, 0, policy="slice")
            for w in (.05, .3, .6): np.testing.assert_array_equal(base, runs(f, phi, w, policy="slice"))
    def test_slice_neutral_for_forced_sellers(self):
        f = Fund(mu=.004); self.assertAlmostEqual(tipping(f, 0, 'slice'), tipping(f, .3, 'slice'), 3)
    def test_constant_share_never_run_proof(self):
        """Rebuilding to a constant liquid share: price falls at s/(1+(1+eta)w/(1-w)); fully attentive base always runs."""
        f = Fund(cap=.05/90, window=1/90)
        for w in (.05, .3, .6):
            P, _, _ = simulate(f, 1.0, 2000, [2000], w, policy="rebuild"); rate = -np.log(P[1500, 0] / P[500, 0]) / (1000 / 90)
            self.assertAlmostEqual(rate, f.s / (1 + (1 + f.eta) * w / (1 - w)), 4); self.assertGreater(rate, 0)
    def test_review_points(self):
        """Slope of (5) and the rule of thumb for either sign of theta; upkeep growth; drift without upkeep."""
        import check_review as cr
        rng = np.random.default_rng(11); seen = {True: 0, False: 0}
        while min(seen.values()) < 2000:
            f = Fund(cap=rng.uniform(.005, .3), mu=rng.uniform(.0005, .03), delta=rng.uniform(0, .08), h=rng.uniform(.005, .3), m=rng.uniform(0, .03))
            if f.s <= 0 or f.muhat <= 0: continue
            th = f.m1 - f.muhat; seen[th < 0] += 1
            self.assertGreater(f.muhat + th * f.s / (f.kappa + f.s), 0)
            self.assertLessEqual(T_star(f), f.eta / f.muhat * (1 - f.floor / f.kappa) * (1 + 1e-9))
        f = Fund(); self.assertAlmostEqual(cr.growth_kept(f, .3, .0305), cr.kept_raw(f, .3, .0305), 5)
        self.assertAlmostEqual(cr.time_to_drift(f, .4, .3, .0305), cr.drift_raw(f, .4, .3, .0305), 2)
    def test_sell_ahead(self):
        """Price bound of the sell-ahead rule (Section 5) on raw dynamics; smallest start below the cash-first buffer; solver on both sides."""
        import check_ahead as ca, ahead
        rng = np.random.default_rng(5); l = -math.log(.97); n = 0
        while n < 15:
            f = Fund(cap=rng.uniform(.04, .15), mu=rng.uniform(.002, .006), delta=rng.uniform(0, .05), h=rng.uniform(.05, .15), m=rng.uniform(.005, .02))
            if f.s <= 0 or f.muhat <= 0 or f.floor <= l: continue
            n += 1; w0 = rng.uniform(0, .2); w1 = w0 + rng.uniform(.05, .5); d = rng.uniform(.1, 5)
            self.assertGreaterEqual(ca.raw_drop(f, w0, w1, d, 1500), math.exp(-f.s * d) * (1 + f.eta * w0) / (1 + f.eta * w1) - 1e-5)
            self.assertLess(ca.smallest_start(f, l), omega_C(f))
        g = Fund(mu=.004); t = ahead.target(g)
        for phi in (.2, .85, .95): self.assertEqual(len(runs(g, phi, 0, policy="sell_ahead", target=t)), 0)
        self.assertGreater(len(runs(g, .95, 0)), 0)
        f = Fund(); self.assertGreater(len(runs(f, .3, 0, policy="sell_ahead", target=ahead.target(f))), 0); self.assertEqual(len(runs(f, .3, 0)), 0)
    def test_inflow_reduces(self):
        import inflow
        self.assertAlmostEqual(inflow.omega_n(Fund(), 0), omega_C(Fund()), 10)
        self.assertAlmostEqual(inflow.raw(Fund(), .01, inflow.omega_n(Fund(), .01)), 0, 3)
    def test_cash_first_end_condition(self):
        f = Fund(); base = runs(f, .53)
        for w in (.05, .10): np.testing.assert_array_equal(base, runs(f, .53, w))
    def test_run_proof_above_threshold(self):
        for f in (Fund(), Fund(mu=.004), Fund(cap=.02, window=1/3)):
            w = omega_discrete(f) + .01
            for phi in (.3, .6, .9, .99): self.assertEqual(len(runs(f, phi, w)), 0)
    def test_discrete_converges(self):
        self.assertAlmostEqual(omega_discrete(Fund(cap=.05/90, window=1/90)), omega_C(Fund()), 2)
    def test_floor_no_runs_any_policy(self):
        for p in ("cash_first", "slice"):
            for w in (0, .1, .4):
                for phi in (.3, .9): self.assertEqual(len(runs(Fund(cap=.036), phi, w, policy=p)), 0)
if __name__ == "__main__": unittest.main()
