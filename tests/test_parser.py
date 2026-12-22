import tempfile, unittest
from pathlib import Path
import helpers  # noqa: F401
import openpyxl
from straddle import linkage, metrics, parser

T = "2026.10.07 10:00:0%d"


def rows():
    return [["Trade History Report"], ["Positions"],
            ["Time", "Position", "Symbol", "Type", "Volume", "Price", "S / L", "T / P", "Time", "Price", "Commission", "Swap", "Profit"],
            [T % 1, 11, "XAUUSD", "buy", "0.01", 100.0, None, None, T % 5, 103.0, -0.1, 0.0, 3.0],
            ["Orders"], ["Open Time", "Order", "Symbol", "Type", "Volume", "Price", "S / L", "T / P", "Time", "State", None, "Comment"],
            [T % 0, 11, "XAUUSD", "buy stop", "0.01 / 0.01", 100.0, None, None, T % 1, "filled", None, "STR B1"],
            [T % 0, 12, "XAUUSD", "sell stop", "0.01 / 0.01", 98.0, None, None, T % 2, "filled", None, "STR S1"],
            [T % 5, 13, "XAUUSD", "sell", "0.01 / 0.01", "market", None, None, T % 5, "filled", None, "STR CLOSE"],
            ["Deals"], ["Time", "Deal", "Symbol", "Type", "Direction", "Volume", "Price", "Order", "Commission", "Fee", "Swap", "Profit", "Balance", "Comment"],
            [T % 0, 1, None, "balance", None, None, None, None, 0, 0, 0, 50.0, 50.0, "Deposit"],
            [T % 1, 2, "XAUUSD", "buy", "in", "0.01", 100.0, 11, -0.1, 0, 0, 0, 49.9, "STR B1"],
            [T % 2, 3, "XAUUSD", "sell", "in", "0.01", 98.0, 12, -0.1, 0, 0, 0, 49.8, "STR S1"],
            [T % 5, 4, "XAUUSD", "sell", "out", "0.01", 103.0, 13, 0, 0, 0, 3.0, 52.8, "STR CLOSE"],
            [None] * 8 + [-0.2, 0, 0, 3.0, 52.8],
            ["Results"], ["Total Net Profit:", None, None, 2.8, "Gross Profit:", None, None, 3.0]]


class ParserTest(unittest.TestCase):
    def parse(self, r):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "r.xlsx"
            wb = openpyxl.Workbook()
            for x in r:
                wb.active.append(x)
            wb.save(p)
            return parser.parse(p)

    def test_sections_rows_and_ids(self):
        t = self.parse(rows())
        self.assertEqual([len(t[k]) for k in ("positions", "orders", "deals")], [1, 3, 4])   # totals row skipped
        self.assertEqual(t["positions"].source_row[0], 4)
        self.assertEqual(t["positions"].open_time_raw[0], T % 1)
        self.assertEqual(t["orders"].price_raw[2], "market")
        self.assertEqual(float(t["report_metrics"].set_index("metric").reported["Gross Profit"]), 3.0)

    def test_missing_section_is_an_error(self):
        with self.assertRaises(ValueError):
            self.parse([r for r in rows() if r[0] != "Deals"])

    def test_changed_header_is_an_error(self):
        r = rows(); r[2][1] = "Ticket"
        with self.assertRaises(ValueError):
            self.parse(r)

    def test_entry_without_exit_is_reported(self):
        P, orphans, s = linkage.link({**self.parse(rows()), "open_positions": self.empty_open()})
        self.assertEqual(orphans.position.tolist(), [12])
        self.assertEqual((P.slot[0], int(P.exit_deal[0]), P.exit_kind[0]), ("STR B1", 4, "EA_CLOSE"))

    def test_metrics(self):
        t = self.parse(rows())
        self.assertEqual(metrics.reconcile(t["deals"])["max_running_balance_error"], 0)

    @staticmethod
    def empty_open():
        import pandas as pd
        return pd.DataFrame({"position": pd.Series([], dtype="Int64")})


if __name__ == "__main__":
    unittest.main()
