"""Run all validation windows in parallel and write reports/replay_validation.md."""
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .. import config as C, market
from ..reporting import q, table
from . import data, recorded


def _tables():
    r = lambda n, d: pd.read_csv(C.PROCESSED / f"{n}.csv", low_memory=False, parse_dates=d)
    return (r("slot_generations", ["open_time", "done_time"]), r("positions", ["open_time", "close_time"]),
            r("orphans", ["open_time", "latest_exit_bound"]), r("deals", ["time"]), r("clock_segments", ["start", "last_deal"]))


def _job(spec):
    name, kind, start, end = spec
    gens, pos, orph, deals, seg = _tables()
    if kind == "ticks":
        T, B, A = data.load_cached_ticks()
    else:
        T, B, A = data.ticks_from_m1(market.load_m1(C.M1_CSV), kind)
    e, st, g = recorded.replay(T, B, A, gens, pos, orph, deals, seg, start, end)
    f = recorded.compare(e, st, g, pos, deals)
    f.insert(0, "window", name)
    ff = g[g.order.isin(st.false_fills)][["order", "cycle", "slot", "price", "m_open", "m_done"]].assign(window=name)
    e2, _, _ = recorded.replay(T, B, A, gens, pos, orph, deals, seg, start, end, hold_unknown=False)
    row = {**recorded.summary(name, e, st, g, f), "unknown_exits": int(f.orphan.sum())}
    if kind == "ticks":                             # bars do not time closes well enough to measure risk
        row.update({**recorded.risk(e2), **{f"{k}_if_unknown_held": v for k, v in recorded.risk(e).items()}})
    return row, f, ff


def broker_rules():
    """Which quote side triggers stops, and where new ladders are centred. Returns two tables."""
    gens, _, _, _, seg = _tables()
    T, B, A = data.load_cached_ticks()
    win = data.tick_windows(T)
    msof = lambda x: market.to_market_time(x, seg).values.astype("datetime64[ms]").astype("i8")
    g = gens[(gens.source_section == "Orders") & (gens.state == "filled")].copy()
    g["a"], g["b"] = msof(g.open_time) + 999, msof(g.done_time)
    g = g[[any(lo <= a and b <= hi for lo, hi in win) for a, b in zip(g.a, g.b)]]
    rows = []
    for side in ("buy", "sell"):
        for name, Q in (("ask", A), ("bid", B)):
            err = []
            for r in g[g.type == side + " stop"].itertuples():
                i, j = np.searchsorted(T, [r.a, r.b + 30_000])
                x = np.asarray(Q[i:j])
                hit = x >= r.price - 1e-9 if side == "buy" else x <= r.price + 1e-9
                err.append((T[i + int(hit.argmax())] - r.b) / 1000 if hit.any() else np.nan)
            e = pd.Series(err)
            rows.append({"stop": side, "trigger side tested": name, "fills": len(e), "share within -1/+2 s": round(e.between(-1, 2).mean(), 3),
                         "never triggered": int(e.isna().sum())})
    L = pd.read_csv(C.PROCESSED / "cycles.csv", parse_dates=["start"])
    k = market.Ticks(T, B, A)
    qt = np.array([k.quote(t) for t in market.to_market_time(L.start, seg)])
    cen = [{"compared with": n, **q((L.center - v).abs().round(3), (.5, .9)).iloc[0].to_dict()}
           for n, v in (("midpoint", qt.mean(axis=1)), ("bid", qt[:, 0]), ("ask", qt[:, 1]))]
    return pd.DataFrame(rows), pd.DataFrame(cen)


def main():
    t0 = time.time()
    T, _, _ = data.load_cached_ticks()
    m = lambda s: int(pd.Timestamp(s).value // 10**6)
    jobs = [(f"ticks {pd.Timestamp(a, unit='ms'):%b %d} - {pd.Timestamp(b, unit='ms'):%b %d}", "ticks", a, b) for a, b in data.tick_windows(T)]
    for p in ("OHLC", "OLHC"):
        jobs += [(f"M1 {p} Oct 7 - 8", p, m("2026-10-07"), m("2026-10-10")), (f"M1 {p} Oct 13 - Nov 9", p, m("2026-10-13"), m("2026-11-09 13:00"))]
    with ProcessPoolExecutor(3) as pool:
        rules = pool.submit(broker_rules)
        res = list(pool.map(_job, jobs))
        rules = rules.result()
    s = pd.DataFrame([r[0] for r in res])
    f, ff = pd.concat([r[1] for r in res]), pd.concat([r[2] for r in res])
    f.to_csv(C.PROCESSED / "replay_fills.csv", index=False)
    ff.to_csv(C.PROCESSED / "replay_false_fills.csv", index=False)
    s.to_csv(C.PROCESSED / "replay_summary.csv", index=False)
    write(s, f, ff, *rules)
    print(s.set_index("window").T.to_string())
    print(f"done in {time.time() - t0:.0f}s")


def write(s, f, ff, trig, centre):
    k = f[f.window.str.startswith("ticks")]
    a, b = (f[f.window.str.startswith(f"M1 {p} Oct 13")].set_index("order") for p in ("OHLC", "OLHC"))
    j = a.join(b, rsuffix="_b")
    minute = lambda x: x // 60_000
    amb = (minute(j.sim_open.fillna(0)) != minute(j.sim_open_b.fillna(0)))
    miss = k[~k.matched][["window", "order", "slot", "price", "m_done", "rec_net"]]
    late = k[k.matched & ~k.entry_time_error_s.between(-60, 60)][["window", "order", "slot", "price", "m_done", "entry_time_error_s"]]
    text = "\n".join([
        "# Replay validation\n",
        "The engine receives the recorded order placements, cancellations and close times. It decides on its own whether, "
        "when and at what price each stop order fills, and at what price each close executes. This tests the execution "
        "model only. It says nothing about why the EA acted.\n",
        "## Summary by window\n", table(s.set_index("window").T.reset_index().rename(columns={"index": "measure"})),
        "Drawdown is measured on every tick within each window. The main figures leave out positions with no recorded exit; "
        "`_if_unknown_held` keeps them until the latest time they can have closed. The truth is unknown and may be outside both.\n",
        "`engine_net` and `recorded_net` cover the same matched positions. Positions with no recorded exit are removed without P/L, as in the report.\n",
        "## Tick windows: entry time error, seconds (engine minus report)\n", table(q(k.entry_time_error_s)),
        "## Tick windows: exit price error, $ (engine minus report)\n", table(q(k.exit_price_error)),
        f"## Recorded fills the tick replay never triggered ({len(miss)})\n", table(miss),
        f"## Fills more than 60 s away ({len(late)})\n", table(late),
        f"## Orders filled by the engine but cancelled at the broker ({len(ff[ff.window.str.startswith('ticks')])} on ticks)\n",
        table(ff[ff.window.str.startswith("ticks")]),
        "## Broker rules measured from ticks\n", "Which side of the quote triggers a stop:\n", table(trig),
        "Distance of each new ladder's centre from the quote when it was placed, $:\n", table(centre),
        "## M1 bars\n",
        f"Oct 13 - Nov 9: the two possible paths inside a bar put {int(amb.sum())} of {len(j)} fills in different minutes or fill only one of them. "
        "Results that depend on the path must be reported as a range. Closes priced from bars miss by dollars rather than cents, "
        "so drawdown is not shown for these windows and October P/L cannot be validated this way.\n"])
    (C.REPORTS / "replay_validation.md").write_text(text, encoding="utf-8")
