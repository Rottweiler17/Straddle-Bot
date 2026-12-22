"""Loss limits for the user's bot at fixed 0.01 lots, over the same week-long runs as the lot-size test."""
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

from .. import config as C, market
from ..reporting import table
from . import data, lot_test as L
from .bot import Bot, BotRules, _grid
from .engine import Engine
from .execution import ms

LIMITS = ((0, 0), (25, 0), (50, 0), (100, 0), (0, 50), (0, 100), (25, 50), (50, 100), (100, 150))


def _job(a):
    source, lo, hi, every, part, parts = a
    T, B, A = L._market(source, lo, hi)
    ratio = np.load(L._ratio_file(source, lo), mmap_mode="r")
    out = []
    for t0 in L.starts(T, lo, hi, every)[part::parts]:
        for guard in (True, False):
            g = _grid()
            g = replace(g, close=replace(g.close, spike_multiple=4.0 if guard else 0))
            for m, d in LIMITS:
                e = Engine(T, B, A, L.START, L.FILLS["pessimistic"])
                s = Bot(BotRules(g, m, d), ratio)
                e.run(s, pd.Timestamp(int(t0), unit="ms"), pd.Timestamp(int(t0) + L.DAYS * DAY_MS, unit="ms"))
                r = [c["reason"] for c in s.cycles]
                out.append({"data": "ticks" if source == "ticks" else "M1", "start": pd.Timestamp(int(t0), unit="ms"),
                            "guard": "on" if guard else "off", "max_loss": m, "daily_loss": d, "pnl": e.equity() - L.START,
                            "worst_drop": L.START - e.min_equity[0], "max_dd": e.max_dd[0], "max_net_lots": e.max_net,
                            "worst_cycle": min((c["net"] for c in s.cycles), default=0), "limit_hits": r.count("MAX LOSS"),
                            "day_stops": r.count("DAY LIMIT")})
    return pd.DataFrame(out)


DAY_MS = 86_400_000


def main():
    t0 = time.time()
    T, _, _ = data.load_cached_ticks()
    jobs = [("ticks", a, b, 6, k, 6) for a, b in data.tick_windows(T) for k in range(6)]
    m1 = market.load_m1(C.M1_CSV)
    lo, hi = ms(max(m1.index[0], pd.Timestamp("2026-10-09"))), ms(m1.index[-1])
    jobs += [(p, lo, hi, 24, k, 2) for p in ("OHLC", "OLHC") for k in range(2)]
    spans = sorted({j[:3] for j in jobs})
    try:
        with ProcessPoolExecutor(1) as pool:
            list(pool.map(L._save_ratio, *zip(*spans)))
        with ProcessPoolExecutor(3) as pool:
            x = pd.concat(pool.map(_job, jobs), ignore_index=True)
    finally:
        for src, a, _ in spans:
            L._ratio_file(src, a).unlink(missing_ok=True)
    x.to_csv(C.PROCESSED / "limit_runs.csv", index=False)
    s = x.groupby(["data", "guard", "max_loss", "daily_loss"]).apply(lambda d: pd.Series({
        "runs": len(d), "mean P/L": d.pnl.mean(), "median P/L": d.pnl.median(), "worst P/L": d.pnl.min(),
        "winning weeks %": 100 * (d.pnl > 0).mean(), "median worst drop": d.worst_drop.median(),
        "95% worst drop": d.worst_drop.quantile(.95), "largest drop": d.worst_drop.max(), "worst grid": d.worst_cycle.min(),
        "max-loss closes / week": d.limit_hits.mean(), "day stops / week": d.day_stops.mean()}).round(1)).reset_index()
    (C.REPORTS / "loss_limits.md").write_text("\n".join([
        "# Loss limits at fixed 0.01 lots\n",
        "Week-long simulated runs with pessimistic fills, $6 target. Dollars. 0 = limit off. Runs overlap, so small "
        "differences are noise. Limits are for survival; no setting here is evidence of profit.\n",
        "## Real ticks\n", table(s[s.data == "ticks"].drop(columns="data")),
        "## Minute bars Oct 9 - Dec 22 (approximate)\n", table(s[s.data == "M1"].drop(columns="data"))]), encoding="utf-8")
    print(s.to_string(), f"\n{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
