import unittest
import helpers  # noqa: F401
import numpy as np
import pandas as pd
from straddle.simulator.candidate import CloseRules, GridClose, GridEA, GridRules, spike_ratio
from straddle.simulator.engine import Engine
from straddle.simulator.execution import Execution, Schedule, ms

T0 = "2026-11-30 10:00:00"
OFF = CloseRules(target=Schedule((("2026-10-01", 6.0),)), spike_multiple=0)


def market(bids, step=1000):
    b = np.array(bids, float)
    return ms(T0) + np.arange(len(b)) * step, b, b + .1


def run(m, s, end="2026-11-30 11:00:00", com=9.0):
    x = Execution(commission_per_lot=Schedule((("2026-10-01", com),)), stop_fill=Schedule((("2026-10-01", "order_price"),)))
    return Engine(*m, 1000, x).run(s, T0, end)


class CandidateTest(unittest.TestCase):
    def test_target_reserves_two_commissions(self):
        m = market([100, 101, 106.9, 107, 107.17, 107.18, 120])           # 0.01 lot = $1 per $1; commission $0.09
        s = GridClose([("buy", 101, .01)], OFF)
        run(m, s)
        self.assertEqual((s.reason, s.closed_at - ms(T0)), ("TARGET", 5000))
        s = GridClose([("buy", 101, .01)], OFF)
        run(m, s, com=0.0)
        self.assertEqual(s.closed_at - ms(T0), 3000)

    def test_target_change_by_date(self):
        r = CloseRules()
        self.assertEqual((r.target.at(ms("2026-11-24 23:00")), r.target.at(ms("2026-11-25 01:00"))), (8.0, 6.0))

    def bars(self):
        i = pd.date_range("2026-11-30 05:00", periods=400, freq="min")
        return pd.DataFrame({"high": 101., "low": 100., "close": 100.5}, index=i)

    def test_spike_ratio_uses_past_bars_only(self):
        m1, (T, B, _) = self.bars(), market([100, 101, 103, 101])
        a = spike_ratio(T, B, m1, 50)
        self.assertEqual(a.tolist(), [.5, 1, 3, 3])
        m1.loc[T0:, "high"] = 500                                          # the current bar's future must not matter
        np.testing.assert_array_equal(a, spike_ratio(T, B, m1, 50))

    def test_spike_closes_at_a_loss(self):
        m = market([100, 101, 104])
        s = GridClose([("sell", 99.95, .01)], CloseRules(), np.array([0, 1, 4.]))
        run(market([99.9, 101, 104]), s)
        self.assertEqual((s.reason, s.n), ("SPIKE", 1))

    def test_free_run_restarts_after_target(self):
        path = np.r_[np.linspace(3600, 3612, 60), np.full(120, 3612.)]
        s = GridEA(GridRules(close=OFF), None)
        e = run(market(path), s, end="2026-11-30 10:03:00")
        self.assertEqual([(c["reason"], c["positions"]) for c in s.cycles], [("TARGET", 2)])
        placed = [x for x in e.log if x[1] == "PLACE"]
        self.assertEqual(len(placed), 40)
        self.assertEqual(placed[20][0] - s.cycles[0]["closed"], 33_000)
        second = [x[3] for x in placed[20:]]
        self.assertAlmostEqual((max(second) + min(second)) / 2, 3612.05, places=1)


if __name__ == "__main__":
    unittest.main()
