"""Give each candidate the recorded ladder of every cycle and see whether it closes when the EA did."""
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from .. import config as C, market
from ..reporting import q, table
from . import data
from .candidate import CloseRules, GridClose, GridEA, GridRules, spike_ratio
from .engine import Engine
from .execution import Schedule, ms
from .validate import _tables

HOLDOUT_START = "2026-12-10"
AFTER = 6 * 3_600_000                                         # keep looking this long after the recorded close
flat = lambda x: Schedule((("2026-10-01", x),))
two = lambda a, b: Schedule((("2026-10-13", a), ("2026-11-25", b)))

RULES = {
    "candidate": CloseRules(),
    "no spike guard": CloseRules(spike_multiple=0),
    "spike 3": CloseRules(spike_multiple=3.0), "spike 3.5": CloseRules(spike_multiple=3.5),
    "spike 4.5": CloseRules(spike_multiple=4.5), "spike 5": CloseRules(spike_multiple=5.0),
    "spike 4 / 14 bars": CloseRules(spike_period=14),
    "gross target 8.40 / 6.35": CloseRules(target=two(8.4, 6.35), commissions_reserved=0),
    "one commission 8.20 / 6.15": CloseRules(target=two(8.2, 6.15), commissions_reserved=1),
    "fixed $12": CloseRules(target=flat(12.0)), "fixed $7": CloseRules(target=flat(7.0)),
    "0.35% of balance": CloseRules(target=flat(.35), target_unit="balance_pct"),
    "1.5 x spacing": CloseRules(target=flat(1.5), target_unit="spacing"),
}


def cycle_inputs(lo, hi):
    """Recorded ladders and outcomes for cycles inside [lo, hi].

    First list: cycles nothing outside the grid rule touched. Second: cycles with individual, missing or re-placed exits.
    """
    gens, P, O, D, seg = _tables()
    L = pd.read_csv(C.PROCESSED / "cycles.csv", parse_dates=["start"])
    mt = lambda x: market.to_market_time(x, seg).values.astype("datetime64[ms]").astype("i8")
    L["m"] = mt(L.start)
    P["m_close"] = mt(P.close_time)
    L["gid"] = L.preceding_group.shift(-1)
    out, touched = [], []
    for r in L[(L.m >= lo) & (L.m <= hi)].itertuples():
        p = P[P.cycle == r.cycle]
        fin = p[p.group == r.gid]
        g = gens[(gens.cycle == r.cycle) & (gens.source_section == "Orders")]
        if not len(fin) or fin.m_close.max() > hi:
            continue
        dest = touched if r.orphans or len(fin) != len(p) or (g.generation > 1).any() else out
        g = g[g.generation == 1]
        dest.append({"cycle": r.cycle, "start": r.start, "m": int(r.m), "spacing": r.spacing, "close": int(fin.m_close.min()),
                    "n": len(fin), "net": float(p.net.sum()), "missing_exits": int(r.orphans), "slots": frozenset(fin.slot),
                    "balance": float(D.balance[D.time < r.start].iloc[-1]),
                    "orders": [(x.type.split()[0], x.price, x.volume, x.slot) for x in g.itertuples()]})
    return out, touched


def _job(a):
    lo, hi, names = a
    T, B, A = data.load_cached_ticks()
    m1 = market.load_m1(C.M1_CSV)
    i, j = np.searchsorted(T, [lo, hi + 1])
    T, B, A = T[i:j], B[i:j], A[i:j]
    ratio = {n: spike_ratio(T, B, m1, n) for n in {RULES[k].spike_period for k in names}}
    cyc, touched = cycle_inputs(lo, hi)
    rows = []
    for name in names:
        r = RULES[name]
        for c in cyc:
            e = Engine(T, B, A, c["balance"])
            s = GridClose(c["orders"], r, ratio[r.spike_period], c["spacing"])
            e.run(s, pd.Timestamp(c["m"] + 999, unit="ms"), pd.Timestamp(min(c["close"] + AFTER, hi), unit="ms"))
            d = (s.closed_at - c["close"]) / 1000 if s.closed_at else np.nan
            rows.append({"rule": name, "cycle": c["cycle"], "start": c["start"], "recorded_n": c["n"], "engine_n": s.n,
                         "reason": s.reason or "NONE", "delay_s": d, "recorded_net": c["net"],
                         "engine_net": round(sum(x["net"] for x in e.trades), 2) if s.reason else np.nan,
                         "same_positions": frozenset(x["tag"] for x in e.trades) == c["slots"]})
    alone = []
    if "candidate" in names:                                  # what the rules alone would have done with touched cycles
        r = RULES["candidate"]
        for c in touched:
            e = Engine(T, B, A, c["balance"])
            s = GridClose(c["orders"], r, ratio[r.spike_period], c["spacing"])
            e.run(s, pd.Timestamp(c["m"] + 999, unit="ms"), pd.Timestamp(hi, unit="ms"))
            alone.append({"cycle": c["cycle"], "start": c["start"], "missing_exits": c["missing_exits"], "recorded_net": c["net"],
                          "rules_alone_net": round(e.equity() - c["balance"], 2), "reason": s.reason or "STILL OPEN",
                          "recorded_hours": round((c["close"] - c["m"]) / 3.6e6, 1),
                          "rules_alone_hours": round(((s.closed_at or hi) - c["m"]) / 3.6e6, 1),
                          "worst_equity_drop": round(e.max_dd[0], 2)})
    return pd.DataFrame(rows), pd.DataFrame(alone)


