"""The cent bot must trade exactly like the tested demo bot, and start only on a correctly sized cent account."""
import re
import unittest

import helpers  # noqa: F401
import test_mt5 as base

CENT = (base.HERE.parent / "mt5" / "StraddleGridCent.mq5").read_text(encoding="utf-8")
MARK = "//--- saved state"


class SameLogicTest(unittest.TestCase):
    def test_trading_code_is_identical_to_the_demo_bot(self):
        d = base.SOURCE.replace("StraddleGridDemo", "StraddleGridCent").replace('"SGD', '"SGC')
        self.assertEqual(d[d.index(MARK):], CENT[CENT.index(MARK):])

    def test_same_settings_but_its_own_magic_number(self):
        a, b = (dict(re.findall(r"^input\s+\w+\s+(\w+)\s*=\s*([^;]+);", s, flags=re.M)) for s in (base.SOURCE, CENT))
        self.assertNotEqual(a.pop("InpMagic"), b.pop("InpMagic"))
        self.assertEqual(b.pop("InpUsdAsCents"), "false")
        self.assertEqual(a, b)


@unittest.skipUnless(base.VCVARS, "Visual C++ is not installed")
class CentHarnessTest(base.HarnessTest):
    source, currency = CENT, "USC"

    def test_refuses_dollar_accounts(self):
        self.assertEqual(self.play("plain", currency="USD")[1], ["INIT_FAILED placed=0"])

    def test_accepts_other_spelling_of_usc(self):
        self.assertEqual(self.play("plain", currency="USc")[0], self.play("plain")[0])

    def test_refuses_full_size_lots(self):
        self.assertEqual(self.play("full_size_lot")[1], ["INIT_FAILED placed=0"])


if __name__ == "__main__":
    unittest.main()
