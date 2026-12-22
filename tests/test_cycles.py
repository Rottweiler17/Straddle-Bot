import unittest
import helpers  # noqa: F401
import pandas as pd
from straddle import cycles, metrics

ts = pd.Timestamp


def order(n, slot, price, t, done, state):
    return {"order": n, "slot": slot, "side": slot[4], "level": int(slot[5:]), "price": price, "volume": .01,
            "type": "buy stop" if slot[4] == "B" else "sell stop", "open_time": ts(t), "done_time": ts(done), "state": state}


class CycleTest(unittest.TestCase):
    def setUp(self):
        a, b, c = "2026-11-10 10:00:00", "2026-11-10 10:30:00", "2026-11-10 11:00:00"
        self.G = pd.DataFrame([order(1, "STR B1", 102, a, "2026-11-10 10:05:00", "filled"), order(2, "STR S1", 98, a, b, "canceled"),
                               order(3, "STR B1", 102, "2026-11-10 10:10:00", b, "canceled"),
                               order(4, "STR B1", 112, c, c, "canceled"), order(5, "STR S1", 108, c, c, "canceled")])
        self.P = pd.DataFrame({"position": [1], "open_time": [ts("2026-11-10 10:05:00")], "close_time": [ts("2026-11-10 10:08:00")]})

    def test_ladder_needs_both_sides(self):
        L = cycles.ladders(self.G)
        self.assertEqual(L.center.tolist(), [100, 110])          # the lone B1 re-entry is not a ladder
        self.assertEqual(L.spacing.tolist(), [2, 2])

    def test_reentry_generation(self):
        L = cycles.ladders(self.G)
        none = pd.DataFrame({"position": []})
        g = cycles.slot_generations(self.G, self.P, none, L).set_index("order")
        self.assertEqual((g.origin[3], g.generation[3]), ("AFTER_RECORDED_CLOSE", 2))
        self.assertAlmostEqual(g.reentry_lag_s[3], 120, places=6)
        self.assertEqual(g.origin[4], "FIRST")                   # new cycle starts again

    def test_exposure_uses_deal_order_inside_a_second(self):
        t = ts("2026-11-10 10:00:00")
        x = pd.DataFrame({"open_time": [t, t], "close_time": [t, pd.NaT], "type": ["buy", "sell"], "volume": [.1, .1],
                          "entry_deal": [1, 3], "exit_deal": [2, None]})
        self.assertEqual(metrics.exposure(x)["positions"][0], 1)

    def test_break_even_counts_as_win(self):
        r = metrics._runs([1, 0, -1, -2, 3])
        self.assertEqual(r.n.tolist(), [2, 2, 1])


if __name__ == "__main__":
    unittest.main()
