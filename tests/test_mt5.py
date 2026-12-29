"""Runs the MT5 bot's own source against a simulated broker and compares it with the Python bot. Needs MSVC."""
import glob
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import helpers  # noqa: F401
import numpy as np
from straddle import config as C, market
from straddle.simulator import data
from straddle.simulator.bot import DEMO, Bot
from straddle.simulator.candidate import spike_ratio
from straddle.simulator.engine import Engine
from straddle.simulator.execution import Execution, ms
from straddle.simulator.lot_test import flat
import pandas as pd

HERE = Path(__file__).parent
SOURCE = (HERE.parent / "mt5" / "StraddleGridDemo.mq5").read_text(encoding="utf-8")
VCVARS = glob.glob(r"C:\Program Files*\Microsoft Visual Studio\2022\*\VC\Auxiliary\Build\vcvars64.bat")


def to_cpp(s):
    """Only syntax that C++ lacks is changed; no logic is touched."""
    s = re.sub(r"^#(property|include).*$|^input group.*$", "", s, flags=re.M)
    s = re.sub(r"^input ", "static ", s, flags=re.M)
    s = re.sub(r"\b(ulong|double|datetime|MqlRates|MqlCalendarValue)(\s+)(\w+)\[\];", r"Arr<\1>\2\3;", s)
    s = s.replace("SEEK_END", "SEEK_END_")
    for e in [e for e in ("BotState", "ExitReason") if f"enum {e}" in s]:
        names = re.search(r"enum %s\s*\{(.*?)\}" % e, s).group(1).replace(" ", "").split(",")
        s = s.replace("struct Book", "string EnumToString(%s x) { static const char *n[] = {%s}; return n[x]; }\nstruct Book"
                      % (e, ",".join(f'"{n}"' for n in names)), 1)
    return s


class SecondBot(Bot):
    """Two MT5 habits: server time has whole seconds, and half a cent rounds up (Python rounds it either way)."""

    def on_time(self, e):
        put, cent = e.place_stop, lambda x: (np.floor(x / .01) + (x / .01 % 1 >= .5)) * .01
        bid, ask = e.quote()
        mid = (bid + ask) / 2
        gap = cent(mid * self.g.spacing_pct / 100)
        e.place_stop = lambda side, price, lots, tag: put(
            side, round(cent(mid + (1 if side == "buy" else -1) * int(tag[1:]) * gap), 2), lots, tag)
        try:
            super().on_time(e)
        finally:
            del e.place_stop

    def on_condition(self, e):
        super().on_condition(e)
        if self.reason == "TARGET":
            self.wake = e.now // 1000 * 1000 + int(self.g.restart_s * 1000)


class SettingsTest(unittest.TestCase):
    def test_defaults_match_python(self):
        v = dict(re.findall(r"^input\s+\w+\s+(\w+)\s*=\s*([^;]+);", SOURCE, flags=re.M))
        g = DEMO.grid
        self.assertEqual([float(v[k]) for k in ("InpLots", "InpLevels", "InpSpacingPct", "InpRestartSec", "InpPauseBars",
                                                "InpTarget", "InpMaxLoss", "InpDailyLoss", "InpSpikeMultiple", "InpSpikePeriod")],
                         [g.lots[0], len(g.lots), g.spacing_pct, g.restart_s, g.pause_bars, g.close.target.at(0), DEMO.max_loss,
                          DEMO.daily_loss, g.close.spike_multiple, g.close.spike_period])
        self.assertEqual(v["InpSpikeGuard"], "true")

    def test_only_one_function_opens_trades_and_it_checks_demo(self):
        self.assertEqual(len(re.findall(r"\.(BuyStop|SellStop)\(", SOURCE)), 2)
        self.assertIsNone(re.search(r"\.(Buy|Sell|BuyLimit|SellLimit|PositionOpen|OrderOpen)\(|OrderSend", SOURCE))
        body = SOURCE[SOURCE.index("bool PlaceStop("):]
        self.assertLess(body.index("if(!IsDemo())"), body.index("trade.BuyStop"))


