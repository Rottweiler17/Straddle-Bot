import unittest
import helpers  # noqa: F401
import numpy as np
from dataclasses import replace
from straddle.simulator.bot import Bot, BotRules, _grid
from straddle.simulator.candidate import GridEA
from straddle.simulator.engine import Engine
from straddle.simulator.execution import ms
from straddle.simulator.lot_test import FILLS

g = _grid()
OFF = replace(g, close=replace(g.close, spike_multiple=0))


def go(bids, rules, start="2026-11-30 10:00", end="2026-12-01 12:00", cls=Bot, step=1000):
    b = np.array(bids, float)
    e = Engine(ms(start) + np.arange(len(b)) * step, b, b + .1, 1000, FILLS["pessimistic"])
    s = cls(rules, None)
    return e.run(s, start, end), s


# Widening whipsaw: buy, sell, buy, sell. Each turn locks in more loss and never reaches the target.
WHIP = np.r_[np.linspace(4000, 4005.2, 100), np.linspace(4005.2, 3994.8, 200), np.full(80, 3994.8),
             np.linspace(3994.8, 4010.2, 200), np.linspace(4010.2, 3989.8, 300), np.full(100, 3989.8)]


class BotTest(unittest.TestCase):
    def test_no_limits_is_the_candidate(self):
        path = 4000 + np.cumsum(np.random.default_rng(1).normal(0, .25, 20000))
        a, _ = go(path, BotRules(OFF))
        b, _ = go(path, OFF, cls=GridEA)
        self.assertEqual(a.trades, b.trades)
        self.assertGreater(len(a.trades), 5)

    def test_max_loss_closes_then_pauses(self):
        e, s = go(WHIP, BotRules(OFF, max_loss=30))
        self.assertEqual(s.cycles[0]["reason"], "MAX LOSS")
        self.assertLess(s.cycles[0]["net"], -29)
        self.assertGreater(s.cycles[0]["net"], -36)
        self.assertFalse(e.positions)
        wait = [t for t, k, *_ in e.log if k == "PLACE"][20] - s.cycles[0]["closed"]
        self.assertTrue(30 * 300_000 < wait <= 31 * 300_000)

    def test_daily_limit_stops_until_midnight(self):
        e, s = go(WHIP, BotRules(OFF, daily_loss=30))
        self.assertEqual(s.cycles[0]["reason"], "DAY LIMIT")
        self.assertEqual([t for t, k, *_ in e.log if k == "PLACE"][20], ms("2026-12-01"))

    def test_day_level_resets_at_midnight(self):
        e, s = go(WHIP, BotRules(OFF, daily_loss=25), start="2026-11-30 23:54")   # about -10 one day, -20 the next
        self.assertFalse(s.cycles)
        self.assertLess(s.day_equity, 992)
        self.assertLess(e.equity(), 972)


if __name__ == "__main__":
    unittest.main()
