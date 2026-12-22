"""Checks on the built tables. Skipped when `python run.py` has not been run."""
import json, unittest
import helpers  # noqa: F401
import pandas as pd
from straddle import config as C

READY = (C.PROCESSED / "facts.json").exists()


@unittest.skipUnless(READY, "run `python run.py` first")
class RealDataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = json.loads((C.PROCESSED / "facts.json").read_text())
        cls.r = staticmethod(lambda n: pd.read_csv(C.PROCESSED / f"{n}.csv", low_memory=False))

    def test_every_event_linked_or_listed(self):
        k = self.f["linkage"]
        self.assertEqual(k["entry_deals"], k["closed_positions"] + k["open_positions"] + k["orphans"])
        self.assertEqual(k["orphans"], len(self.r("orphans")))
        self.assertEqual((k["unused_exit_deals"], k["ambiguous_exit_links"], k["filled_orders_without_deal"]), (0, 0, 0))
        self.assertEqual(k["positions_with_exit_deal"], k["closed_positions"])

    def test_balance_and_metrics(self):
        self.assertLess(self.f["reconciliation"]["max_running_balance_error"], .01)
        m = self.r("metric_comparison").set_index("metric").status
        self.assertEqual(m[m != "MATCH"].to_dict(), {"Sharpe Ratio": "NOT RECOMPUTED"})

    def test_profit_arithmetic(self):
        p = self.r("positions")
        sign = p.type.map({"buy": 1, "sell": -1})
        self.assertLess(((p.close_price - p.open_price) * sign * C.CONTRACT_SIZE * p.volume - p.profit).abs().max(), .0101)

    def test_events_complete_and_sorted(self):
        e = self.r("event_stream")
        self.assertTrue(pd.to_datetime(e.time).is_monotonic_increasing)
        self.assertEqual(e.deal.notna().sum(), len(self.r("deals")))

    def test_raw_files_unchanged(self):
        for x in self.f["files"]:
            self.assertEqual((C.ROOT / x["name"]).stat().st_size, x["bytes"])


if __name__ == "__main__":
    unittest.main()
