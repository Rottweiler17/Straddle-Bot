"""Feed the engine the instructions seen in the report, then compare what it does with what happened."""
import numpy as np
import pandas as pd

from .. import config as C
from ..market import to_market_time
from .engine import Engine, Strategy
from .execution import ms

PLACE_AT, CLOSE_AT = 999, 500       # report times have 1 s resolution: place at the end, close mid-second


class RecordedInstructions(Strategy):
    """Places, cancels and closes at recorded times. Fills are left entirely to the engine."""

    def __init__(self, script, ignore=()):
        self.script, self.k = script, 0
        self.ignore = set(ignore)               # orders removed the moment they fill
        self.oid, self.false_fills, self.missed = {}, [], []

    def next_time(self):
        return self.script[self.k][0] if self.k < len(self.script) else None

    def on_fill(self, e, position):
        if position.tag in self.ignore:
            e.drop(position.id)

    def on_time(self, e):
        while self.k < len(self.script) and self.script[self.k][0] <= e.now:
            _, _, act, r = self.script[self.k]
            self.k += 1
            if act == "PLACE":
                self.oid[r["order"]] = e.place_stop(r["side"], r["price"], r["volume"], r["order"])
                continue
            i = self.oid[r["order"]]
            if act == "CANCEL":
                if not e.cancel(i):                 # the engine filled an order the broker did not
                    self.false_fills.append(r["order"])
                    e.drop(i)
            elif i in e.positions:
                (e.close if act == "CLOSE" else e.drop)(i)
            elif i in e.orders:                     # the broker filled it, the engine has not
                e.cancel(i)
                self.missed.append(r["order"])


def build_script(gens, positions, orphans, segments, start, end):
    """Instructions for cycles lying completely inside [start, end] (market time, ms)."""
    g = gens[gens.source_section == "Orders"].copy()
    g["m_open"] = to_market_time(g.open_time, segments).values
    g["m_done"] = to_market_time(g.done_time, segments).values
    close = positions.set_index("position").close_time
    bound = orphans.set_index("position").latest_exit_bound
    g["exit"] = g.order.map(close).fillna(g.order.map(bound))
    g["m_exit"] = to_market_time(g.exit, segments).values
    g["orphan"] = g.order.isin(orphans.position)
    span = g.groupby("cycle").agg(a=("m_open", "min"), d=("m_done", "max"), x=("m_exit", "max"))
    still_open = set(g[(g.state == "filled") & g.exit.isna()].cycle)
    last = span[["d", "x"]].max(axis=1)
    ok = span[(span.a >= pd.Timestamp(start, unit="ms")) & (last <= pd.Timestamp(end, unit="ms"))].index
    g = g[g.cycle.isin(ok) & ~g.cycle.isin(still_open)]
    s = []
    for r in g.itertuples():
        d = {"order": int(r.order), "side": r.type.split()[0], "price": float(r.price), "volume": float(r.volume)}
        s.append((ms(r.m_open) + PLACE_AT, 2, "PLACE", d))
        if r.state != "filled":                     # never before its own placement
            s.append((max(ms(r.m_done), ms(r.m_open) + PLACE_AT), 3, "CANCEL", d))
        else:
            s.append((max(ms(r.m_exit) + CLOSE_AT, ms(r.m_open) + PLACE_AT), 1 if ms(r.m_exit) > ms(r.m_open) else 3,
                      "UNKNOWN_EXIT" if r.orphan else "CLOSE", d))
    s.sort(key=lambda z: (z[0], z[1], z[3]["order"]))
    return s, g


def replay(T, B, A, gens, positions, orphans, deals, segments, start, end, execution=None, hold_unknown=True):
    """hold_unknown: keep positions with no recorded exit until their latest bound, else remove them at fill."""
    script, g = build_script(gens, positions, orphans, segments, start, end)
    first = g.open_time.min()
    before = deals[deals.time < first]
    e = Engine(T, B, A, before.balance.iloc[-1], execution)
    st = RecordedInstructions(script, () if hold_unknown else g.order[g.orphan])
    e.run(st, pd.Timestamp(script[0][0] - 1, unit="ms"), pd.Timestamp(script[-1][0] + 1, unit="ms"))
    return e, st, g


def compare(e, st, g, positions, deals):
    """One row per recorded filled order, with the engine's version alongside."""
    f = g[g.state == "filled"][["order", "cycle", "slot", "side", "volume", "price", "m_done", "m_exit", "orphan"]].copy()
    dp = deals[deals.direction == "in"].set_index("order").price
    f["rec_open_price"] = f.order.map(dp)
    p = positions.set_index("position")
    f["rec_close_price"], f["rec_net"] = f.order.map(p.close_price), f.order.map(p.net)
    fills = {tag: (t, px) for t, ev, _, px, _, tag in e.log if ev == "FILL"}
    f["sim_open"] = [fills.get(o, (np.nan,))[0] for o in f.order]
    f["sim_open_price"] = [fills.get(o, (0, np.nan))[1] for o in f.order]
    tr = {x["tag"]: x for x in e.trades}
    f["sim_close_price"] = [tr.get(o, {}).get("close_price", np.nan) for o in f.order]
    f["sim_net"] = [tr.get(o, {}).get("net", np.nan) for o in f.order]
    f["entry_time_error_s"] = (f.sim_open - f.m_done.values.astype("datetime64[ms]").astype("i8")) / 1000
    f["entry_price_error"] = (f.sim_open_price - f.rec_open_price).round(2)
    f["exit_price_error"] = (f.sim_close_price - f.rec_close_price).round(2)
    f["matched"] = f.sim_open.notna()
    return f


def risk(e):
    return {"max_equity_dd": round(e.max_dd[0], 2), "max_equity_dd_pct": round(100 * e.max_dd[1], 2),
            "max_equity_dd_at": str(pd.Timestamp(e.max_dd[2] or 0, unit="ms").floor("s")), "min_equity": round(e.min_equity[0], 2),
            "max_positions": e.max_positions, "max_gross_lots": e.max_gross}


def summary(name, e, st, g, f):
    m = f[f.matched & ~f.orphan]
    can = int((g.state != "filled").sum())
    t = f[f.matched].entry_time_error_s
    c = m.groupby("cycle")[["rec_net", "sim_net"]].sum()
    return {"window": name, "cycles": g.cycle.nunique(), "recorded_fills": len(f), "engine_filled": int(f.matched.sum()),
            "missed": int((~f.matched).sum()), "cancelled_orders": can, "false_fills": len(st.false_fills),
            "fill_within_2s": round(t.between(-1, 2).mean(), 3), "fill_within_60s": round(t.abs().le(60).mean(), 3),
            "entry_price_exact": round((f[f.matched].entry_price_error.abs() < .011).mean(), 3),
            "exit_price_error_p50": round(m.exit_price_error.abs().median(), 2),
            "exit_price_error_p95": round(m.exit_price_error.abs().quantile(.95), 2),
            "recorded_net": round(m.rec_net.sum(), 2), "engine_net": round(m.sim_net.sum(), 2),
            "recorded_net_of_missed": round(f[~f.matched & ~f.orphan].rec_net.sum(), 2),
            "cycle_net_error_p50": round((c.sim_net - c.rec_net).abs().median(), 2),
            "cycle_net_error_p95": round((c.sim_net - c.rec_net).abs().quantile(.95), 2)}