def _free(a):
    """Free run of the candidate over one window, next to what the account recorded."""
    lo, hi = a
    T, B, A = data.load_cached_ticks()
    i, j = np.searchsorted(T, [lo, hi + 1])
    T, B, A = T[i:j], B[i:j], A[i:j]
    _, P, O, D, seg = _tables()
    m = market.to_market_time(P.close_time, seg)
    P = P[(m >= pd.Timestamp(lo, unit="ms")) & (m <= pd.Timestamp(hi, unit="ms"))]
    e = Engine(T, B, A, D.balance[market.to_market_time(D.time, seg) < pd.Timestamp(lo, unit="ms")].iloc[-1])
    s = GridEA(GridRules(), spike_ratio(T, B, market.load_m1(C.M1_CSV), 50))
    e.run(s, pd.Timestamp(lo, unit="ms"), pd.Timestamp(hi, unit="ms"))
    c = pd.DataFrame(s.cycles)
    g = P.groupby("cycle").net.sum()
    return {"window": f"{pd.Timestamp(lo, unit='ms'):%b %d} - {pd.Timestamp(hi, unit='ms'):%b %d}",
            "cycles recorded": P.cycle.nunique(), "cycles engine": len(c),
            "net recorded": round(P.net.sum(), 2), "net engine": round(c.net.sum(), 2),
            "worst cycle recorded": round(g.min(), 2), "worst cycle engine": c.net.min(),
            "spike closes engine": int((c.reason == "SPIKE").sum()), "open P/L at end": round(e.floating(), 2),
            "worst cycle engine opened": str(pd.Timestamp(int(c.opened[c.net.idxmin()]), unit="ms").floor("s")),
            "equity reached zero": str(pd.Timestamp(e.ruined_at, unit="ms").floor("s")) if e.ruined_at else "no",
            "max equity drawdown engine %": round(100 * e.max_dd[1], 1), "max positions engine": e.max_positions}


def score(x):
    m = x.delay_s.abs() <= 60
    lost = x.recorded_net < 0
    return pd.Series({"cycles": len(x), "close within 3 s": (x.delay_s.abs() <= 3).mean(), "within 60 s": m.mean(),
                      "same positions": x.same_positions.mean(), "too early": (x.delay_s < -60).mean(),
                      "too late or never": ((x.delay_s > 60) | x.delay_s.isna()).mean(),
                      "losing cycles matched": (m & lost).sum() / max(lost.sum(), 1), "losing cycles": lost.sum(),
                      "median net error": (x.engine_net - x.recorded_net)[m].abs().median()}).round(3)


def run(holdout):
    T, _, _ = data.load_cached_ticks()
    cut = ms(HOLDOUT_START)
    w = [(a, b) for a, b in data.tick_windows(T) if (a >= cut) == holdout]
    names = list(RULES)
    jobs = [(a, b, names[k::3]) for a, b in w for k in range(3)]
    with ProcessPoolExecutor(3) as pool:
        free = pool.map(_free, w)
        res = list(pool.map(_job, jobs))
        free = pd.DataFrame(list(free))
    x = pd.concat([r[0] for r in res])
    return x, pd.concat([r[1] for r in res if len(r[1])]), free


def write(tag, s, x, touched, free):
    c = x[(x.rule == "candidate")]
    miss = c[~(c.delay_s.abs() <= 60)].drop(columns="rule").round(2)
    (C.REPORTS / f"close_rules_{tag}.md").write_text("\n".join([
        f"# Grid-close rules: {tag} period\n",
        "Each rule gets the ladder the account really placed and must close it when the account did. "
        "The candidate is a hypothesis that reproduces timing; it is not the EA's code.\n",
        "## Scores on untouched cycles\n", table(s.reset_index()),
        "## Cycles the candidate misses by more than 60 s\n", table(miss),
        "## Cycles with individual, missing or re-placed exits\n",
        "Excluded above. `rules_alone_net` is what the candidate would have made with the original lots and no other intervention. "
        "Recorded P/L omits positions whose exit is missing.\n",
        f"Total recorded ${touched.recorded_net.sum():.2f}; rules alone ${touched.rules_alone_net.sum():.2f}.\n",
        table(touched.sort_values("rules_alone_net")),
        "## Free run\n",
        "The candidate runs unattended from the start of each window. The pause length after a spike is a placeholder, there are no "
        "individual exits, and margin calls are not modelled, so this shows risk and is not a forecast.\n",
        table(free.set_index("window").T.reset_index().rename(columns={"index": "measure"}))]), encoding="utf-8")


def main():
    t0, holdout = time.time(), "--holdout" in sys.argv
    x, touched, free = run(holdout)
    tag = "holdout" if holdout else "fit"
    x.to_csv(C.PROCESSED / f"rule_test_{tag}.csv", index=False)
    s = x.groupby("rule").apply(score).loc[list(RULES)]
    s.to_csv(C.PROCESSED / f"rule_scores_{tag}.csv")
    free.to_csv(C.PROCESSED / f"free_run_{tag}.csv", index=False)
    print(free.set_index("window").T.to_string())
    touched.to_csv(C.PROCESSED / f"touched_cycles_{tag}.csv", index=False)
    write(tag, s, x, touched, free)
    print(touched.sort_values("rules_alone_net").head(8).to_string())
    print(f"{tag}: {len(touched)} touched cycles; recorded {touched.recorded_net.sum():.2f}, rules alone {touched.rules_alone_net.sum():.2f}\n{s.to_string()}\n{time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
