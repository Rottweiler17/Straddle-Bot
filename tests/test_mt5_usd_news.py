"""The dollar bot with the news filter: same code as the tested bots, same grids as the simulator."""
import re
import unittest

import helpers  # noqa: F401
import test_mt5 as base
from test_mt5_cent import CENT, MARK
from test_mt5_news import NEWS
from test_mt5_presets import apply, load, scaled

USD = (base.HERE.parent / "mt5" / "StraddleGridUsdNews.mq5").read_text(encoding="utf-8")
PRESET = load("USD_1000_or_2000_news")
NEWS_INPUTS = {"InpNewsFilter": "true", "InpNewsBefore": "20", "InpNewsAfter": "20", "InpNewsCloseAll": "false"}


class SourceTest(unittest.TestCase):
    def test_news_and_trading_code_is_identical_to_the_cent_bot(self):
        cent = CENT.replace("StraddleGridCent", "StraddleGridUsdNews").replace('"SGC', '"SGU')
        for start in ("//--- news filter", MARK):
            self.assertEqual(cent[cent.index(start):], USD[USD.index(start):])

    def test_defaults_are_the_demo_bots_plus_news(self):
        a, b = (dict(re.findall(r"^input\s+\w+\s+(\w+)\s*=\s*([^;]+);", s, flags=re.M)) for s in (base.SOURCE, USD))
        self.assertEqual({k: b.pop(k) for k in NEWS_INPUTS}, NEWS_INPUTS)
        self.assertNotEqual(a.pop("InpMagic"), b.pop("InpMagic"))
        self.assertEqual(a, b)

    def test_preset_is_the_plain_dollar_preset_plus_news(self):
        old, new = load("USD_1000_or_2000"), dict(PRESET)
        self.assertEqual({k: new.pop(k) for k in NEWS_INPUTS}, NEWS_INPUTS)
        self.assertEqual(new.pop("InpMagic"), re.search(r"InpMagic\s*=\s*(\d+)", USD).group(1))
        old.pop("InpMagic")
        self.assertEqual(old, new)


@unittest.skipUnless(base.VCVARS, "Visual C++ is not installed")
class UsdNewsHarness(base.HarnessTest):
    source, currency = apply(USD, PRESET), "USD"
    rules, min_grids, orders, cents = scaled(1), 3, 10, .03

    def test_same_grids_as_python_with_news(self):
        first = next(c for c in self.compare() if c["reason"] == "TARGET")
        news = base.pd.Timestamp(first["closed"], unit="ms").floor("min")
        want = self.compare((news, *NEWS), close=False)
        after = min(c["opened"] for c in want if c["opened"] > first["closed"])
        self.assertEqual(base.pd.Timestamp(after, unit="ms"), news + base.pd.Timedelta(minutes=20))

    def test_no_grid_while_the_calendar_cannot_be_read(self):
        self.assertIn("placed=0", self.play("calendar_down")[1][-1])

    def test_refuses_cent_accounts(self):
        self.assertEqual(self.play("plain", currency="USC")[1], ["INIT_FAILED placed=0"])


if __name__ == "__main__":
    unittest.main()
