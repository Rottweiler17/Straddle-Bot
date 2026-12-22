import tempfile, unittest
from pathlib import Path
import helpers  # noqa: F401
import numpy as np
import pandas as pd
from straddle import market


class MarketTest(unittest.TestCase):
    def test_split_parsing_loses_nothing(self):
        lines = ["<DATE>\t<TIME>\t<BID>\t<ASK>\t<LAST>\t<VOLUME>\t<FLAGS>"]
        for i in range(500):
            b = "" if i % 7 == 3 else f"{100 + i / 100:.2f}"
            lines.append(f"2026.11.09\t10:{i // 60:02d}:{i % 60:02d}.{i:03d}\t{b}\t{100.2 + i / 100:.2f}\t\t\t6")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.csv"
            p.write_bytes(("\r\n".join(lines) + "\r\n").encode())
            one = market.parse_tick_part(p, 0, 1)
            for n in (2, 3, 7):
                many = [np.concatenate(x) for x in zip(*[market.parse_tick_part(p, k, n) for k in range(n)])]
                for a, b in zip(one, many):
                    np.testing.assert_array_equal(a, b)
        self.assertEqual(len(one[0]), 500)
        self.assertEqual(one[0][1] - one[0][0], 1001)
        self.assertFalse(np.isnan(market.forward_fill(one[1])).any())

    def test_bid_ask_side_and_staleness(self):
        t0 = pd.Timestamp("2026-11-09 10:00:00").value // 10**6
        k = market.Ticks(np.array([t0]), np.array([100.0]), np.array([100.5]))
        self.assertEqual(k.nearest_error("2026-11-09 10:00:00", 100.5, "buy"), 0)
        self.assertEqual(k.nearest_error("2026-11-09 10:00:00", 100.5, "sell"), .5)
        self.assertTrue(np.isnan(k.quote("2026-11-09 10:05:00")[0]))

    def test_clock_change_is_found(self):
        idx = pd.date_range("2026-11-09", periods=3000, freq="min")
        mid = pd.Series(100 + np.arange(3000) * 2.0, index=idx)
        m1 = pd.DataFrame({"low": mid - .1, "high": mid + .1})
        true = [idx[300 + 60 * i] for i in range(20)]
        d = pd.DataFrame({"deal": range(20), "time": [t - pd.Timedelta(hours=1 if i < 10 else 0) for i, t in enumerate(true)],
                          "price": [mid[t] for t in true]})
        s = market.clock_segments(d, m1)
        self.assertEqual(s.offset_h.tolist(), [1, 0])
        self.assertEqual(market.to_market_time(d.time, s).tolist(), true)


if __name__ == "__main__":
    unittest.main()
