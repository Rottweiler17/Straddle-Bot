"""What a cent account changes: the same trades in units 100 times smaller, usually without commission but with a wider spread."""
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .. import config as C
from ..reporting import table
from . import data, lot_test as L
from .bot import DEMO, Bot
from .engine import Engine
from .execution import Execution

EXTRA = (0.0, .10, .20, .30)                                  # dollars per ounce added to the recorded spread
FILL = Execution(stop_fill=L.flat("market"), commission_per_lot=L.flat(0.0), latency_ms=300, slippage=.05)
DEPOSITS = (25, 50, 100, 250)                                 # real dollars


def _job(a):
    lo, hi, part, parts = a
    T, B, A = L._market("ticks", lo, hi)
    ratio = np.load(L._ratio_file("ticks", lo), mmap_mode="r")
    out = []
    for w in EXTRA:
        A2 = np.asarray(A) + w
        for t0 in L.starts(T, lo, hi, 6)[part::parts]:
            e = Engine(T, B, A2, L.START, FILL)
            e.run(Bot(DEMO, ratio), pd.Timestamp(int(t0), unit="ms"), pd.Timestamp(int(t0) + L.DAYS * 24 * L.HOUR, unit="ms"))
            out.append({"extra": w, "start": pd.Timestamp(int(t0), unit="ms"), "pnl": e.equity() - L.START,
                        "drop": L.START - e.min_equity[0], "spread": float(np.median(A2 - B))})
    return pd.DataFrame(out)


def main():
    t0 = time.time()
    T, _, _ = data.load_cached_ticks()
    w = data.tick_windows(T)
    try:
        with ProcessPoolExecutor(1) as pool:
            list(pool.map(L._save_ratio, *zip(*[("ticks", a, b) for a, b in w])))
        with ProcessPoolExecutor(2) as pool:                  # each worker holds a widened copy of the ask prices
            x = pd.concat(pool.map(_job, [(a, b, k, 2) for a, b in w for k in range(2)]), ignore_index=True)
    finally:
        for a, _ in w:
            L._ratio_file("ticks", a).unlink(missing_ok=True)
    x.to_csv(C.PROCESSED / "cent_runs.csv", index=False)
    s = x.groupby("extra").apply(lambda d: pd.Series({
        "typical spread $/oz": d.spread.median(), "runs": len(d), "mean week (cents)": d.pnl.mean(),
        "median week (cents)": d.pnl.median(), "winning weeks %": 100 * (d.pnl > 0).mean(),
        "largest drop (cents)": d["drop"].max()}).round(2)).reset_index().rename(columns={"extra": "added spread $/oz"})
    worst = x["drop"].max()
    dep = pd.DataFrame([{"real deposit": f"${d}", "balance shown": f"{d * 100:,} cents", "same risk as a dollar account of": f"${d * 100:,}",
                         "largest simulated one-week drop": f"${worst / 100:.2f}", "share of deposit %": round(worst / d, 1)} for d in DEPOSITS])
    (C.REPORTS / "cent_account.md").write_text("\n".join([
        "# Cent account\n",
        "On a cent account 0.01 lots trades 1/100 of the gold it does on a standard account, and the balance is shown in cents. "
        "The numbers on screen are the same; the money is 100 times smaller. It does not change the strategy's odds.\n",
        "Simulated weeks on real ticks: 0.01 lots, limits of 100 and 150 cents, no commission, $0.05/oz slippage. "
        "Cent accounts often have wider spreads, so several are tested. Runs overlap, so small differences are noise.\n",
        "## Effect of the spread\n", table(s), "## Size of the drop against the deposit\n",
        "Uses the largest drop in any run above. Losses over several weeks can add up to more.\n", table(dep)]), encoding="utf-8")
    print(s.to_string(), "\n", dep.to_string(), f"\n{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
