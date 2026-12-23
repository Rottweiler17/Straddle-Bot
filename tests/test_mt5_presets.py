"""Each preset file, loaded into the real bot source, must trade like the simulated settings."""
import re
import unittest
from dataclasses import replace

import helpers  # noqa: F401
import test_mt5 as base
from test_mt5_cent import CENT
from straddle.simulator.lot_test import flat
from straddle.simulator.size_test import PICK, rules

FILES = {"Cent_1000": (CENT, 20), "Demo100k_as_Cent1000": (CENT, 20), "USD_1000_or_2000": (base.SOURCE, 1)}


def load(name):
    text = (base.HERE.parent / "mt5" / "presets" / f"{name}.set").read_text()
    return dict(l.split("=") for l in text.splitlines() if l and not l.startswith(";"))


def apply(source, values):
    for k, v in values.items():
        source, n = re.subn(rf"^(input\s+\w+\s+{k}\s*=\s*)[^;]+;", rf"\g<1>{v};", source, flags=re.M)
        assert n == 1, k
    return source


def scaled(k):
    r = rules(*PICK)
    g = replace(r.grid, lots=tuple(round(x * k, 2) for x in r.grid.lots), close=replace(r.grid.close, target=flat(PICK[2] * k)))
    return replace(r, grid=g, max_loss=r.max_loss * k, daily_loss=r.daily_loss * k)


class PresetTest(unittest.TestCase):
    def test_every_input_is_set_and_matches_the_simulated_settings(self):
        for name, (source, k) in FILES.items():
            v, r = load(name), scaled(k)
            self.assertEqual(set(v), set(re.findall(r"^input\s+\w+\s+(\w+)", source, flags=re.M)) - {"group"})
            self.assertEqual([float(v[x]) for x in ("InpLots", "InpLevels", "InpSpacingPct", "InpTarget", "InpMaxLoss", "InpDailyLoss",
                                                    "InpRestartSec", "InpPauseBars", "InpSpikeMultiple", "InpSpikePeriod")],
                             [r.grid.lots[0], len(r.grid.lots), r.grid.spacing_pct, r.grid.close.target.at(0), r.max_loss, r.daily_loss,
                              r.grid.restart_s, r.grid.pause_bars, r.grid.close.spike_multiple, r.grid.close.spike_period])
            self.assertEqual(v["InpSpikeGuard"], "true")


@unittest.skipUnless(base.VCVARS, "Visual C++ is not installed")
class CentPresetHarness(base.HarnessTest):
    source, currency = apply(CENT, load("Cent_1000")), "USC"
    rules, min_grids, orders, cents = scaled(20), 3, 10, .1

    def test_refuses_dollar_accounts(self):
        self.assertEqual(self.play("plain", currency="USD")[1], ["INIT_FAILED placed=0"])


class RehearsalPresetHarness(CentPresetHarness):
    source, currency = apply(CENT, load("Demo100k_as_Cent1000")), "USD"

    def test_refuses_dollar_accounts(self):
        self.assertEqual(self.play("plain", currency="EUR")[1], ["INIT_FAILED placed=0"])


class DollarPresetHarness(CentPresetHarness):
    source, currency = apply(base.SOURCE, load("USD_1000_or_2000")), "USD"
    rules, cents = scaled(1), .03

    def test_refuses_dollar_accounts(self):
        self.assertEqual(self.play("plain", currency="USC")[1], ["INIT_FAILED placed=0"])


if __name__ == "__main__":
    # The base class tests run from their own file; here only the preset classes.
    t = unittest.defaultTestLoader
    s = unittest.TestSuite(t.loadTestsFromTestCase(c) for c in (PresetTest, CentPresetHarness, RehearsalPresetHarness, DollarPresetHarness))
    raise SystemExit(not unittest.TextTestRunner().run(s).wasSuccessful())
