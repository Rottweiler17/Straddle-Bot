"""Runs StraddleTrailDemo's own source against a simulated broker and compares every trade with the research simulator."""
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import helpers  # noqa: F401
import numpy as np
import pandas as pd
from straddle.simulator import trail_test as R
from straddle.simulator.execution import ms
from test_mt5 import HERE, VCVARS, to_cpp
from test_mt5_presets import apply

SOURCE = (HERE.parent / "mt5" / "StraddleTrailDemo.mq5").read_text(encoding="utf-8")
USD = (HERE.parent / "mt5" / "StraddleGridUsdNews.mq5").read_text(encoding="utf-8")
TICKS = ("tick0.bin", "tick1.bin")
NEWS = ("2026-12-14 12:00", "2026-12-15 15:30", "2026-12-16 15:30", "2026-12-17 11:00")
BUSY = {"InpGap": "1.0", "InpStop": "1.0", "InpTrail": "1.5", "InpStartHour": "1", "InpEndHour": "22"}


class SourceTest(unittest.TestCase):
    def test_defaults_are_the_researched_design(self):
        v = dict(re.findall(r"^input\s+\w+\s+(\w+)\s*=\s*([^;]+);", SOURCE, flags=re.M))
        self.assertEqual([float(v[k]) for k in ("InpGap", "InpStop", "InpTrail", "InpStartHour", "InpEndHour", "InpFlatHour", "InpDailyLoss",
                                                "InpRangeBars", "InpMaxSpread", "InpLots", "InpNewsBefore", "InpNewsAfter")],
                         [*R.PICK[1:4], 10, 20, 23, 100, 50, .15, .01, 20, 20])

    def test_every_order_checks_for_a_demo_account_and_carries_a_stop(self):
        body = SOURCE[SOURCE.index("void Open("):SOURCE.index("void Wait(")]
        orders = r"trade\.(Buy|Sell|BuyStop|SellStop|BuyLimit|SellLimit|PositionOpen|OrderOpen)\(|OrderSend"
        self.assertEqual(len(re.findall(orders, SOURCE)), 2)
        self.assertEqual(len(re.findall(orders, body)), 2)
        self.assertLess(body.index("if(!IsDemo())"), body.index("trade.Buy("))
        self.assertEqual(len(re.findall(r"_Symbol, 0, sl, 0", body)), 2)

    def test_news_code_is_the_tested_one(self):
        for a, b in (("//--- news filter", "bool NewsBlocks("), ("string NewsLine()", "//--- saved state")):
            part = USD[USD.index(a):]
            self.assertIn(part[:part.index(b)], SOURCE)


@unittest.skipUnless(VCVARS, "Visual C++ is not installed")
class TrailHarnessTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        R.build()
        if not all((R.WORK / f).exists() for f in TICKS):
            R.prepare()
        cls.tmp, cls.exe, cls.played = tempfile.TemporaryDirectory(), {}, {}
        cls.build("bot", SOURCE)
        cls.build("busy", apply(SOURCE, BUSY))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def build(cls, name, source):
        d = Path(cls.tmp.name) / name
        d.mkdir()
        (d / "bot.inc").write_text(to_cpp(source))
        (d / "b.bat").write_text(f'@call "{VCVARS[0]}" >nul\n@cl /nologo /O2 /EHsc /std:c++17 /I"{d}" "{HERE / "mt5_harness" / "trail_harness.cpp"}" /Fe:h.exe\n')
        r = subprocess.run(["cmd", "/c", str(d / "b.bat")], cwd=d, capture_output=True, text=True)
        if not (d / "h.exe").exists():
            raise AssertionError(r.stdout + r.stderr)
        cls.exe[name] = d / "h.exe"

    def play(self, scenario="plain", bot="bot", ticks="tick1.bin", news=()):
        key = scenario, bot, ticks, tuple(news)
        if key not in self.played:
            at = [",".join(str(ms(pd.Timestamp(x)) // 1000) for x in news)] if news else []
            r = subprocess.run([str(self.exe[bot]), str(R.WORK / ticks), scenario] + at, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertNotRegex(r.stdout, "STOP_LOOSENED|BAD_STOP")
            self.played[key] = r.stdout.splitlines()
        return self.played[key]

    def trades(self, *a, **k):
        x = [l.split()[1:6] for l in self.play(*a, **k) if l.startswith("TRADE")]
        return pd.DataFrame(x, columns=["opened", "closed", "side", "entry", "exit"]).astype(float)

    def compare(self, design, bot, ticks, news=()):
        spans = [(ms(pd.Timestamp(x)) - 1_200_000, ms(pd.Timestamp(x)) + 1_200_000) for x in news]
        want, got = R.sim([design], [ticks], 0, 100, spans), self.trades(bot=bot, ticks=ticks, news=news)
        got = pd.concat([got, want.iloc[len(got):]]) if len(want) == len(got) + 1 else got      # one trade may still be open at the end
        self.assertEqual(len(got), len(want))
        for c in ("opened", "closed", "side"):
            np.testing.assert_array_equal(got[c], want[c])
        np.testing.assert_allclose(got[["entry", "exit"]], want[["entry", "exit"]], atol=.0051)
        self.assertIn("max_positions=1", self.play(bot=bot, ticks=ticks, news=news)[-1])
        return len(want)

    def test_same_trades_as_the_simulator(self):
        n = [self.compare(R.PICK, "bot", t) for t in TICKS]
        busy = [self.compare((1, 1.0, 1.0, 1.5, 122), "busy", t) for t in TICKS]
        self.assertGreater(sum(busy), 200)
        print(f"{sum(n)} trades identical with the defaults, {sum(busy)} with busy settings")

    def test_same_trades_around_news(self):
        self.assertGreater(self.compare((1, 1.0, 1.0, 1.5, 122), "busy", "tick1.bin", NEWS), 50)
        self.assertNotEqual(self.play(bot="busy", news=NEWS), self.play(bot="busy"))

    def test_refuses_accounts_that_are_not_demo(self):
        for s in ("real", "contest"):
            self.assertEqual(self.play(s), ["INIT_FAILED sent=0"])
        self.assertRegex(self.play("goes_real")[-1], r"sent=0 .*removed=1")

    def test_restarts_during_a_trade_change_nothing(self):
        self.assertEqual(self.play("restarts", "busy"), self.play("plain", "busy"))

    def test_rejected_order_waits_a_minute(self):
        lines = self.play("reject", "busy")
        rejected = int(lines[0].split()[1])
        self.assertGreaterEqual(int(lines[1].split()[1]), rejected + 60_000)

    def test_failed_close_is_retried(self):
        x = self.trades("close_fails", "busy")
        self.assertTrue((pd.to_datetime(x.closed, unit="ms").dt.hour == 23).any())
        self.assertNotIn("open=1", self.play("close_fails", "busy")[-1])

    def test_missing_stop_is_put_back_at_once(self):
        self.assertIn("naked_ticks=0", self.play("no_stop", "busy")[-1])

    def test_no_trade_while_the_calendar_cannot_be_read(self):
        self.assertIn("sent=0", self.play("calendar_down")[-1])


if __name__ == "__main__":
    unittest.main()
