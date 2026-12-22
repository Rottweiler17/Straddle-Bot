"""Generate markdown reports. Every number here is computed in this run."""
import numpy as np
import pandas as pd

from . import config as C
from .market import to_market_time


def table(df):
    f = lambda v: "" if v is None or (not isinstance(v, (list, tuple)) and pd.isna(v)) else (f"{v:g}" if isinstance(v, float) else str(v))
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    return head + "\n" + "\n".join("| " + " | ".join(f(v) for v in r) + " |" for r in df.itertuples(index=False)) + "\n"


def q(s, ps=(.05, .25, .5, .75, .95)):
    s = pd.Series(s).dropna()
    d = {"n": len(s), **{f"p{int(100 * p)}": round(s.quantile(p), 2) for p in ps}}
    return pd.DataFrame([{**d, "min": round(s.min(), 2), "max": round(s.max(), 2)}]) if len(s) else pd.DataFrame([{"n": 0}])


def data_quality(f, out):
    m, t = f["m1"], f["ticks"]
    big = [g for g in t["gaps"] if g[2] > 60]
    x = out["fill_check"]
    bad = x[x.price_error > .5][["time", "type", "direction", "price", "price_error", "comment"]].round(2)
    return "\n".join([
        "# Data quality\n", "## Files\n", table(pd.DataFrame(f["files"])),
        "## Workbook sections\n", table(pd.DataFrame(f["sections"].items(), columns=["table", "rows"])),
        "## M1 bars\n", table(pd.DataFrame([(k, v) for k, v in m.items() if k != "gaps_over_75min"], columns=["check", "value"])),
        "Gaps over 75 minutes:\n", *[f"- {g}" for g in m["gaps_over_75min"]], "",
        "## Ticks\n", table(pd.DataFrame([(k, v) for k, v in t.items() if k != "gaps"], columns=["check", "value"])),
        "A blank bid or ask means that side did not change; the previous value is carried forward.\n",
        "**Multi-day gaps (more than a weekend). No tick-level claim is possible inside them:**\n",
        *[f"- {a} -> {b} ({h} h)" for a, b, h in big], "",
        "## Report clock against market data\n",
        "Hours to add to a report timestamp. The true time zone is UNKNOWN.\n", table(out["clock_segments"]),
        "## Fill check against ticks\n",
        "Smallest gap between each reported fill and the quote within +/-2 s (buys: ask, sells: bid).\n",
        table(q(x.price_error, (.5, .9, .99))), f"Fills more than $0.50 from any nearby quote ({len(bad)}), unexplained:\n", table(bad)])


def reconstruction(f, out):
    L, g, o, P = out["cycles"], out["slot_generations"], out["orphans"], out["positions"]
    exc = L[L.start_confidence != "HIGH"][["cycle", "start", "old_orders_alive", "open_at_start", "ladder_orders", "start_confidence"]]
    day = L.groupby(L.start.dt.date).agg(ladders=("cycle", "size"), spacing_min=("spacing", "min"), spacing_max=("spacing", "max"),
                                        pct_min=("spacing_pct", "min"), pct_max=("spacing_pct", "max")).reset_index()
    lots = g.pivot_table(index="level", columns="volume", values="order", aggfunc="count", fill_value=0).reset_index()
    lots.columns = [str(c) for c in lots.columns]
    clean = L[(L.orphans == 0) & (L.closed > 0)]
    pos_group = out["close_groups"]
    ctl = out["reentry_control"]
    om = o.groupby(o.open_time.dt.strftime("%Y-%m")).size().rename("positions without exit").reset_index()
    ctx = P.assign(period=np.where(P.close_time < "2026-10-13", "Oct 7-8", "Oct 13 on"),
                   close=np.where(P.group.isin(L.preceding_group.dropna()), "whole-grid close", "individual close"))
    ctx = ctx.groupby(["period", "close", "exit_kind"]).net.agg(["size", "median", "min", "max"]).round(2).reset_index()
    return "\n".join([
        "# Event reconstruction\n", "## Linkage\n", table(pd.DataFrame(f["linkage"].items(), columns=["check", "value"])),
        "## Exit types\n", table(P.exit_kind.value_counts().rename_axis("kind").reset_index(name="positions")),
        "Split by whether the close belonged to the last close group before a new ladder:\n", table(ctx),
        "## Positions with no recorded exit\n", table(om),
        "- CONFIRMED: these entries exist, are not open at export, and have no exit deal or closed-position row. The balance chain is exact without them.",
        f"- CONFIRMED: from 2026-10-07 to 2026-11-12 the report uses {out['tickets']['orders']} order tickets in a span of {out['tickets']['order_span']} and {out['tickets']['deals']} deal tickets in a span of {out['tickets']['deal_span']}. No deal is missing from that run, so the early missing exits were never deals on this server.",
        "- STRONG INFERENCE: the history up to about 2026-11-12 was copied onto this server. The last ladder of that period holds tickets lower than the first order of October.",
        f"- When the level of such a position was re-placed (n={o.move_when_replaced.notna().sum()} with ticks), price stood this far from entry in the position's favour (negative = losing):\n",
        table(q(o.move_when_replaced)),
        f"Control, same measure for levels re-placed after a recorded close (n={len(ctl)}):\n", table(q(ctl)),
        "- A stop order can only be re-placed from the losing side, so the sign is forced. The *distance* is what differs from the control.",
        "- HYPOTHESIS: many were losing when they disappeared, so recorded P/L may be flattering. Their real P/L is UNKNOWN and is never added to any total here.\n",
        "## Ladder spacing\n",
        "Spacing = half the B1-S1 distance; percent is of the ladder centre.\n", table(day.round(4)),
        "## Lot size by level (orders placed)\n", table(lots),
        "## Same cycle, same level, same price re-entry\n",
        table(g.origin.value_counts().rename_axis("origin").reset_index(name="orders")),
        "Seconds from recorded close to re-placement:\n", table(q(g.reentry_lag_s)),
        "## Cycle starts\n", table(L.start_confidence.value_counts().rename_axis("confidence").reset_index(name="cycles")),
        "HIGH = no recorded position open, no older grid order alive, full new ladder placed.\n", "Exceptions:\n", table(exc),
        "Seconds from the last close/cancellation to the new ladder:\n", table(q(L.restart_delay_s)),
        "## P/L at cycle end\n", "Final close group (recorded positions only):\n", table(q(L.final_group_net)),
        f"All recorded P/L of the cycle, cycles without missing exits only (n={len(clean)}):\n", table(q(clean.realized_net)),
        "Descriptive only. No trigger rule has been fitted.\n",
        "Worst close groups:\n", table(pos_group.nsmallest(8, "net"))])


