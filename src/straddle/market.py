"""Market-data loading, quality checks and report-clock alignment."""
import hashlib
import io
import os

import numpy as np
import pandas as pd

from . import config as C

C_TIME = "%Y.%m.%d %H:%M:%S"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def load_ticks(path, digest, cache_dir, pool=None, workers=1):
    """Ticks with blanks forward-filled, cached under the raw file's hash and this module's hash."""
    key = f"{digest[:16]}_{sha256(__file__)[:8]}"
    names = [cache_dir / f"ticks_{key}_{n}.npy" for n in ("T", "B", "A", "blank")]
    if all(n.exists() for n in names):
        T, B, A, blank = (np.load(n) for n in names)
        return T, B, A, tuple(int(x) for x in blank)
    run = pool.submit if pool else None
    if run:
        parts = [j.result() for j in [run(parse_tick_part, str(path), k, workers) for k in range(workers)]]
    else:
        parts = [parse_tick_part(str(path), 0, 1)]
    T, B, A = (np.concatenate(x) for x in zip(*parts))
    blank = int(np.isnan(B).sum()), int(np.isnan(A).sum())
    B, A = forward_fill(B), forward_fill(A)
    for n, a in zip(names, (T, B, A, np.array(blank))):
        np.save(n, a)
    return T, B, A, blank


def load_m1(path):
    d = pd.read_csv(path, sep="\t")
    d.columns = [c.strip("<>").lower() for c in d.columns]
    d.index = pd.to_datetime(d.date + " " + d.time, format=C_TIME)
    return d[["open", "high", "low", "close", "tickvol", "spread"]]


def m1_quality(d):
    step = pd.Series(d.index[1:] - d.index[:-1], index=d.index[:-1])
    return {"rows": len(d), "first": str(d.index[0]), "last": str(d.index[-1]),
            "sorted": bool(d.index.is_monotonic_increasing), "duplicates": int(d.index.duplicated().sum()),
            "invalid_ohlc": int(((d.high < d[["open", "close", "low"]].max(axis=1)) |
                                 (d.low > d[["open", "close"]].min(axis=1))).sum()),
            "zero_spread_bars": int((d.spread == 0).sum()), "max_spread_points": int(d.spread.max()),
            "gaps_over_75min": [f"{a} -> {a + g}" for a, g in step[step > pd.Timedelta("75min")].items()]}