@unittest.skipUnless(VCVARS, "Visual C++ is not installed")
class Harness(unittest.TestCase):
    """Builds the bot against the simulated broker; the tests are in the subclasses."""
    source, currency = SOURCE, "USD"
    rules, min_grids, orders, cents = DEMO, 20, 20, .03

    @classmethod
    def setUpClass(cls):
        cls.tmp, cls.played = tempfile.TemporaryDirectory(), {}
        d = cls.dir = Path(cls.tmp.name)
        (d / "bot.inc").write_text(to_cpp(cls.source))
        (d / "b.bat").write_text(f'@call "{VCVARS[0]}" >nul\n@cl /nologo /O2 /EHsc /std:c++17 /I"{d}" "{HERE / "mt5_harness" / "harness.cpp"}" /Fe:h.exe\n')
        r = subprocess.run(["cmd", "/c", str(d / "b.bat")], cwd=d, capture_output=True, text=True)
        if not (d / "h.exe").exists():
            raise AssertionError(r.stdout + r.stderr)
        T, B, A = data.load_cached_ticks()
        cls.m1 = market.load_m1(C.M1_CSV)
        cls.lo, cls.hi = "2026-12-14 02:00", "2026-12-19"
        i, j = np.searchsorted(T, [ms(cls.lo), ms(cls.hi)])
        cls.X = T, B, A = [np.asarray(x[i:j]) for x in (T, B, A)]
        cls.write(d / "t.bin", T, B, A)
        b = cls.m1.resample("5min").agg({"high": "max", "low": "min", "close": "last"}).dropna()
        cls.write(d / "b.bin", b.index.values.astype("datetime64[ms]").astype("i8"), b.high, b.low, b.close)
        n = 1_500_000
        cls.write(d / "s.bin", T[:n], B[:n], A[:n])
        cls.short_start = int(T[0])

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @staticmethod
    def write(path, t, *cols):
        r = np.empty(len(t), [("t", "i8")] + [(f"c{k}", "f8") for k in range(len(cols))])
        r["t"] = t
        for k, c in enumerate(cols):
            r[f"c{k}"] = np.asarray(c)
        r.tofile(path)

    def play(self, scenario, ticks="s.bin", currency=None, news=""):
        """Each replay is deterministic, so identical ones within a class run once."""
        key = scenario, ticks, currency or self.currency, news
        if key not in self.played:
            self.played[key] = self._play(*key)
        return self.played[key]

    def _play(self, scenario, ticks, currency, news):
        r = subprocess.run([str(self.dir / "h.exe"), str(self.dir / ticks), str(self.dir / "b.bin"), scenario, currency] + [news] * bool(news), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.splitlines()
        return [l for l in lines if l.startswith("GRID")], lines

    def compare(self, news=(), close=True):
        """news: event times; the window is 20 minutes on each side."""
        at = [ms(pd.Timestamp(x)) for x in news]
        got, lines = self.play("plain", "t.bin", news=",".join(str(t // 1000) for t in at))
        x = Execution(stop_fill=flat("market"), commission_per_lot=flat(9.0), swap_long=flat(0.0), swap_short=flat(0.0))
        e = Engine(*self.X, 100000, x)
        s = SecondBot(self.rules, spike_ratio(self.X[0], self.X[1], self.m1, 50), [(t - 1_200_000, t + 1_200_000) for t in at], close)
        e.run(s, self.lo, self.hi)
        want = [c for c in s.cycles if c["positions"]]
        got = [l.split() for l in got]
        self.assertGreater(len(want), self.min_grids)
        self.assertEqual([(int(g[2]), g[3].replace("_", " "), int(g[4])) for g in got],
                         [(c["closed"], c["reason"], c["positions"]) for c in want])
        np.testing.assert_allclose([float(g[5]) for g in got], [c["net"] for c in want], atol=self.cents)
        print(len(want), "grids identical;", pd.Series([c["reason"] for c in want]).value_counts().to_dict())
        self.assertIn("leftovers=0", lines[-1])
        self.assertIn(f"max_orders={self.orders}", lines[-1])
        return want


@unittest.skipUnless(VCVARS, "Visual C++ is not installed")
class HarnessTest(Harness):
    def test_same_grids_as_python(self):
        self.compare()

    def test_refuses_accounts_that_are_not_demo(self):
        for s in ("real", "contest"):
            self.assertEqual(self.play(s)[1], ["INIT_FAILED placed=0"])

    def test_stops_if_account_becomes_real(self):
        self.assertRegex(self.play("goes_real")[1][-1], r"placed=0 .*removed=1")

    def test_restarts_change_nothing(self):
        self.assertEqual(self.play("restarts")[0], self.play("plain")[0])

    def test_interrupted_placement_is_cleared(self):
        self.assertIn("ROLLBACK", " ".join(self.play("crash")[1]))
        self.assertIn("leftovers=0", self.play("crash")[1][-1])

    def test_rejected_order_removes_the_whole_grid_then_retries(self):
        end = self.play("reject")[1][-1]
        wait = int(re.search(r"first_grid=(\d+)", end).group(1)) - self.short_start
        self.assertTrue(59_000 <= wait < 75_000, wait)
        self.assertIn("leftovers=0", end)

    def test_failed_closes_are_retried_until_flat(self):
        lines = self.play("close_fails")[1]
        self.assertTrue(any(l.startswith("LATE_CLOSE") for l in lines))
        self.assertIn("leftovers=0", lines[-1])


if __name__ == "__main__":
    unittest.main()
