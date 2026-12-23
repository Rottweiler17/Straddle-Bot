"""Do other grid settings do better, and what do days, weeks and months look like?

Settings are picked on the first half of the minute-bar data and judged on the second half. All amounts are per
0.01 lots with a 100 oz contract; doubling lots, target and limits together doubles every amount.
"""
import itertools
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd

from .. import config as C, market
from ..reporting import table
from . import data, lot_test as L
from .bot import Bot, BotRules, _grid
from .engine import DAY, Engine
from .execution import Execution, Schedule, ms

FILL = Execution(stop_fill=L.flat("market"), commission_per_lot=L.flat(0.0), latency_ms=300, slippage=.05)
COSTS = {"cent": (.10, 0.0), "wide": (.30, 0.0), "commission": (0.0, 9.0)}   # added spread $/oz, commission $ per 100 oz lot, round trip
LO, MID = pd.Timestamp("2026-10-09"), pd.Timestamp("2026-11-16")
BASE = (.125, 10, 6.0, 100.0)                                 # spacing %, levels, target, maximum loss
PICK = (.30, 5, 40.0, 200.0)                                  # best on the first half (10 levels tie; 5 hold less gold)
NEAR = [(a, 5, b, c) for a in (.25, .30, .35, .40) for b in (30.0, 40.0, 50.0) for c in (150.0, 200.0, 300.0)]
GRID = list(itertools.product((.08, .125, .20, .30), (5, 10), (6.0, 15.0, 40.0), (50.0, 100.0, 200.0)))