def _to_ms(day, time):
    u = time.values.astype("S12").view("u1").reshape(-1, 12).astype("i8") - 48
    ms = ((u[:, 0] * 10 + u[:, 1]) * 3600 + (u[:, 3] * 10 + u[:, 4]) * 60 + u[:, 6] * 10 + u[:, 7]) * 1000
    ms += u[:, 9] * 100 + u[:, 10] * 10 + u[:, 11]
    base = {x: pd.Timestamp(x.replace(".", "-")).value // 10**6 for x in day.unique()}
    return day.map(base).values + ms


def parse_tick_part(path, k, n, block=48 << 20):
    """Parse the k-th of n byte ranges, aligned to line boundaries."""
    size = os.path.getsize(path)
    lo, hi = size * k // n, size * (k + 1) // n
    T, B, A = [], [], []
    with open(path, "rb") as f:
        if k == 0:
            f.readline()
        else:
            f.seek(lo - 1)
            f.readline()
        while f.tell() < hi:
            buf = f.read(min(block, hi - f.tell())) + f.readline()
            d = pd.read_csv(io.BytesIO(buf), sep="\t", header=None, usecols=[0, 1, 2, 3],
                            names=["d", "t", "b", "a", "l", "v", "f"], dtype={"d": str, "t": str})
            T.append(_to_ms(d.d, d.t)); B.append(d.b.values); A.append(d.a.values)
    if not T:
        return np.array([], "i8"), np.array([]), np.array([])
    return np.concatenate(T), np.concatenate(B), np.concatenate(A)


def forward_fill(a):
    """MT5 leaves the unchanged side blank; carry the previous value. Leading blanks stay NaN."""
    i = np.where(np.isnan(a), 0, np.arange(len(a)))
    return a[np.maximum.accumulate(i)]


def tick_quality(T, B, A, blank_bid, blank_ask):
    dt = np.diff(T)
    s = (A - B)[~np.isnan(A - B)]
    ts = lambda x: str(np.datetime64(int(x), "ms"))
    gaps = [(ts(T[i]), ts(T[i + 1]), round(dt[i] / 3.6e6, 2)) for i in np.where(dt > C.TICK_GAP_MINUTES * 60000)[0]]
    return {"rows": len(T), "first": ts(T[0]), "last": ts(T[-1]), "backward_steps": int((dt < 0).sum()),
            "same_millisecond": int((dt == 0).sum()),
            "exact_duplicates": int(((dt == 0) & (np.diff(B) == 0) & (np.diff(A) == 0)).sum()),
            "blank_bid": blank_bid, "blank_ask": blank_ask, "nonpositive_bid": int((B <= 0).sum()),
            "negative_spread": int((s < 0).sum()),
            "spread_percentiles": dict(zip(["p1", "p50", "p95", "p99", "max"],
                                           np.percentile(s, [1, 50, 95, 99, 100]).round(2).tolist())),
            "gaps": gaps}


def clock_segments(deals, m1, candidates=range(-3, 4), miss_cost=1.0, switch_cost=4.0):
    """Hours to ADD to report time to reach market-data time, as piecewise-constant segments.

    Every deal votes for the offsets whose M1 bar contains its price; the cheapest path
    (misses + penalised switches) gives the segments. A change happened somewhere between
    the previous segment's last deal and the next segment's first deal, not at a known instant.
    """
    q = deals.sort_values("deal")
    cand = list(candidates)
    miss = np.zeros((len(q), len(cand)))
    for j, o in enumerate(cand):
        m = m1.reindex((q.time + pd.Timedelta(hours=o)).dt.floor("min"))
        hit = (m.low.values - .3 <= q.price.values) & (m.high.values + .5 >= q.price.values)
        miss[:, j] = np.where(np.isnan(m.low.values), .5, np.where(hit, 0, 1)) * miss_cost
    cost, back = miss[0].copy(), np.zeros(miss.shape, int)
    for i in range(1, len(q)):
        best = int(cost.argmin())
        sw = cost[best] + switch_cost
        back[i] = np.where(cost <= sw, np.arange(len(cand)), best)
        cost = np.minimum(cost, sw) + miss[i]
    path = np.empty(len(q), int)
    path[-1] = int(cost.argmin())
    for i in range(len(q) - 1, 0, -1):
        path[i - 1] = back[i][path[i]]
    seg = np.r_[0, np.cumsum(np.diff(path) != 0)]
    d = pd.DataFrame({"seg": seg, "time": q.time.values, "offset_h": np.array(cand)[path],
                      "miss": miss[np.arange(len(q)), path]})
    g = d.groupby("seg").agg(start=("time", "min"), last_deal=("time", "max"), offset_h=("offset_h", "first"),
                             deals=("miss", "size"), match_rate=("miss", lambda x: round(1 - x.mean(), 4)))
    return g.reset_index(drop=True)


def to_market_time(times, segments):
    """Apply clock segments; times before the first segment use the first offset."""
    x = pd.Series(times)
    i = np.searchsorted(segments.start.values, x.values, "right") - 1
    return x + pd.to_timedelta(segments.offset_h.values[np.clip(i, 0, None)], unit="h")


class Ticks:
    def __init__(self, T, B, A):
        self.T, self.B, self.A = T, B, A

    def quote(self, when, end_of_second=True):
        """Last (bid, ask) at `when`; NaN if outside coverage or stale."""
        q = pd.Timestamp(when).value // 10**6 + (999 if end_of_second else 0)
        i = int(np.searchsorted(self.T, q, "right")) - 1
        if i < 0 or q - self.T[i] > C.STALE_QUOTE_MS:
            return np.nan, np.nan
        return float(self.B[i]), float(self.A[i])

    def nearest_error(self, when, price, side, window_ms=2000):
        """Smallest |quote - price| within +/- window; buys use ask, sells use bid."""
        q = pd.Timestamp(when).value // 10**6
        i, j = np.searchsorted(self.T, [q - window_ms, q + 999 + window_ms])
        if i == j:
            return np.nan
        return float(np.nanmin(np.abs((self.A if side == "buy" else self.B)[i:j] - price)))
