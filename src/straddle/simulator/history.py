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


def save(d, name):
    v = d[["t", "o", "h", "l", "c", "sp"]].astype("f8")
    v["sp"] *= .01
    OUT.mkdir(parents=True, exist_ok=True)
    v.values.tofile(OUT / f"{name}.m1")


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


def main(folder):
    for server, years in (("VantageMarkets-Demo", range(2019, 2026)), ("FuryHolding-Trade", range(2016, 2027)), ("Exness-MT5Trial8", (2026,))):
        for y in years:
            try:
                d = read_hcc(Path(folder) / server / "history" / "XAUUSD" / f"{y}.hcc", y)
            except PermissionError:
                print(server, y, "locked by the terminal, skipped")
                continue
            save(d, f"{server[:4]}{y}")
            r = (d.h.resample("5min").max() - d.l.resample("5min").min()).mean()
            print(server[:4], y, len(d), d.index[0], d.index[-1], "gaps>20min", int((d.t.diff() > 1200).sum()), "price %.0f-%.0f" % (d.l.min(), d.h.max()),
                  "spread pts", d.sp.quantile([.1, .5, .9]).tolist(), "5m range %.2f" % r, "biggest minute %.1f" % (d.h - d.l).max(),
                  "hours", d.index.hour.min(), d.index.hour.max(), "day bars", round(len(d) / d.index.normalize().nunique()))


if __name__ == "__main__":
    if sys.argv[1].endswith(".xlsx"):
        read_report(sys.argv[1]).to_csv(OUT / "trades.csv", index=False)
    else:
        main(sys.argv[1])
