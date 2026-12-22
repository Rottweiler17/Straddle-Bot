"""Recompute report metrics; drawdown and exposure from recorded events."""
import re

import numpy as np
import pandas as pd

from . import config as C


def _runs(net):
    runs = []
    for v in net:
        win = v >= 0                                   # MT5 counts break-even as a win
        if runs and runs[-1][0] == win:
            runs[-1][1] += 1; runs[-1][2] += v
        else:
            runs.append([win, 1, v])
    return pd.DataFrame(runs, columns=["win", "n", "sum"])


def recompute(t):
    D = t["deals"]
    out = D[D.direction == "out"]
    net = out[["commission", "fee", "swap", "profit"]].sum(axis=1).round(2)
    entry_cost = D[D.direction == "in"][["commission", "fee", "swap"]].sum().sum()
    gp, gl = net[net > 0].sum(), net[net < 0].sum() + entry_cost   # entry commission sits in gross loss
    win, long_ = net >= 0, out.type == "sell"                       # a sell deal closes a long
    peak = D.balance.cummax()
    dd = peak - D.balance
    i = dd.idxmax()
    start, n = D.balance.iloc[0], len(net)
    r = _runs(net)
    w, l = r[r.win], r[~r.win]
    pct = lambda k, m: f"{k} ({100 * k / m:.2f}%)"
    cnt = lambda q: f"{int(q.n)} ({q['sum']:.2f})"
    amt = lambda q: f"{q['sum']:.2f} ({int(q.n)})"
    return {
        "Total Net Profit": gp + gl, "Gross Profit": gp, "Gross Loss": gl, "Profit Factor": gp / -gl,
        "Expected Payoff": (gp + gl) / n, "Recovery Factor": (gp + gl) / dd.max(),
        "Balance Drawdown Absolute": start - D.balance.min(),
        "Balance Drawdown Maximal": f"{dd.max():.2f} ({100 * dd[i] / peak[i]:.2f}%)",
        "Balance Drawdown Relative": f"{100 * (dd / peak).max():.2f}% ({dd[(dd / peak).idxmax()]:.2f})",
        "Total Trades": n, "Short Trades (won %)": f"{(~long_).sum()} ({100 * win[~long_].mean():.2f}%)",
        "Long Trades (won %)": f"{long_.sum()} ({100 * win[long_].mean():.2f}%)",
        "Profit Trades (% of total)": pct(win.sum(), n), "Loss Trades (% of total)": pct((~win).sum(), n),
        "Largest profit trade": net.max(), "Largest loss trade": net.min(),
        "Average profit trade": gp / win.sum(), "Average loss trade": gl / (~win).sum(),
        "Maximum consecutive wins ($)": cnt(w.sort_values(["n", "sum"]).iloc[-1]),
        "Maximum consecutive losses ($)": cnt(l.sort_values(["n", "sum"], ascending=[True, False]).iloc[-1]),   # tie: larger loss
        "Maximal consecutive profit (count)": amt(w.loc[w["sum"].idxmax()]),
        "Maximal consecutive loss (count)": amt(l.loc[l["sum"].idxmin()]),
    }


def _nums(v):
    s = re.sub(r"(?<=\d)[ \u00a0](?=\d{3})", "", str(v))
    return [float(x) for x in re.findall(r"-?\d+\.?\d*", s)]


def compare(reported, ours):
    rows = []
    for m, r in zip(reported.metric, reported.reported):
        if m not in ours:
            rows.append((m, r, None, "NOT RECOMPUTED")); continue
        a, b = _nums(r), _nums(ours[m])
        ok = len(a) == len(b) and all(abs(x - y) <= max(.0051, 1e-6 * abs(x)) for x, y in zip(a, b))
        v = ours[m]
        rows.append((m, r, round(v, 6) if isinstance(v, float) else v, "MATCH" if ok else "DIFFERS"))
    return pd.DataFrame(rows, columns=["metric", "reported", "recomputed", "status"])


def reconcile(D):
    parts = D[["commission", "fee", "swap", "profit"]].sum(axis=1)
    err = (parts.cumsum() - D.balance).abs().max()
    ext = D[D.type == "balance"].profit
    return {"deposits": round(ext[ext > 0].sum(), 2), "withdrawals": round(ext[ext < 0].sum(), 2),
            "trading_net": round(parts[D.type != "balance"].sum(), 2),
            "final_balance": float(D.balance.iloc[-1]), "max_running_balance_error": round(float(err), 4)}


