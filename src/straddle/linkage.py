"""Order -> deal -> position linkage and the chronological event stream."""
import numpy as np
import pandas as pd

SLOT = r"^STR ([BS])(\d+)$"


def classify_exit(comment):
    c = "" if comment is None or comment != comment else str(comment)
    if c == "STR CLOSE":
        return "EA_CLOSE"
    if c.startswith("[so"):
        return "BROKER_STOP_OUT"
    if c.startswith("[sl"):
        return "STOP_LOSS"
    return "NO_COMMENT" if not c else "OTHER"


def link(t):
    """Return (positions, orphans). An orphan is an entry with no recorded exit that is not open."""
    P, D, O, W = t["positions"].copy(), t["deals"], t["orders"], t["open_positions"]
    ins, outs = D[D.direction == "in"], D[D.direction == "out"]
    e = ins[["order", "deal", "comment", "volume", "price", "commission"]].rename(columns={
        "order": "position", "deal": "entry_deal", "comment": "slot", "volume": "entry_volume",
        "price": "entry_deal_price", "commission": "entry_commission"})
    P = P.merge(e, on="position", how="left", validate="one_to_one")
    # The report gives no position id on exit deals. Match on the full fill signature; when
    # several positions share a signature the pairing within that set is arbitrary and flagged.
    P["side_out"] = np.where(P.type == "buy", "sell", "buy")
    kp = ["close_time", "side_out", "volume", "close_price", "profit"]
    x = outs.rename(columns={"time": "close_time", "type": "side_out", "price": "close_price",
                             "deal": "exit_deal", "order": "exit_order", "comment": "exit_comment"})
    x = x[kp + ["exit_deal", "exit_order", "exit_comment"]].copy()
    P["n"], x["n"] = P.groupby(kp).cumcount(), x.groupby(kp).cumcount()
    P["exit_link_ambiguous"] = P.groupby(kp).position.transform("size") > 1
    P = P.merge(x, on=kp + ["n"], how="left", validate="one_to_one").drop(columns=["n", "side_out"])
    P["exit_kind"] = P.exit_comment.map(classify_exit)
    P["net"] = P[["commission", "swap", "profit"]].sum(axis=1).round(2)
    known = set(P.position) | set(W.position)
    orphans = ins[~ins.order.isin(known)].copy()
    orphans = orphans.rename(columns={"order": "position", "comment": "slot", "time": "open_time"})
    stats = {"entry_deals": len(ins), "exit_deals": len(outs), "closed_positions": len(P),
             "open_positions": len(W), "orphans": len(orphans),
             "positions_with_entry_deal": int(P.entry_deal.notna().sum()),
             "positions_with_exit_deal": int(P.exit_deal.notna().sum()),
             "ambiguous_exit_links": int(P.exit_link_ambiguous.sum()),
             "unused_exit_deals": int((~outs.deal.isin(P.exit_deal)).sum()),
             "deals_with_order_row": int(D[D.direction.notna()].order.isin(O.order).sum()),
             "trade_deals": int(D.direction.notna().sum()),
             "filled_orders_without_deal": int((~O[O.state == "filled"].order.isin(D.order)).sum())}
    return P, orphans, stats


def grid_orders(orders, working):
    cols = ["source_section", "source_row", "order", "type", "volume", "price", "open_time", "done_time",
            "state", "comment"]
    w = working.copy()
    w["done_time"] = pd.NaT
    g = pd.concat([orders[cols], w[cols]], ignore_index=True)
    m = g.comment.fillna("").str.extract(SLOT)
    g["side"], g["level"] = m[0], pd.to_numeric(m[1])
    g = g[g.side.notna()].rename(columns={"comment": "slot"})
    g["level"] = g.level.astype(int)
    return g.sort_values(["open_time", "order"]).reset_index(drop=True)


def event_stream(t):
    O, D, W = t["orders"], t["deals"], t["working_orders"]
    pend = pd.concat([O[O.type.str.contains("stop")], W], ignore_index=True)
    a = pd.DataFrame({"time": pend.open_time, "event": "ORDER_PLACED", "rank": 3, "order": pend.order,
                      "type": pend.type, "volume": pend.volume, "price": pend.price, "comment": pend.comment,
                      "source_section": pend.source_section, "source_row": pend.source_row})
    c = O[O.type.str.contains("stop") & (O.state != "filled")]
    b = pd.DataFrame({"time": c.done_time, "event": "ORDER_" + c.state.str.upper(), "rank": 2, "order": c.order,
                      "type": c.type, "volume": c.volume, "price": c.price, "comment": c.comment,
                      "source_section": c.source_section, "source_row": c.source_row})
    names = {"in": "ENTRY", "out": "EXIT"}
    d = pd.DataFrame({"time": D.time, "event": D.direction.map(names).fillna("BALANCE"), "rank": 1,
                      "order": D.order, "deal": D.deal, "type": D.type, "volume": D.volume, "price": D.price,
                      "profit": D.profit, "balance": D.balance, "comment": D.comment,
                      "source_section": D.source_section, "source_row": D.source_row})
    # One-second report resolution: order inside a second is a convention, not evidence.
    s = pd.concat([a, b, d], ignore_index=True)
    s = s.sort_values(["time", "rank", "deal", "order"], kind="mergesort").drop(columns="rank")
    return s.reset_index(drop=True)
