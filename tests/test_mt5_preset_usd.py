"""The dollar preset in the demo bot, against the simulated settings."""
import unittest

import helpers  # noqa: F401
import test_mt5 as base
from test_mt5_presets import apply, load, scaled


@unittest.skipUnless(base.VCVARS, "Visual C++ is not installed")
class DollarPresetHarness(base.HarnessTest):
    source, currency = apply(base.SOURCE, load("USD_1000_or_2000")), "USD"
    rules, min_grids, orders, cents = scaled(1), 3, 10, .03

    def test_refuses_cent_accounts(self):
        self.assertEqual(self.play("plain", currency="USC")[1], ["INIT_FAILED placed=0"])


if __name__ == "__main__":
    unittest.main()
