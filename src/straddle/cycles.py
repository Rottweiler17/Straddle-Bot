"""Ladders, cycles, slot generations, close groups. Boundaries are candidates with a confidence label."""
import numpy as np
import pandas as pd

from . import config as C


def ladders(G):
    """A new ladder = B1 and S1 placed together (same few seconds), B1 above S1."""
    b, s = G[G.slot == "STR B1"], G[G.slot == "STR S1"]
    st = s.open_time.values
    out, used = [], set()
    for r in b.itertuples():
        d = np.abs((st - np.datetime64(r.open_time)) / np.timedelta64(1, "s"))
        for k in np.where(d <= C.LADDER_PAIR_S)[0]:
            q = s.iloc[k]
            if k not in used and q.price < r.price:
                used.add(k)
                out.append((min(r.open_time, q.open_time), r.price, q.price))
                break
    L = pd.DataFrame(out, columns=["start", "b1", "s1"]).sort_values("start").reset_index(drop=True)
    L["center"] = ((L.b1 + L.s1) / 2).round(3)
    L["spacing"] = ((L.b1 - L.s1) / 2).round(3)
    L["spacing_pct"] = (L.spacing / L.center * 100).round(4)
    L["end"] = L.start.shift(-1)
    L.insert(0, "cycle", np.arange(1, len(L) + 1))
    return L


def assign_cycle(times, L):
    return np.searchsorted(L.start.values, pd.Series(times).values, "right")   # 0 = before first ladder


def close_groups(P):
    q = P.sort_values(["close_time", "exit_deal"]).copy()
    q["group"] = (q.close_time.diff() > pd.Timedelta(seconds=C.CLUSTER_GAP_S)).cumsum() + 1
    g = q.groupby("group").agg(first=("close_time", "min"), last=("close_time", "max"), n=("net", "size"),
                               lots=("volume", "sum"), net=("net", "sum"),
                               winners=("net", lambda s: int((s > 0).sum())),
                               stop_outs=("exit_kind", lambda s: int((s == "BROKER_STOP_OUT").sum())))
    return q, g.round(2).reset_index()


def score_cycles(L, G, P, orphans, groups):
    """Score each ladder start on independent evidence that the previous cycle really ended."""
    P = P.assign(cycle=assign_cycle(P.open_time, L))
    orphans = orphans.assign(cycle=assign_cycle(orphans.open_time, L))
    done = G.done_time.fillna(pd.Timestamp.max)
    rows = []
    for r in L.itertuples():
        t = r.start
        alive = int(((G.open_time < t) & (done > t)).sum())
        fresh = int(((G.open_time >= t) & (G.open_time <= t + pd.Timedelta(seconds=C.LADDER_BUILD_S))).sum())
        n_open = int(((P.open_time < t) & (P.close_time > t)).sum())
        ended = max(P.close_time[P.close_time <= t].max(), done[done <= t].max())
        prev = groups[groups["last"] <= t].tail(1)
        rows.append({"old_orders_alive": alive, "ladder_orders": fresh, "open_at_start": n_open,
                     "restart_delay_s": (t - ended).total_seconds(),
                     "preceding_group": int(prev.group.iloc[0]) if len(prev) else pd.NA})
    L = pd.concat([L, pd.DataFrame(rows)], axis=1)
    pts = (L.old_orders_alive == 0).astype(int) + (L.open_at_start == 0) + (L.ladder_orders >= C.LADDER_MIN_ORDERS)
    L["start_confidence"] = pts.map({3: "HIGH", 2: "MEDIUM", 1: "LOW", 0: "AMBIGUOUS"})
    a = P.groupby("cycle").agg(closed=("net", "size"), realized_net=("net", "sum"))
    L = L.merge(a, on="cycle", how="left").merge(orphans.groupby("cycle").size().rename("orphans"), on="cycle", how="left")
    L[["closed", "orphans"]] = L[["closed", "orphans"]].fillna(0).astype(int)
    L["realized_net"] = L.realized_net.fillna(0).round(2)
    # Final close group of cycle k = last group before ladder k+1, if it falls inside cycle k.
    nxt = L.preceding_group.shift(-1)
    inside = nxt.map(groups.set_index("group")["last"]) >= L.start
    nxt = nxt.where(inside)
    L["final_group_net"] = nxt.map(groups.set_index("group").net)
    L["final_group_n"] = nxt.map(groups.set_index("group").n)
    return L, P, orphans


def slot_generations(G, P, orphans, L):
    """Successive orders for the same cycle + slot + price, with what became of the previous one."""
    g = G.assign(cycle=assign_cycle(G.open_time, L)).sort_values(["open_time", "order"])
    close, orph = P.set_index("position").close_time, set(orphans.position)
    k = ["cycle", "slot", "price"]
    g["generation"] = g.groupby(k).cumcount() + 1
    g["prev_order"] = g.groupby(k).order.shift()
    g["prev_state"] = g.groupby(k).state.shift()

    def kind(r):
        if pd.isna(r.prev_order):
            return "FIRST"
        if r.prev_state != "filled":
            return "AFTER_" + str(r.prev_state).upper()
        if r.prev_order in close.index:
            return "AFTER_RECORDED_CLOSE"
        return "AFTER_UNRECORDED_EXIT" if r.prev_order in orph else "AFTER_OTHER"
    g["origin"] = [kind(r) for r in g.itertuples()]
    prev_close = g.prev_order.map(close)
    g["reentry_lag_s"] = (g.open_time - prev_close).dt.total_seconds()
    return g


def orphan_evidence(orphans, gens, L, ticks, offsets, to_market_time):
    """Bound each missing exit in time and measure where price stood when its level reappeared."""
    o = orphans[["source_row", "position", "slot", "type", "volume", "price", "open_time", "cycle"]].copy()
    nxt = gens[gens.origin == "AFTER_UNRECORDED_EXIT"].set_index("prev_order").open_time
    o["level_replaced_at"] = o.position.map(nxt)
    o["latest_exit_bound"] = o.level_replaced_at.fillna(o.cycle.map(L.set_index("cycle").end))
    known = o.level_replaced_at.notna()
    sub = o[known].drop(columns="open_time").rename(columns={"level_replaced_at": "open_time"})
    o["move_when_replaced"] = replacement_distance(sub, ticks, offsets, to_market_time)
    return o


def replacement_distance(q, ticks, offsets, to_market_time):
    """Price move in favour of the earlier position at the moment its level was re-placed."""
    res = {}
    for i, when in to_market_time(q.open_time, offsets).items():
        bid, ask = ticks.quote(when)
        res[i] = round(bid - q.price[i] if q.type[i].startswith("buy") else q.price[i] - ask, 2)
    return pd.Series(res, dtype=float).dropna()