class DayBot(Bot):
    """Also records equity at the first quote of each day."""

    def __init__(self, rules, ratio, *news):
        super().__init__(rules, ratio, *news)
        self.days = {}

    def _new_day(self, t, equity):
        self.days.setdefault(t // DAY, equity)
        super()._new_day(t, equity)


def rules(spacing, levels, target, max_loss):
    g = _grid()
    return BotRules(replace(g, spacing_pct=spacing, lots=(.01,) * levels, close=replace(g.close, target=L.flat(target))),
                    max_loss, 1.5 * max_loss)


def _job(a):
    path, configs, offsets, cost = a
    m1 = market.load_m1(C.M1_CSV)
    lo, hi = ms(LO), ms(m1.index[-1])
    T, B, A = L._market(path, lo, hi)
    A = A + COSTS[cost][0]
    fill = replace(FILL, commission_per_lot=L.flat(COSTS[cost][1]))
    ratio = np.load(L._ratio_file(path, lo), mmap_mode="r")
    out = []
    for c in configs:
        for h in offsets:
            e = Engine(T, B, A, L.START, fill)
            s = DayBot(rules(*c), ratio)
            e.run(s, LO + pd.Timedelta(hours=h), pd.Timestamp(hi, unit="ms"))
            s.days[hi // DAY + 1] = e.equity()
            d = pd.Series(s.days).sort_index()
            out.append(pd.DataFrame({"day": pd.to_datetime(d.index[:-1], unit="D"), "pnl": np.diff(d.values), "path": path, "offset": h, "cost": cost,
                                     "spacing": c[0], "levels": c[1], "target": c[2], "max_loss": c[3],
                                     "max_dd": e.max_dd[0], "grids": len(s.cycles)}))
    return pd.concat(out)


def simulate(configs, offsets, parts, costs=("cent",)):
    lo = ms(LO)
    hi = ms(market.load_m1(C.M1_CSV).index[-1])
    paths = ("OHLC", "OLHC")
    try:
        with ProcessPoolExecutor(1) as pool:
            list(pool.map(L._save_ratio, paths, (lo, lo), (hi, hi)))
        jobs = [(p, configs[k::parts], o, c) for c in costs for p in paths for k in range(parts) for o in offsets]
        with ProcessPoolExecutor(3) as pool:
            return pd.concat(pool.map(_job, jobs), ignore_index=True)
    finally:
        for p in paths:
            L._ratio_file(p, lo).unlink(missing_ok=True)


def _tick_job(a):
    """Week-long runs on real ticks, old and new settings from the same start times."""
    lo, hi, part, parts = a
    T, B, A = L._market("ticks", lo, hi)
    ratio = np.load(L._ratio_file("ticks", lo), mmap_mode="r")
    out = []
    for cost, (extra, com) in COSTS.items():
        A2 = np.asarray(A) + extra
        for t0 in L.starts(T, lo, hi, 6)[part::parts]:
            for c in (BASE, PICK):
                e = Engine(T, B, A2, L.START, replace(FILL, commission_per_lot=L.flat(com)))
                e.run(Bot(rules(*c), ratio), pd.Timestamp(int(t0), unit="ms"), pd.Timestamp(int(t0) + L.DAYS * DAY, unit="ms"))
                out.append({"cost": cost, "start": pd.Timestamp(int(t0), unit="ms"), "settings": "old" if c == BASE else "new",
                            "pnl": e.equity() - L.START, "drop": L.START - e.min_equity[0]})
    return pd.DataFrame(out)


def ticks():
    T, _, _ = data.load_cached_ticks()
    w = data.tick_windows(T)
    try:
        with ProcessPoolExecutor(1) as pool:
            list(pool.map(L._save_ratio, *zip(*[("ticks", a, b) for a, b in w])))
        with ProcessPoolExecutor(2) as pool:
            return pd.concat(pool.map(_tick_job, [(a, b, k, 2) for a, b in w for k in range(2)]), ignore_index=True)
    finally:
        for a, _ in w:
            L._ratio_file("ticks", a).unlink(missing_ok=True)


STEPS = {
    "sweep": lambda: simulate(GRID, [[0, 7]], 3),
    "near": lambda: simulate(NEAR, [[0, 7]], 3),
    "final": lambda: simulate([BASE, PICK], [[0, 3, 6, 9], [12, 15, 18, 21]], 1, tuple(COSTS)),
    "ticks": ticks,
}

def halves(x, keys):
    x = x.assign(half=np.where(pd.to_datetime(x.day) < MID, "first half", "second half"))
    s = x.groupby(keys + ["path", "offset", "half"]).pnl.sum().unstack().groupby(keys).mean()
    s["largest drop"] = x.groupby(keys).max_dd.max()
    return s.round(0).reset_index()


def windows(x):
    out = []
    for days, name in ((1, "day"), (7, "week"), (28, "4 weeks")):
        v = []
        for _, g in x.groupby(["cost", "path", "offset"]):
            s = g.set_index(pd.to_datetime(g.day)).pnl.reindex(pd.date_range(LO, x.day.max())).fillna(0)
            v.append(s[s.index.dayofweek < 5] if days == 1 else s.rolling(days).sum().dropna())
        v = pd.concat(v)
        out.append({"period": name, "mean": v.mean(), "worst": v.min(), "lower quarter": v.quantile(.25), "median": v.median(),
                    "upper quarter": v.quantile(.75), "best": v.max(), "winning %": 100 * (v > 0).mean()})
    return pd.DataFrame(out).round(1)


def write():
    x = {k: pd.read_csv(C.PROCESSED / f"size_{k}.csv") for k in STEPS}
    s = halves(x["sweep"], ["spacing", "levels", "target", "max_loss"]).sort_values("first half", ascending=False)
    t = x["ticks"].groupby(["cost", "settings"]).apply(lambda d: pd.Series({
        "runs": len(d), "mean week": d.pnl.mean(), "median week": d.pnl.median(), "worst week": d.pnl.min(), "best week": d.pnl.max(),
        "winning %": 100 * (d.pnl > 0).mean(), "largest drop": d["drop"].max()})).round(1).reset_index()
    f = x["final"]
    (C.REPORTS / "settings_and_sizes.md").write_text("\n".join([
        "# Other settings, and profit/loss ranges\n",
        "Dollars per 0.01 lots (1 oz per level). For the cent preset (0.20 cent lots) multiply by $0.20.\n",
        "**Verdict: UNPROVEN.** The new settings won in both halves of the minute-bar data but lost slightly on average on real ticks. "
        "Real ticks cover fewer days, but their path is real; inside minute bars it is assumed.\n",
        f"New settings: {PICK[0]}% spacing, {PICK[1]} levels, ${PICK[2]:.0f} target, ${PICK[3]:.0f} maximum loss, ${1.5 * PICK[3]:.0f} daily limit.\n",
        "## Real ticks, week-long runs\n", table(t),
        "## Minute bars Oct 9 - Dec 22, new settings\n", table(windows(f[f.spacing == PICK[0]])),
        "All windows come from one 10-week period and overlap heavily, so '100% winning' four-week windows are not a forecast.\n",
        "## Minute bars, old settings\n", table(windows(f[f.spacing == BASE[0]])),
        f"## Search: {len(GRID)} settings\n",
        f"Correlation between the halves: {s['first half'].corr(s['second half']):.2f}. Near zero means a good first half says little "
        "about the second.\n", table(s.head(12)),
        "## Neighbours of the new settings (5 levels)\n", table(halves(x["near"], ["spacing", "target", "max_loss"]))]), encoding="utf-8")


def main(steps=()):
    for step in steps or STEPS:
        t = time.time()
        STEPS[step]().to_csv(C.PROCESSED / f"size_{step}.csv", index=False)
        print(step, f"{time.time() - t:.0f}s")
    write()
