"""Our own trailing straddle: search on the first half of the minute data, judge on the second half and on real ticks."""
import glob
import itertools
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config as C, market
from ..reporting import table
from . import data, lot_test as L
from .news_test import windows

HERE = Path(__file__).parent
WORK = C.PROCESSED / "trail"
MID = pd.Timestamp("2026-11-16")
SLIP = .05                                                    # $/oz against us on every fill, on top of the spread
GRID = list(itertools.product((0, 1), (1, 2, 3, 5), (1, 2, 4), (.5, 1, 2, 4, 8, 16)[:4] + (8,), (0, 1)))
VCVARS = r"C:\Program Files*\Microsoft Visual Studio\2022\*\VC\Auxiliary\Build\vcvars64.bat"


def build():
    WORK.mkdir(parents=True, exist_ok=True)
    exe, src = WORK / "trail_sim.exe", HERE / "trail_sim.cpp"
    if not exe.exists() or exe.stat().st_mtime < src.stat().st_mtime:
        bat = WORK / "b.bat"
        bat.write_text(f'@call "{glob.glob(VCVARS)[0]}" >nul 2>&1\n@cl /nologo /O2 /EHsc /std:c++17 "{src}" /Fe:"{exe}" /Fo:"{WORK / "s.obj"}"\n')
        r = subprocess.run(["cmd", "/c", str(bat)], cwd=WORK, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(r.stdout + r.stderr)
    return exe


def save(name, T, B, A):
    r = np.empty(len(T), [("t", "i8"), ("b", "f8"), ("a", "f8")])
    r["t"], r["b"], r["a"] = T, B, A
    r.tofile(WORK / name)


def prepare():
    """Minute bars walked in small steps along both possible paths, and the two clean tick periods."""
    build()
    m1 = market.load_m1(C.M1_CSV)
    m1 = m1[m1.index >= "2026-10-08"]
    for p in ("OHLC", "OLHC"):
        save(f"{p}.bin", *L.smooth(*data.ticks_from_m1(m1, p)))
    T, B, A = data.load_cached_ticks()
    for k, (a, b) in enumerate(data.tick_windows(T)[1:]):      # the first period has quotes that flip by $22 (Nov 10)
        i, j = np.searchsorted(T, [a, b + 1])
        save(f"tick{k}.bin", T[i:j], B[i:j], A[i:j])


def sim(configs, files, slip=SLIP, daily=0, news=(), risk=0, trend=""):
    """Call build() once before using this from several threads."""
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "o.csv"
        text = "\n".join(" ".join(str(v) for v in c) for c in configs)
        r = subprocess.run([str(WORK / "trail_sim.exe"), str(out), str(slip)] + [str(WORK / f) for f in files], input=text, capture_output=True, text=True,
                           env=dict(os.environ, TRAIL_RISK=str(risk), TRAIL_TREND=trend, TRAIL_DAILY=str(daily), TRAIL_NEWS=",".join(f"{a}:{b}" for a, b in news)))
        if r.returncode:
            raise RuntimeError(r.returncode)
        return pd.read_csv(out)


def search(configs):
    """Daily results per 0.01 lots for every design and data source."""
    parts = [(configs[k::3], s) for s in (["OHLC.bin"], ["OLHC.bin"], ["tick0.bin", "tick1.bin"]) for k in range(3)]
    with ThreadPoolExecutor(3) as pool:
        out = list(pool.map(lambda p: sim(*p), parts))
    rows = []
    for (cs, s), x in zip(parts, out):
        x["source"] = "ticks" if len(s) == 2 else s[0][:4]
        rows.append(x.join(pd.DataFrame(cs, columns=["follow", "gap", "stop", "trail", "session"]), on="cfg").drop(columns="cfg"))
    x = pd.concat(rows, ignore_index=True)
    x["day"] = pd.to_datetime(x.day, unit="D")
    x["part"] = np.where(x.source == "ticks", "ticks", np.where(x.day < MID, "fit", "check"))
    return x[x.day >= "2026-10-09"]


KEYS = ["follow", "gap", "stop", "trail", "session"]


def score(x):
    """Mean over both minute paths; quality = mean day / its standard deviation, times 16 (a yearly Sharpe ratio)."""
    g = x.groupby(KEYS + ["part", "source"])
    s = g.agg(net=("pnl", "sum"), mean=("pnl", "mean"), sd=("pnl", "std"), n=("n", "sum"), w=("wins", "sum"))
    s["sharpe"], s["win"] = 16 * s["mean"] / s.sd, 100 * s.w / s.n
    return s.groupby(KEYS + ["part"])[["net", "sharpe", "n", "win"]].mean().unstack("part")


ZOOM = list(itertools.product((0, 1), (1, 1.5, 2, 3, 4), (2, 3, 4, 6, 8), (4, 6, 8, 12, 16), (1,)))


def neighbours(s, column):
    """Average of each design with the designs one step away in gap, stop and trail, so that a lone spike cannot win."""
    v = s[column]
    axes = [sorted({k[a] for k in v.index}) for a in (1, 2, 3)]
    out = {}
    for k in v.index:
        near = [[x for x in ax if abs(ax.index(x) - ax.index(k[a])) <= 1] for a, ax in zip((1, 2, 3), axes)]
        out[k] = np.mean([v[(k[0], g, st, tr, k[4])] for g, st, tr in itertools.product(*near)])
    return pd.Series(out)


def flat_columns(s):
    s.columns = [f"{a}_{b}" for a, b in s.columns]
    return s


PICK = (1, 2, 4, 16, 1)                                       # best neighbourhood average on the first half
FILES = {"M1 path A": ["OHLC.bin"], "M1 path B": ["OLHC.bin"], "ticks": ["tick0.bin", "tick1.bin"]}


def stress():
    """One line per variation of the pick: result per 0.01 lots in each period."""
    h = lambda a, b: PICK[:4] + (a * 100 + b,)
    cases = [("pick", PICK, .05), ("slippage 0.15", PICK, .15), ("slippage 0.30", PICK, .30), ("hours 9-19", h(9, 19), .05), ("hours 11-21", h(11, 21), .05),
             ("hours 10-17", h(10, 17), .05), ("hours 13-20", h(13, 20), .05), ("hours 1-22", h(1, 22), .05), ("opposite side", (2,) + PICK[1:], .05),
             ("the video's idea, scaled", (1, 1, 1.5, .15, 0), .05)]
    cases += [(f"gap {g} stop {st} trail {tr}", (1, g, st, tr, 1), .05) for g, st, tr in ((1.5, 4, 16), (2.5, 4, 16), (2, 3.5, 16), (2, 5, 16), (2, 4, 8), (2, 4, 6), (2, 4, 4))]
    cases = [c + (0, ()) for c in cases] + [("daily limit $100", PICK, .05, 100, ()), ("news filter", PICK, .05, 0, windows()), ("both, as in the bot", PICK, .05, 100, windows())]
    jobs = [(n, c, sl, dl, w, f) for n, c, sl, dl, w in cases for f in FILES]
    with ThreadPoolExecutor(3) as pool:
        out = list(pool.map(lambda j: sim([j[1], j[1]], FILES[j[5]], *j[2:5]).query("cfg == 0"), jobs))
    rows, daily = {}, {}
    for (n, *_, f), x in zip(jobs, out):
        x = x.assign(day=pd.to_datetime(x.day, unit="D")).set_index("day")
        x = x[x.index >= "2026-10-09"]
        r = rows.setdefault(n, {})
        if f == "ticks":
            r["ticks"], r["trades"], r["win %"] = x.pnl.sum(), x.n.sum(), 100 * x.wins.sum() / x.n.sum()
        else:
            r[f"first half {f[-1]}"], r[f"second half {f[-1]}"] = x.pnl[x.index < MID].sum(), x.pnl[x.index >= MID].sum()
        daily[n, f] = x.pnl
    return pd.DataFrame(rows).T.round(1), daily


def luck(p, n=20000, seed=1):
    """Chance that the true daily average is not above zero, by resampling days; and the 90% range of the average."""
    m = np.random.default_rng(seed).choice(p.values, (n, len(p))).mean(1)
    return (m <= 0).mean(), *np.quantile(m, [.05, .95])


def report(s, daily):
    rows = []
    for f in FILES:
        p = daily["both, as in the bot", f]
        for part, q in (("all days", p), ("unseen days", p[p.index >= MID])):
            c, (chance, lo, hi) = q.cumsum(), luck(q)
            rows.append({"data": f, "part": part, "trading days": len(q), "mean day": q.mean(), "90% range low": lo, "90% range high": hi,
                         "chance it is luck %": 100 * chance, "worst day": q.min(), "best day": q.max(),
                         "largest drop": (c.cummax().clip(lower=0) - c).max(), "total without best 3 days": q.sum() - q.nlargest(3).sum()})
    (C.REPORTS / "trailing_straddle.md").write_text("\n".join([
        "# Our own trailing straddle\n",
        "Dollars per 0.01 lots, with the recorded spread plus $0.05/oz slippage on every fill. "
        "Distances are multiples of the average 5-minute range (50 bars).\n",
        "**Superseded by `trailing_straddle_11_years.md`: over 11 years version 1.00 has no proven edge.** On these 10 weeks it made money in every period, but there are few trades, a few large days carry the result, "
        "and moving the trading hours by one hour can turn it into a loss.\n",
        f"Design: entry {PICK[1]}x, stop {PICK[2]}x, trail {PICK[3]}x, entries 10-20h, flat at 23h, daily limit $100, news filter.\n",
        "It was picked by a rule fixed in advance: the best average of neighbouring settings on Oct 9 - Nov 15. 490 designs were tried. "
        "The second half and the real ticks (Nov 26 - Dec 4, Dec 10 - 22) were not used to pick it. The daily limit and the news filter were set afterwards.\n",
        "## How sure is it?\n", table(pd.DataFrame(rows).round(1)),
        "## Attempts to break it\n", table(s.reset_index().rename(columns={"index": "variation"})),
        "A and B are the two possible price paths inside a minute bar. `opposite side` trades the other way at the same moments. "
        "`the video's idea, scaled` shows why tight trailing stops must be judged on real ticks only.\n"]), encoding="utf-8")
    return pd.DataFrame(rows).round(1)


def main(args):
    t = time.time()
    if "prepare" in args:
        prepare()
    build()
    pd.set_option("display.width", 250)
    if "stress" in args:
        s, daily = stress()
        print(s.to_string())
        print(report(s, daily).to_string())
        print(f"{time.time() - t:.0f}s")
        return
    for name, grid in (("search", GRID), ("zoom", ZOOM)):
        x = search(grid)
        x.to_csv(C.PROCESSED / f"trail_{name}.csv", index=False)
        s = flat_columns(score(x))
        print(name, len(s), "designs; rank correlation of first half with second half", round(s.sharpe_fit.corr(s.sharpe_check, method="spearman"), 2),
              "and with ticks", round(s.sharpe_fit.corr(s.sharpe_ticks, method="spearman"), 2))
    s["near_fit"] = neighbours(s, "sharpe_fit")
    print(s.sort_values("near_fit", ascending=False).round(1).head(20).to_string())
    print("designs with a profit: fit %d, check %d, ticks %d of %d" % tuple([(s[c] > 0).sum() for c in ("net_fit", "net_check", "net_ticks")] + [len(s)]))
    print(f"{time.time() - t:.0f}s")


if __name__ == "__main__":
    main(sys.argv[1:])
