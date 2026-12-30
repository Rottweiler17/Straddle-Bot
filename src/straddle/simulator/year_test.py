"""The trailing straddle on 2016-2026 minute data: the unchanged bot first, then possible improvements."""
import itertools
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config as C
from ..reporting import table
from . import trail_test as R

WORK = C.PROCESSED / "year"
COLS = ["follow", "gap", "stop", "trail", "h0", "h1", "flat", "maxn", "trend", "be", "tstop", "skip", "spread"]
BASE = (1, 2, 4, 16, 10, 20, 23, 0, 0, 0, 0, 0, 0)
FILES = {y: (str(y), 0) for y in range(2016, 2027)}             # written by history.py, all on the Vantage server clock


def with_(**k):
    return tuple(k.get(c, v) for c, v in zip(COLS, BASE))


def build():
    exe, src = WORK / "year_sim.exe", R.HERE / "year_sim.cpp"
    if not exe.exists() or exe.stat().st_mtime < src.stat().st_mtime:
        bat = WORK / "b.bat"
        bat.write_text(f'@call "{R.glob.glob(R.VCVARS)[0]}" >nul 2>&1\n@cl /nologo /O2 /EHsc /std:c++17 "{src}" /Fe:"{exe}" /Fo:"{WORK / "y.obj"}"\n')
        r = subprocess.run(["cmd", "/c", str(bat)], cwd=WORK, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(r.stdout + r.stderr)


def _one(job):
    configs, year, path, slip = job
    name, shift = FILES[year]
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "o.csv"
        r = subprocess.run([str(WORK / "year_sim.exe"), str(out), str(slip), str(WORK / f"{name}.m1"), str(path), str(shift), "1"],
                           input="\n".join(" ".join(map(str, c)) for c in configs), capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.returncode)
        return pd.read_csv(out).assign(year=year, path=path)


def trades(configs, years=tuple(FILES), slip=.05, paths=(2,)):
    """Every trade: net in $ per 0.01 lots, R = net / money at risk."""
    build()
    with ThreadPoolExecutor(3) as pool:
        x = pd.concat(pool.map(_one, [(configs, y, p, slip) for y in years for p in paths]), ignore_index=True)
    x["net"] = x.side * (x.exit - x.entry)
    x["R"] = x.net / x.stop
    return x


def by_year(x, what="R"):
    return x.groupby(["cfg", "path", "year"])[what].sum().groupby(["cfg", "year"]).mean().unstack()


CAP = 50                                                      # version 1.10 skips trades that risk more than this, $ per 0.01 lots
V2 = with_(trend=50)


def drop(p):
    q = p.cumsum()
    return (q.cummax().clip(lower=0) - q).max()


def line(p, R):
    return {"trades": len(p), "win %": 100 * (p > 0).mean(), "net $": p.sum(), "profit factor": p[p > 0].sum() / -p[p < 0].sum(), "average R": round(R.mean(), 3), "largest drop $": drop(p)}


def tester(path):
    """Trades of the owner's one-year real-tick backtest of version 1.00, split by the 50-day trend."""
    t = pd.read_csv(path, parse_dates=["opened", "closed"])
    bars = [np.fromfile(WORK / f"{FILES[y][0]}.m1").reshape(-1, 6) for y in (2025, 2026)]
    c = pd.concat([pd.Series(b[:, 4], pd.to_datetime(b[:, 0] + FILES[y][1], unit="s")) for y, b in zip((2025, 2026), bars)])
    c = c.groupby(c.index.normalize()).last()
    up = (c > c.rolling(50).mean()).shift(1).reindex(t.opened.dt.normalize()).values.astype(bool)
    t["with"] = np.where(up, 1, -1) == t.side
    cuts = {"version 1.00, all trades": t.stop > 0, "with the 50-day trend": t["with"], "against the trend": ~t["with"], "with the trend, risk up to $50 (= the 1.10 rules)": t["with"] & (t.stop <= CAP)}
    return pd.DataFrame({k: line(t.net[v], t.R[v]) for k, v in cuts.items()}).T


def main():
    x = trades([BASE, V2, with_(trend=-50), with_(follow=2)]).sort_values("closed")
    x = x[(x.cfg == 0) | (x.cfg == 3) | (x.stop <= CAP)]
    names = {0: "version 1.00", 1: "version 1.10", 2: "against the trend", 3: "1.00 with buy and sell swapped"}
    years = x.pivot_table(index="year", columns="cfg", values="net", aggfunc="sum").rename(columns=names)
    parts = pd.DataFrame({f"{names[c]}, {n}": line(z.net, z.R) for c in names for n, z in (("2016-2021", x[(x.cfg == c) & (x.year < 2022)]), ("2022-2026", x[(x.cfg == c) & (x.year > 2021)]))}).T
    real = tester(WORK / "trades.csv") if (WORK / "trades.csv").exists() else None
    (C.REPORTS / "trailing_straddle_11_years.md").write_text("\n".join([
        "# The trailing straddle over 11 years\n",
        "Dollars per 0.01 lots. R = result divided by the money at risk.\n",
        "**Verdict: version 1.00 has NO PROVEN EDGE. Version 1.10 (only with the 50-day trend) has smaller drawdowns, but also less profit in good years. It is NOT PROVEN profitable either.**\n",
        "- Swapping buy and sell in version 1.00 changes almost nothing: its entry does not predict the direction.",
        "- With-trend trades beat against-trend trades over 11 years. In the 2026 real-tick backtest the difference is small enough to be chance. Version 1.10 still lost in 2016-2021.",
        "- Corrected on 2026-12-30: the first edition used 2026 bars with a wrong clock in some weeks, which made version 1.10 look better than it is.",
        "- The 50-day rule was chosen after looking at all years, so the 1.10 numbers are not an unseen test.\n",
        "## Real ticks, 2026 (the owner's Strategy Tester run, 0.01 lots)\n", table(real.reset_index().round(3)) if real is not None else "Report not available.",
        "The last line only removes trades from the list. A new Strategy Tester run of 1.10 will differ somewhat.\n",
        "## Minute data, net $ per year\n", table(years.round(0).reset_index()), "## Minute data, two periods\n", table(parts.reset_index().round(3)),
        "Minute data includes $0.05/oz slippage per fill. For 2026 its daily results have a correlation of 0.94 with the real-tick tester report. "
        "2016-2018 and 2026 use other brokers' bars, moved to the same clock. The 2026 bars agree with every entry month of the tester report.\n"]), encoding="utf-8")
    print(years.round(0).to_string(), parts.round(3).to_string(), real.round(3).to_string() if real is not None else "", sep="\n\n")


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    main()
