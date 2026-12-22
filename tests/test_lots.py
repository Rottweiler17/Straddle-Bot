import unittest
import helpers  # noqa: F401
import numpy as np
import pandas as pd
from straddle.simulator import lot_test as L
from straddle.simulator.candidate import CloseRules, GridEA, GridRules
from straddle.simulator.engine import Engine
from straddle.simulator.execution import ms

T0 = "2026-11-30 10:00:00"


def walk(n=20000, seed=3):
    b = 4000 + np.cumsum(np.random.default_rng(seed).normal(0, .25, n)).round(2)
    return ms(T0) + np.arange(n) * 1000, b, b + .1


def play(m, lots, target, balance=1e6):
    e = Engine(*m, balance, L.FILLS["pessimistic"])
    e.run(GridEA(GridRules(close=CloseRules(target=L.flat(target), spike_multiple=0), lots=(lots,) * 10), None),
          T0, "2026-11-30 15:30")
    return e


class LotTest(unittest.TestCase):
    def test_double_lots_and_target_is_the_same_run_doubled(self):
        for seed in (0, 2, 6):
            m = walk(seed=seed)
            a, b = play(m, .01, 6.0), play(m, .02, 12.0)
            self.assertGreaterEqual(len(a.trades), 15)
            self.assertEqual([(t["tag"], t["closed"]) for t in a.trades], [(t["tag"], t["closed"]) for t in b.trades])
            self.assertAlmostEqual(2 * (a.equity() - 1e6), b.equity() - 1e6, delta=.02 * len(a.trades))

    def test_result_does_not_depend_on_balance(self):
        m = walk(seed=0)
        a, b = play(m, .01, 6.0), play(m, .01, 6.0, 500)
        self.assertAlmostEqual(a.equity() - 1e6, b.equity() - 500, places=2)
        self.assertAlmostEqual(1e6 - a.min_equity[0], 500 - b.min_equity[0], places=2)

    def test_starts_need_open_market_and_full_week(self):
        t = ms("2026-11-30") + np.arange(0, 10 * 24 * 60) * 60_000
        day = (t - t[0]) // 86_400_000
        t = t[day != 1]                                                    # market closed on the second day
        s = L.starts(t, int(t[0]), int(t[-1]), 12)
        self.assertEqual([str(pd.Timestamp(x, unit="ms")) for x in s],
                         ["2026-11-30 00:00:00", "2026-11-30 12:00:00", "2026-12-02 00:00:00", "2026-12-02 12:00:00"])

    def test_smooth_path_stays_inside_the_bar(self):
        T = np.array([0, 20, 40, 59, 60, 80, 100, 119]) * 1000
        B = np.array([10, 12, 9, 11, 15, 16, 14, 15.])
        t, b, a = L.smooth(T, B, B + .1)
        self.assertEqual(len(t), 2 * 46)
        self.assertTrue((np.diff(t) > 0).all())
        self.assertEqual((b[:46].min(), b[:46].max(), b[45], b[46]), (9, 12, 11, 15))
        self.assertLess(np.abs(np.diff(b[:46])).max(), .21)

    def test_wiped_out_share(self):
        x = pd.DataFrame({"pnl": [1., -2], "worst_drop": [400., 600], "max_net_lots": [.1, .1]})
        s = L.summary(x)
        self.assertEqual((s["$500 wiped out %"], s["$1000 wiped out %"]), (50, 0))


if __name__ == "__main__":
    unittest.main()
