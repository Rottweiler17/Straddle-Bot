"""The cent bot must trade exactly like the tested demo bot, and start only on a correctly sized cent account."""
import re
import unittest

import helpers  # noqa: F401
import test_mt5 as base

CENT = (base.HERE.parent / "mt5" / "StraddleGridCent.mq5").read_text(encoding="utf-8")
MARK = "//--- saved state"


class SameLogicTest(unittest.TestCase):
    def test_trading_code_is_identical_to_the_demo_bot_apart_from_news_lines(self):
        d = base.SOURCE.replace("StraddleGridDemo", "StraddleGridCent").replace('"SGD', '"SGC')
        cent = "".join(l for l in CENT[CENT.index(MARK):].splitlines(True) if not l.rstrip().endswith("// news"))
        self.assertEqual(d[d.index(MARK):], cent)

    def test_same_settings_but_its_own_magic_number(self):
        a, b = (dict(re.findall(r"^input\s+\w+\s+(\w+)\s*=\s*([^;]+);", s, flags=re.M)) for s in (base.SOURCE, CENT))
        self.assertNotEqual(a.pop("InpMagic"), b.pop("InpMagic"))
        extra = {k: b.pop(k) for k in ("InpUsdAsCents", "InpNewsFilter", "InpNewsBefore", "InpNewsAfter", "InpNewsCloseAll")}
        self.assertEqual(list(extra.values()), ["false", "true", "20", "20", "false"])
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
