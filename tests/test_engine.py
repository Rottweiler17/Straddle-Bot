import unittest
import helpers  # noqa: F401
import numpy as np
import pandas as pd
from straddle.simulator.data import tick_windows, ticks_from_m1
from straddle.simulator.engine import Engine, Strategy
from straddle.simulator.execution import Execution, Schedule, ms

T0 = "2026-11-10 10:00:00"                                       # a Tuesday
FREE = dict(commission_per_lot=Schedule(((T0, 0.0),)), swap_long=Schedule(((T0, 0.0),)), swap_short=Schedule(((T0, 0.0),)),
            stop_fill=Schedule(((T0, "order_price"),)))


def market(bids, spread=.1, step=1000, start=T0):
    b = np.array(bids, float)
    return ms(start) + np.arange(len(b)) * step, b, b + spread


class Script(Strategy):
    """orders at start; optional close of everything at a time or when floating P/L reaches a level."""
    def __init__(self, orders, close_at=None, target=None):
        self.o, self.at, self.target, self.fills = orders, close_at and ms(close_at), target, []

    def start(self, e):
        for x in self.o:
            e.place_stop(*x)

    def next_time(self):
        return self.at

    def flat(self, e):
        for p in list(e.positions):
            e.close(p)

    def on_time(self, e):
        self.at = None
        self.flat(e)

    def condition(self, e, t, bid, ask):
        if self.target is None or not e.positions:
            return None
        c, kb, ka = e._linear()
        return c + kb * bid + ka * ask - e.balance >= self.target - 1e-9

    def on_condition(self, e):
        self.flat(e)

    def on_fill(self, e, p):
        self.fills.append((e.now, p.side, p.price))


def run(m, s, end="2026-11-10 11:00:00", start=T0, **kw):
    return Engine(*m, 1000, Execution(**{**FREE, **kw})).run(s, start, end)


class EngineTest(unittest.TestCase):
    def test_buy_uses_ask_sell_uses_bid(self):
        s = Script([("buy", 101, .01), ("sell", 99, .01)])
        run(market([100, 100.9, 100, 99.05, 99.0]), s)
        self.assertEqual([(t - ms(T0), k, p) for t, k, p in s.fills], [(1000, "buy", 101), (4000, "sell", 99)])

    def test_gap_fill_modes_and_slippage(self):
        m = market([100, 103])
        for mode, slip, want in (("order_price", 0, 101), ("market", 0, 103.1), ("order_price", .2, 101.2)):
            s = Script([("buy", 101, .01)])
            run(m, s, stop_fill=Schedule(((T0, mode),)), slippage=slip)
            self.assertAlmostEqual(s.fills[0][2], want)

    def test_round_trip_costs(self):
        s = Script([("buy", 101, .1)], close_at="2026-11-10 10:00:02")
        e = run(market([100, 101, 103, 103]), s, commission_per_lot=Schedule(((T0, 9.0),)))
        self.assertEqual((e.trades[0]["close_price"], e.trades[0]["net"]), (103, 19.1))
        self.assertAlmostEqual(e.balance, 1019.1)

    def test_latency_moves_the_close(self):
        s = Script([("buy", 101, .1)], close_at="2026-11-10 10:00:02")
        e = run(market([100, 101, 103, 104, 105]), s, latency_ms=1500)
        self.assertEqual(e.trades[0]["close_price"], 105)

    def test_basket_condition_fires_on_first_tick(self):
        s = Script([("buy", 101, .1)], target=20)
        e = run(market([100, 101, 102.99, 103, 110]), s)
        self.assertEqual((e.trades[0]["closed"] - ms(T0), e.trades[0]["profit"]), (3000, 20))

    def test_drawdown_seen_between_events(self):
        e = run(market([100, 101, 91, 101]), Script([("buy", 101, .1)]))
        self.assertAlmostEqual(e.max_dd[0], 100)
        self.assertAlmostEqual(e.min_equity[0], 900)

    def test_ruin_is_flagged(self):
        e = run(market([100, 101, 90]), Script([("buy", 101, 1)]))
        self.assertEqual(e.ruined_at, ms(T0) + 2000)

    def test_triple_swap_on_wednesday(self):
        m = market([100, 101, 101, 101], step=DAY // 2)          # Tue 10:00 ... Wed 22:00
        s = Script([("buy", 101, 1)], close_at="2026-11-12 00:30:00")
        e = run(m, s, end="2026-11-12 01:00:00", swap_long=Schedule(((T0, -47.0),)))
        self.assertEqual(e.trades[0]["swap"], -188)              # Tuesday 1 + Wednesday 3

    def test_matches_naive_tick_loop(self):
        rng = np.random.default_rng(7)
        for _ in range(20):
            b = np.round(100 + np.cumsum(rng.normal(0, .05, 20_000)), 2)
            m = market(b, step=100)
            orders = [("buy", 100 + k / 2, .01 * k) for k in range(1, 8)] + [("sell", 100 - k / 2, .01 * k) for k in range(1, 8)]
            s = Script(orders)
            e = run(m, s)
            left, book, peak, dd, want = list(orders), [], 1000., 0., []
            for t, bid, ask in zip(*m):
                eq = lambda: 1000 + sum(((bid - p) if k == "buy" else (p - ask)) * v * 100 for k, p, v in book)
                peak = max(peak, eq()); dd = max(dd, peak - eq())
                for o in [o for o in left if (ask >= o[1] - 1e-9 if o[0] == "buy" else bid <= o[1] + 1e-9)]:
                    left.remove(o); book.append(o); want.append((t, o[0], o[1]))
                peak = max(peak, eq()); dd = max(dd, peak - eq())
            self.assertEqual(sorted(s.fills), sorted(want))
            self.assertAlmostEqual(e.max_dd[0], dd, places=6)

    def test_repeatable(self):
        b = 100 + np.cumsum(np.random.default_rng(1).normal(0, .05, 5000))
        a = [run(market(b), Script([("buy", 101, .1), ("sell", 99, .1)], target=5), end="2026-11-10 12:00").log for _ in range(2)]
        self.assertEqual(*a)


DAY = 86_400_000


class DataTest(unittest.TestCase):
    def test_m1_paths_differ_only_in_order(self):
        m = pd.DataFrame({"open": [10.], "high": [12.], "low": [9.], "close": [11.], "spread": [15]}, index=[pd.Timestamp(T0)])
        up, down = ticks_from_m1(m, "OHLC"), ticks_from_m1(m, "OLHC")
        self.assertEqual((up[1].tolist(), down[1].tolist()), ([10, 12, 9, 11], [10, 9, 12, 11]))
        self.assertAlmostEqual(up[2][0] - up[1][0], .15)

    def test_windows_split_only_at_long_gaps(self):
        h = 3_600_000
        self.assertEqual(tick_windows(np.array([0, h, 50 * h, 51 * h, 200 * h, 201 * h])), [(0, 51 * h), (200 * h, 201 * h)])


if __name__ == "__main__":
    unittest.main()
