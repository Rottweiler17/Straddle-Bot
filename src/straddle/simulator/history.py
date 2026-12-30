"""Minute bars of past years, read from MetaTrader's own local history files (read only). Files the terminal has locked are skipped.

python -m straddle.simulator.history <terminal data folder>/bases     then     <tester report>.xlsx     then     python -m straddle.simulator.year_test
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config as C

OUT = C.PROCESSED / "year"
REC = np.dtype([("t", "<i8"), ("o", "<f8"), ("h", "<f8"), ("l", "<f8"), ("c", "<f8"), ("tv", "<i8"), ("sp", "<i4"), ("rv", "<i8")])


def read_hcc(path, year):
    raw = Path(path).read_bytes()
    a, b = (int(pd.Timestamp(f"{y}-01-01").timestamp()) for y in (year, year + 1))
    x = np.frombuffer(raw, "u1")
    hits = []
    for k in range(4):                                        # records start at any byte offset
        v = np.frombuffer(raw[k:k + (len(raw) - k) // 4 * 4], "<u4")
        i = np.flatnonzero((v[:-1] >= a) & (v[:-1] < b) & (v[:-1] % 60 == 0) & (v[1:] == 0)) * 4 + k
        hits.append(i[i + REC.itemsize <= len(raw)])
    i = np.sort(np.concatenate(hits))
    r = x[i[:, None] + np.arange(REC.itemsize)].copy().view(REC).ravel()
    with np.errstate(all="ignore"):
        ok = (r["l"] > 200) & (r["h"] < 20000) & (r["l"] <= np.minimum(r["o"], r["c"])) & (r["h"] >= np.maximum(r["o"], r["c"])) & (r["sp"] >= 0) & (r["sp"] < 5000)
    r = r[ok]
    back = np.flatnonzero(np.diff(r["t"]) < 0)                # daily bars come first; the minute bars follow
    if len(back):
        r = r[back[0] + 1:]
    d = pd.DataFrame({k: r[k] for k in ("t", "o", "h", "l", "c", "sp")}).drop_duplicates("t", keep="last").sort_values("t")   # the running year has late blocks
    d.index = pd.to_datetime(d.t, unit="s")
    return d


def clean(d):
    """The files also hold daily and hourly bars (at 00:00 and on some full hours). Drop every bar that cannot be a minute."""
    r, w = d.h - d.l, d.index
    usual = r.rolling(61, center=True, min_periods=10).median()
    apart = ((d.c - d.o.shift(-1)).abs() > .5 * r) | ((d.o - d.c.shift()).abs() > .5 * r)
    alone = (w.hour == 0) & (w.minute == 0) & (d.t.shift(-1) - d.t >= 1800)
    return d[~(alone | ((r > 15 * usual) & (r > 1) & apart & (w.minute == 0)))]


def sunday(year, month, n):
    """The n-th Sunday of a month (-1 = last), as a timestamp."""
    x = [t for t in pd.date_range(f"{year}-{month}-01", periods=31) if t.month == month and t.dayofweek == 6]
    return x[n]


def to_server_clock(d, server, year):
    """Vantage time: New York + 7 hours. The other two brokers change their clocks on other dates."""
    us, eu = (sunday(year, 3, 1), sunday(year, 11, 0)), (sunday(year, 3, -1), sunday(year, 10, -1))
    if server.startswith("Exness"):                           # GMT
        move = np.where((d.index >= us[0]) & (d.index < us[1]), 10800, 7200)
    elif server.startswith("Fury"):                           # one hour ahead, European dates
        between = ((d.index >= us[0]) & (d.index < eu[0])) | ((d.index >= eu[1]) & (d.index < us[1]))
        move = np.where(between, 0, -3600)
    else:
        return d
    d = d.assign(t=d.t + move)
    d.index = pd.to_datetime(d.t, unit="s")
    return d


def save(d, name):
    v = d[["t", "o", "h", "l", "c", "sp"]].astype("f8")
    v["sp"] *= .01
    OUT.mkdir(parents=True, exist_ok=True)
    v.values.tofile(OUT / f"{name}.m1")


def main(folder):
    for server, years in (("VantageMarkets-Demo", range(2019, 2026)), ("FuryHolding-Trade", range(2016, 2019)), ("Exness-MT5Trial8", (2026,))):
        for y in years:
            raw = read_hcc(Path(folder) / server / "history" / "XAUUSD" / f"{y}.hcc", y)
            d = to_server_clock(clean(raw), server, y)
            if y == 2026:
                d["sp"] = 18                                  # its recorded spread is not usable; 18 points is what Vantage recorded in 2024-2025
            save(d, y)
            print(y, server, len(d), "minutes,", len(raw) - len(d), "other bars removed, largest minute %.1f" % (d.h - d.l).max())


def read_report(path):
    """Trades of a Strategy Tester report saved as .xlsx (one position at a time)."""
    import openpyxl
    rows = [list(r) for r in openpyxl.load_workbook(path).active.iter_rows(values_only=True)]
    i = next(k for k, r in enumerate(rows) if "Deals" in r)
    d = pd.DataFrame(rows[i + 2:], columns=[x or f"_{k}" for k, x in enumerate(rows[i + 1])])
    a, b = (d[d.Direction == k].reset_index(drop=True) for k in ("in", "out"))
    stops = {r[1]: next(float(v) for v in r[5:9] if isinstance(v, (int, float)) and v > 0) for r in rows[:i] if "STD" in r}
    t = pd.DataFrame({"opened": pd.to_datetime(a.Time), "closed": pd.to_datetime(b.Time), "side": np.where(a.Type == "buy", 1, -1), "entry": a.Price.astype(float),
                      "exit": b.Price.astype(float), "net": sum(x[c].astype(float) for x in (a, b) for c in ("Commission", "Swap", "Profit")), "sl": a.Order.map(stops)})
    t["stop"] = (t.entry - t.sl).abs()
    t["R"] = t.net / t.stop
    return t


if __name__ == "__main__":
    if sys.argv[1].endswith(".xlsx"):
        read_report(sys.argv[1]).to_csv(OUT / "trades.csv", index=False)
    else:
        main(sys.argv[1])