def risk(f, out):
    e = f["equity_estimate"]
    rows = [("Balance drawdown, as reported (every deal)", f["raw_balance_drawdown"]),
            ("Balance drawdown, after each burst of closes settles", f"${f['settled_balance_drawdown']['amount']} ({f['settled_balance_drawdown']['pct']}%) at {f['settled_balance_drawdown']['at']}")]
    for k, n in (("equity_close", "Equity drawdown estimate, M1 closes"), ("equity_worst", "Equity drawdown bound, M1 extremes")):
        rows.append((n, f"${e[k]['amount']} ({e[k]['pct_of_peak']}%) at {e[k]['at']}"))
    rows += [("Worst floating P/L, M1 closes", f"${e['worst_float_close'][0]} at {e['worst_float_close'][1]}"),
             ("Worst floating P/L bound", f"${e['worst_float_bound'][0]} at {e['worst_float_bound'][1]}")]
    x = pd.DataFrame({"measure": ["positions", "gross_lots", "net_lots"]})
    for k, n in (("exposure_recorded_only", "recorded only"), ("exposure_if_unrecorded_exits_at_latest_bound", "missing exits closed as late as possible")):
        x[n] = [f"{f[k][m][0]} ({f[k][m][1]})" for m in x.measure]
    P = out["positions"]
    vol = P.groupby("volume").net.agg(["count", "sum", "min", "max"]).round(2).reset_index()
    mon = P.groupby(P.close_time.dt.strftime("%Y-%m")).net.agg(["count", "sum", "min"]).round(2).reset_index()
    return "\n".join([
        "# Metrics and risk\n", "## Report metrics recomputed\n", table(out["metric_comparison"]),
        "## Balance reconciliation\n", table(pd.DataFrame(f["reconciliation"].items(), columns=["item", "value"])),
        "## Drawdown\n", table(pd.DataFrame(rows, columns=["measure", "value"])),
        "Equity figures cover recorded positions only, exclude accrued swap, and adjust for the withdrawal.\n",
        "## Peak exposure\n", table(x), "## Closed-position P/L by lot size\n", table(vol), "## By close month\n", table(mon),
        "Positions without a recorded exit contribute only their entry commission to the account totals.\n"])


def _timeline(ev, ticks, seg, collapse=True):
    rows = []
    e = ev.copy()
    e["mt"] = to_market_time(e.time, seg).values
    bulk = e.event.isin(["ORDER_PLACED", "ORDER_CANCELED"]) if collapse else pd.Series(False, index=e.index)
    block = ((e.event != e.event.shift()) | ~bulk | (e.time.diff() > pd.Timedelta("30s"))).cumsum()
    for _, b in e.groupby(block):
        r = b.iloc[0]
        bid, ask = ticks.quote(r.mt)
        what = r.event if len(b) == 1 else f"{r.event} x{len(b)}"
        name = r.comment if len(b) == 1 else f"{b.price.min():.2f} to {b.price.max():.2f}"
        rows.append((r.time, what, r.type if len(b) == 1 else "", r.volume if len(b) == 1 else round(b.volume.sum(), 2),
                     r.price if len(b) == 1 else None, name, r.profit, bid, ask, r.source_row))
    return table(pd.DataFrame(rows, columns=["report time", "event", "type", "lots", "price", "comment / range", "profit", "bid", "ask", "row"]))