def settled_drawdown(D):
    """Balance drawdown sampled only once each burst of deals has finished booking."""
    last = (D.time.shift(-1) - D.time) > pd.Timedelta(seconds=C.CLUSTER_GAP_S)
    last.iloc[-1] = True
    b = D[last]
    peak = b.balance.cummax()
    dd = peak - b.balance
    i = dd.idxmax()
    return {"amount": round(dd[i], 2), "pct": round(100 * dd[i] / peak[i], 2), "at": str(b.time[i])}


def exposure(x):
    """Peak simultaneous exposure, sequenced by deal ticket (inferred closes have none and go first)."""
    ev = [(r.open_time, int(r.entry_deal), r.type, r.volume) for r in x.itertuples()]
    ev += [(r.close_time, 0 if pd.isna(r.exit_deal) else int(r.exit_deal), r.type, -r.volume)
           for r in x.itertuples() if pd.notna(r.close_time)]
    ev.sort(key=lambda e: (e[0], e[1]))
    n, lots, best = 0, {"buy": 0., "sell": 0.}, {}
    for t, _, s, v in ev:
        n += 1 if v > 0 else -1
        lots[s] += v
        for k, z in (("positions", n), ("gross_lots", lots["buy"] + lots["sell"]),
                     ("net_lots", abs(lots["buy"] - lots["sell"]))):
            if z > best.get(k, (0,))[0] + 1e-9:
                best[k] = (round(z, 2), str(t))
    return best


def equity_curve(P, D, m1, offsets, to_market_time):
    """Minute equity ESTIMATE from recorded positions at bar close and at a pessimistic bar extreme.

    The pessimistic series values every buy at the low and every sell at the high of the
    same minute, so it is a bound for hedged books, not something that necessarily occurred.
    Swap accrual and positions with unrecorded exits are excluded.
    """
    idx = m1.index
    lo, hi = np.zeros(len(idx)), np.zeros(len(idx))
    a = np.searchsorted(idx.values, to_market_time(P.open_time, offsets).dt.floor("min").values)
    b = np.searchsorted(idx.values, to_market_time(P.close_time, offsets).dt.floor("min").values)
    c, l, h = m1.close.values, m1.low.values, m1.high.values
    sp = m1.spread.values * .01
    for i, j, side, v, p in zip(a, b, P.type, P.volume, P.open_price):
        s = slice(i, j)                                # closing minute excluded: exit time inside it is unknown
        k = v * C.CONTRACT_SIZE
        if side == "buy":
            hi[s] += (c[s] - p) * k; lo[s] += (l[s] - p) * k
        else:
            hi[s] += (p - c[s] - sp[s]) * k; lo[s] += (p - h[s] - sp[s]) * k
    t = to_market_time(D.time, offsets).dt.floor("min").values
    j = np.searchsorted(t, idx.values, "right") - 1
    bal = np.where(j >= 0, D.balance.values[np.clip(j, 0, None)], np.nan)
    return pd.DataFrame({"balance": bal, "float_close": hi, "float_worst": lo, "equity_close": bal + hi,
                         "equity_worst": bal + lo}, index=idx).dropna()


def equity_drawdown(E, D):
    """Drawdown on trading equity with external cash flows removed from the peak comparison."""
    ext = D[D.type == "balance"]
    flow = pd.Series(ext.profit.values, index=ext.time).iloc[1:]       # after the initial deposit
    adj = pd.Series(0., index=E.index)
    for t, v in flow.items():
        adj[E.index >= t] += v
    peak = (E.equity_close - adj).cummax()
    out = {}
    for k in ("equity_close", "equity_worst"):
        dd = peak - (E[k] - adj)
        i = dd.idxmax()
        out[k] = {"amount": round(dd[i], 2), "pct_of_peak": round(100 * dd[i] / (peak[i] + adj[i]), 2), "at": str(i)}
    out["worst_float_close"] = (round(E.float_close.min(), 2), str(E.float_close.idxmin()))
    out["worst_float_bound"] = (round(E.float_worst.min(), 2), str(E.float_worst.idxmin()))
    return out
