"""The cent bot's news filter, against the simulator and with a broken calendar."""
import unittest

import helpers  # noqa: F401
import pandas as pd
import test_mt5 as base
from test_mt5_cent import CENT
from test_mt5_presets import apply, load, scaled

NEWS = ("2026-12-14 12:00", "2026-12-15 15:30", "2026-12-15 16:05", "2026-12-16 15:30", "2026-12-17 03:00", "2026-12-17 21:00")   # some real, some invented


class NewsCase(base.Harness):
    currency, rules, min_grids, orders, cents = "USC", scaled(20), 3, 10, .1


@unittest.skipUnless(base.VCVARS, "Visual C++ is not installed")
class CloseAllTest(NewsCase):
    source = apply(CENT, dict(load("Cent_1000"), InpNewsCloseAll="true"))

    def test_same_grids_as_python(self):
        want = self.compare(NEWS)
        self.assertIn("NEWS", [c["reason"] for c in want])

    def test_no_grid_while_the_calendar_cannot_be_read(self):
        self.assertIn("placed=0", self.play("calendar_down")[1][-1])


@unittest.skipUnless(base.VCVARS, "Visual C++ is not installed")
class NoNewGridsTest(NewsCase):
    source = apply(CENT, load("Cent_1000"))                   # the presets use this mode

    def test_same_grids_as_python(self):
        first = next(c for c in self.compare() if c["reason"] == "TARGET")
        news = pd.Timestamp(first["closed"], unit="ms").floor("min")   # the next grid falls due inside this window
        want = self.compare((news, *NEWS), close=False)
        self.assertNotIn("NEWS", [c["reason"] for c in want])
        after = min(c["opened"] for c in want if c["opened"] > first["closed"])
        self.assertEqual(pd.Timestamp(after, unit="ms"), news + pd.Timedelta(minutes=20))


@unittest.skipUnless(base.VCVARS, "Visual C++ is not installed")
class FilterOffTest(NewsCase):
    source = apply(CENT, dict(load("Cent_1000"), InpNewsFilter="false"))

    def test_news_and_a_broken_calendar_change_nothing(self):
        plain = self.play("plain")[1]
        self.assertEqual(self.play("plain", news="1797238800")[1], plain)
        self.assertEqual(self.play("calendar_down")[1], plain)


if __name__ == "__main__":
    unittest.main()