def pick_cases(out, ticks, seg):
    g, P, L = out["slot_generations"], out["positions"], out["cycles"]
    covered = lambda t: not np.isnan(ticks.quote(to_market_time(pd.Series([t]), seg).iloc[0])[0])
    size = P.groupby("group").position.transform("size")
    single = P[(size == 1) & (P.net > 0)].set_index("position")
    c1 = None
    for r in g[(g.origin == "AFTER_RECORDED_CLOSE") & (g.reentry_lag_s <= 60)].itertuples():
        if r.prev_order in single.index and covered(single.open_time[r.prev_order]) and covered(r.open_time):
            c1 = (r, single.loc[r.prev_order]); break
    c2 = None
    k = L[(L.start_confidence == "HIGH") & (L.start_confidence.shift(-1) == "HIGH") & (L.orphans == 0) & (L.final_group_n >= 3) & (L.final_group_net > 0)]
    for r in k.itertuples():
        grp = P[P.group == L.preceding_group.shift(-1)[r.Index]]
        if (grp.net < 0).any() and covered(r.start) and covered(r.end):
            c2 = (r, grp); break
    worst = out["close_groups"].nsmallest(1, "net").iloc[0]
    return c1, c2, worst


def case_studies(out, ticks):
    seg, E, L, P = out["clock_segments"], out["event_stream"], out["cycles"], out["positions"]
    c1, c2, worst = pick_cases(out, ticks, seg)
    s = ["# Case studies\n", "Times are report times. Bid/ask is the last tick of that second after clock alignment. "
         "The order of events inside one second is not known for order placement and cancellation.\n"]
    s.append("## 1. Individual close and same-price re-entry\n")
    if c1:
        r, p = c1
        G = out["slot_generations"]
        ids = set(G[(G.cycle == r.cycle) & (G.slot == r.slot) & (G.price == r.price)].order) | {p.exit_order}
        ev = E[E.order.isin(ids)]
        s += [f"Cycle {r.cycle}, level {r.slot} at {r.price}. The position made ${p.net} and closed alone; the level was re-placed {r.reentry_lag_s:.0f} s later.\n",
              _timeline(ev, ticks, seg, collapse=False)]
        a, b = to_market_time(pd.Series([p.open_time, p.close_time]), seg)
        i, j = np.searchsorted(ticks.T, [a.value // 10**6, b.value // 10**6 + 999])
        path = (ticks.B[i:j] - p.open_price) if p.type == "buy" else (p.open_price - ticks.A[i:j])
        if len(path):
            s.append(f"Best move in favour ${np.nanmax(path):.2f}, worst ${np.nanmin(path):.2f}, at exit ${path[-1]:.2f}. This is consistent with several exit rules and proves none.\n")
    else:
        s.append("No example met the selection rule.\n")
    s.append("## 2. Profitable group close followed by a new grid\n")
    if c2:
        r, grp = c2
        ev = E[(E.time >= r.start) & (E.time <= r.end + pd.Timedelta("10s"))]
        s += [f"Cycle {r.cycle}: {len(grp)} positions closed together for ${grp.net.sum():.2f} ({(grp.net > 0).sum()} winners, {(grp.net < 0).sum()} losers). Whole-cycle recorded P/L ${r.realized_net}. New ladder after {L.restart_delay_s[r.Index + 1]:.0f} s.\n",
              _timeline(ev, ticks, seg)]
    else:
        s.append("No example met the selection rule.\n")
    grp = P[P.group == worst.group]
    cyc = L[L.cycle == grp.cycle.iloc[0]].iloc[0]
    ev = E[(E.time >= cyc.start) & (E.time <= cyc.end + pd.Timedelta("10s"))]
    s += ["## 3. Largest losing liquidation\n",
          f"Cycle {cyc.cycle}: {len(grp)} positions, {worst.lots} lots, closed {worst['first']} to {worst['last']} for ${worst.net}. Exit types: {grp.exit_kind.value_counts().to_dict()}.\n",
          _timeline(ev, ticks, seg),
          "Closed positions:\n", table(grp[["open_time", "slot", "type", "volume", "open_price", "close_price", "net", "source_row"]])]
    return "\n".join(s)


def write_all(facts, out, ticks):
    for name, text in (("data_quality", data_quality(facts, out)), ("event_reconstruction", reconstruction(facts, out)),
                       ("metrics_and_risk", risk(facts, out)), ("case_studies", case_studies(out, ticks))):
        (C.REPORTS / f"{name}.md").write_text(text, encoding="utf-8")
