"""Does stopping around high-impact US news help? Same runs with and without a 20-minute window on each side."""
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .. import config as C, market
from ..reporting import table
from . import data, lot_test as L
from .engine import DAY, Engine
from .execution import ms
from .size_test import FILL, LO, PICK, DayBot, rules

BEFORE, AFTER = 20, 20                                        # minutes
# Dates from bls.gov, bea.gov, census.gov and federalreserve.gov. Clock times are those of the price data: 8:30 New York is
# 15:30 or 16:30, read from the jump at each release. ISM surveys and speeches are missing: no dates could be confirmed.
EVENTS = {
    "2026-10-14 16:30": "CPI", "2026-10-15 16:30": "PPI, retail sales", "2026-10-27 15:30": "durable goods",
    "2026-10-28 21:00": "Fed decision", "2026-10-28 21:30": "Fed press conference", "2026-10-29 15:30": "GDP, PCE",
    "2026-11-03 18:00": "job openings", "2026-11-06 16:30": "jobs report", "2026-11-10 16:30": "CPI", "2026-11-13 15:30": "PPI",
    "2026-11-17 15:30": "retail sales", "2026-11-18 21:00": "Fed minutes", "2026-11-25 15:30": "GDP, PCE, durable goods",
    "2026-12-01 17:00": "job openings", "2026-12-04 15:30": "jobs report", "2026-12-09 21:00": "Fed decision",
    "2026-12-09 21:30": "Fed press conference", "2026-12-10 15:30": "CPI", "2026-12-15 15:30": "PPI", "2026-12-16 15:30": "retail sales",
}


def windows(before=BEFORE, after=AFTER):
    """Merged (start, end) spans in ms."""
    out = []
    for t in sorted(ms(pd.Timestamp(x)) for x in EVENTS):
        a, b = t - before * 60_000, t + after * 60_000
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    return tuple(out)


def _run(T, B, A, ratio, a, b, news):
    e = Engine(T, B, A, L.START, FILL)
    s = DayBot(rules(*PICK), ratio, *{"off": (), "close all": (windows(), True), "no new grids": (windows(), False)}[news])
    e.run(s, pd.Timestamp(int(a), unit="ms"), pd.Timestamp(int(b), unit="ms"))
    r = [c["reason"] for c in s.cycles]
    return {"start": pd.Timestamp(int(a), unit="ms"), "news filter": news, "pnl": e.equity() - L.START, "drop": e.max_dd[0],
            "spike": r.count("SPIKE"), "loss": r.count("MAX LOSS") + r.count("DAY LIMIT"), "news": r.count("NEWS"),
            "news_net": sum(c["net"] for c in s.cycles if c["reason"] == "NEWS")}


def _job(a):
    source, lo, hi, part, parts = a
    T, B, A = L._market(source, lo, hi)
    A = np.asarray(A) + .10
    ratio = np.load(L._ratio_file(source, lo), mmap_mode="r")
    if source == "ticks":
        spans = [(t, t + L.DAYS * DAY) for t in L.starts(T, lo, hi, 6)]
    else:
        spans = [(lo + h * L.HOUR, hi) for h in range(0, 48, 6)]
    return pd.DataFrame([dict(_run(T, B, A, ratio, x, y, n), source=source) for x, y in spans[part::parts] for n in ("off", "close all", "no new grids")])


def main():
    t0 = time.time()
    T, _, _ = data.load_cached_ticks()
    lo, hi = ms(LO), ms(market.load_m1(C.M1_CSV).index[-1])
    spans = [("ticks", a, b) for a, b in data.tick_windows(T)] + [("OHLC", lo, hi), ("OLHC", lo, hi)]
    try:
        with ProcessPoolExecutor(1) as pool:
            list(pool.map(L._save_ratio, *zip(*spans)))
        with ProcessPoolExecutor(2) as pool:
            x = pd.concat(pool.map(_job, [(*s, k, 2) for s in spans for k in range(2)]), ignore_index=True)
    finally:
        for s, a, _ in spans:
            L._ratio_file(s, a).unlink(missing_ok=True)
    x.to_csv(C.PROCESSED / "news_runs.csv", index=False)
    name = {"ticks": "real ticks, one-week runs", "OHLC": "minute bars, 10 weeks, path A", "OLHC": "minute bars, 10 weeks, path B"}
    s = x.assign(data=x.source.map(name)).groupby(["data", "news filter"]).agg(**{
        "runs": ("pnl", "size"), "mean P/L": ("pnl", "mean"), "worst P/L": ("pnl", "min"), "best P/L": ("pnl", "max"), "largest drop": ("drop", "max"),
        "spike closes": ("spike", "mean"), "loss-limit closes": ("loss", "mean"), "news closes": ("news", "mean"),
        "P/L of news closes": ("news_net", "mean")}).round(1).reset_index()
    (C.REPORTS / "news_filter.md").write_text("\n".join([
        "# News filter: 20 minutes before to 20 minutes after\n",
        "Preset settings (0.30%, 5 levels), dollars per 0.01 lots; multiply by $0.20 for the cent preset. "
        "`close all`: at the start of a window the bot closes its trades, deletes its orders and waits. "
        "`no new grids`: a grid that already holds trades carries on; one with no trades is removed.\n",
        "Only dates confirmed on official sites are used. ISM surveys and speeches are missing. One 10-week period and overlapping runs: "
        "small differences are noise.\n", table(s), "## Releases used (price-data clock)\n",
        table(pd.DataFrame(list(EVENTS.items()), columns=["time", "release"]))]), encoding="utf-8")
    print(s.to_string(), f"\n{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
