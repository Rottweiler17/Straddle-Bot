"""Original lots against fixed lots: the same week-long runs from many start times, judged by survival first.

Every rule works in cash, so a run does not depend on the starting balance. One run therefore answers
"would $X have survived?" for any X: it is ruined if equity ever falls X below its start.
"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .. import config as C, market
from ..reporting import table
from . import data
from .candidate import CloseRules, GridEA, GridRules, spike_ratio
from .engine import Engine
from .execution import Execution, Schedule, ms

DAYS = 7                                                      # each run spans one full week, weekend included
HOUR = 3_600_000
BALANCES = (500, 1000, 2000, 5000)
START = 1_000_000.0                                           # nominal, so that nothing depends on it
flat = lambda x: Schedule((("2026-10-01", x),))

LOTS = {"original": GridRules().lots, "0.01": (.01,) * 10, "0.02": (.02,) * 10, "0.03": (.03,) * 10}
FILLS = {
    "as recorded": Execution(),
    "pessimistic": Execution(stop_fill=flat("market"), commission_per_lot=flat(9.0), latency_ms=300, slippage=.05),
}


def rules(lots, guard):
    return GridRules(close=CloseRules(target=flat(6.0), spike_multiple=4.0 if guard else 0), lots=LOTS[lots])


def starts(T, lo, hi, every):
    """Start times on a fixed grid where the market is open and a full week of data follows."""
    t = np.arange(-(-lo // (every * HOUR)) * every * HOUR, hi - DAYS * 24 * HOUR + 1, every * HOUR)
    k = np.minimum(np.searchsorted(T, t), len(T) - 1)
    return t[(T[k] - t) < 5 * 60_000]


def one(T, B, A, ratio, t0, lots, guard, fills):
    e = Engine(T, B, A, START, FILLS[fills])
    s = GridEA(rules(lots, guard), ratio)
    e.run(s, pd.Timestamp(int(t0), unit="ms"), pd.Timestamp(int(t0) + DAYS * 24 * HOUR, unit="ms"))
    return {"start": pd.Timestamp(int(t0), unit="ms"), "lots": lots, "guard": guard, "fills": fills,
            "pnl": round(e.equity() - START, 2), "worst_drop": round(START - e.min_equity[0], 2),
            "max_dd": round(e.max_dd[0], 2), "cycles": len(s.cycles),
            "worst_cycle": min((c["net"] for c in s.cycles), default=0.0), "max_net_lots": e.max_net,
            "max_gross_lots": e.max_gross}


def smooth(T, B, A, steps=15):
    """Walk between the four prices of each minute bar in small steps.

    Without this, price teleports from open to high to low: stops filled "at market" are charged slippage
    that never happened, and profit targets are overshot. Gaps between bars are real and stay.
    """
    f = np.arange(steps) / steps
    out = []
    for x in (T, B, A):
        x = np.asarray(x, float).reshape(-1, 4)
        legs = x[:, :3, None] + (x[:, 1:] - x[:, :3])[:, :, None] * f
        out.append(np.column_stack([legs.reshape(len(x), -1), x[:, 3]]).ravel())
    return out[0].astype("i8"), out[1].round(3), out[2].round(3)


def _market(source, lo, hi):
    X = data.load_cached_ticks() if source == "ticks" else smooth(*data.ticks_from_m1(market.load_m1(C.M1_CSV), source))
    i, j = np.searchsorted(X[0], [lo, hi + 1])
    return [x[i:j] for x in X]


def _ratio_file(source, lo):
    return C.PROCESSED / f"tmp_ratio_{source}_{lo}.npy"


def _save_ratio(source, lo, hi):
    """Built once and shared by the workers through the disk cache: too large to hold in each of them."""
    T, B, _ = _market(source, lo, hi)
    np.save(_ratio_file(source, lo), spike_ratio(T, B, market.load_m1(C.M1_CSV), 50).astype("f4"))


def _job(a):
    source, lo, hi, every, part, parts, configs = a
    T, B, A = _market(source, lo, hi)
    ratio = np.load(_ratio_file(source, lo), mmap_mode="r")
    return pd.DataFrame([dict(one(T, B, A, ratio, t0, *c), source=source)
                         for t0 in starts(T, lo, hi, every)[part::parts] for c in configs])


def run(every_ticks=4, every_m1=12):
    configs = [(l, g, f) for l in LOTS for g in (True, False) for f in FILLS]
    T, _, _ = data.load_cached_ticks()
    jobs = [("ticks", a, b, every_ticks, k, 6, configs) for a, b in data.tick_windows(T) for k in range(6)]
    m1 = market.load_m1(C.M1_CSV)
    lo, hi = ms(max(m1.index[0], pd.Timestamp("2026-10-09"))), ms(m1.index[-1])    # leave 50 bars of warm-up
    jobs += [(p, lo, hi, every_m1, k, 3, configs) for p in ("OHLC", "OLHC") for k in range(3)]
    spans = sorted({j[:3] for j in jobs})
    try:
        with ProcessPoolExecutor(1) as pool:                  # one at a time; a child process returns its memory
            list(pool.map(_save_ratio, *zip(*spans)))
        with ProcessPoolExecutor(3) as pool:
            x = pd.concat(pool.map(_job, jobs), ignore_index=True)
    finally:
        for src, a, _ in spans:
            _ratio_file(src, a).unlink(missing_ok=True)
    # Twice the lots with twice the target is the 0.01 run with every amount doubled.
    base = x[x.lots == "0.01"]
    for k in (2, 3):
        y = base.copy()
        cols = ["pnl", "worst_drop", "max_dd", "worst_cycle", "max_net_lots", "max_gross_lots"]
        y[cols] = (y[cols] * k).round(2)
        x = pd.concat([x, y.assign(lots=f"0.0{k}, target ${6 * k}")], ignore_index=True)
    return x


def summary(x):
    r = {"runs": len(x), "median P/L": x.pnl.median(), "mean P/L": x.pnl.mean(), "worst P/L": x.pnl.min(),
         "winning weeks %": 100 * (x.pnl > 0).mean(), "median worst drop": x.worst_drop.median(),
         "95% worst drop": x.worst_drop.quantile(.95), "largest drop": x.worst_drop.max(),
         "max net lots": x.max_net_lots.max()}
    for b in BALANCES:
        r[f"${b} wiped out %"] = 100 * (x.worst_drop >= b).mean()
    return pd.Series({k: round(float(v), 2 if "lots" in k else 1) for k, v in r.items()})


def write(x, s):
    s = s.reset_index()
    s["guard"] = s.guard.map({True: "on", False: "off"})
    part = lambda d, f: table(s[(s.data == d) & (s.fills == f)].drop(columns=["data", "fills"]))
    w = x[x.fills == "pessimistic"].copy()
    w["week"] = w.start.dt.to_period("W").dt.start_time.dt.strftime("%b %d")
    w["first"] = w.start.dt.to_period("W").dt.start_time
    wk = w[w.data == "M1"].groupby(["first", "week", "lots"]).pnl.median().unstack().round(0).reset_index().drop(columns="first")
    a = x[x.data == "ticks"].merge(x[x.source == "OHLC"], on=["start", "lots", "guard", "fills"])
    agree = a.groupby("lots").apply(lambda d: pd.Series({"paired runs": len(d), "correlation of P/L": d.pnl_x.corr(d.pnl_y),
        "median P/L ticks": d.pnl_x.median(), "median P/L M1": d.pnl_y.median()})).round(2).reset_index()
    (C.REPORTS / "lot_sizes.md").write_text("\n".join([
        "# Lot-size comparison\n",
        f"Each run trades the candidate rules for {DAYS} days. Amounts are dollars. `wiped out` is the share of runs whose equity "
        "fell by that balance. `worst drop` is measured from the starting balance.\n",
        "Limits: runs overlap, so there are far fewer independent samples than runs. Margin calls are not modelled, so real "
        "survival is worse. The pause after a spike (`guard` on) is a placeholder length. The target is $6 unless stated.\n",
        "`pessimistic`: stops fill at the market price, $9 per lot commission throughout, 0.3 s close delay, $0.05/oz slippage "
        "on every fill.\n",
        "## Real ticks, pessimistic fills\n", part("ticks", "pessimistic"),
        "## Real ticks, fills and costs as recorded\n", part("ticks", "as recorded"),
        "## Minute bars Oct 9 - Dec 22, pessimistic fills\n",
        "Longer coverage, but the path inside each minute is assumed (both orders run). Approximate only.\n",
        part("M1", "pessimistic"), "## Minute bars, fills and costs as recorded\n", part("M1", "as recorded"),
        "## Median P/L by starting week (minute bars, pessimistic, guard on and off)\n", table(wk),
        "## Do minute bars reproduce tick runs?\n",
        "Same start, same rules. A low correlation means single runs are close to chance.\n", table(agree)]), encoding="utf-8")


def main():
    t0 = time.time()
    x = run()
    x.to_csv(C.PROCESSED / "lot_runs.csv", index=False)
    x["data"] = np.where(x.source == "ticks", "ticks", "M1")
    s = x.groupby(["data", "fills", "guard", "lots"]).apply(summary)
    s.to_csv(C.PROCESSED / "lot_summary.csv")
    write(x, s)
    print(s.to_string(), f"\n{time.time() - t0:.0f}s")
    return x, s


if __name__ == "__main__":
    main()
