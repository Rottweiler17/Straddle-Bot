"""One command: raw files -> validated tables -> reports."""
import json
import time
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from . import config as C, cycles, linkage, market, metrics, parser, reporting


def main():
    t0 = time.time()
    C.PROCESSED.mkdir(parents=True, exist_ok=True)
    C.REPORTS.mkdir(exist_ok=True)
    files = [C.REPORT_XLSX, C.M1_CSV, C.TICKS_CSV]
    for f in files:
        if not f.exists():
            raise SystemExit(f"missing input file: {f}")
    with ProcessPoolExecutor(C.TICK_WORKERS) as pool:
        tables_job = pool.submit(parser.parse, str(C.REPORT_XLSX))
        hashes = list(pool.map(market.sha256, map(str, files)))
        T, B, A, blank = market.load_ticks(C.TICKS_CSV, hashes[2], C.PROCESSED, pool, C.TICK_WORKERS)
        m1 = market.load_m1(C.M1_CSV)
        t = tables_job.result()
    ticks = market.Ticks(T, B, A)
    print(f"loaded inputs in {time.time() - t0:.0f}s")

    D = t["deals"]
    P, orphans, link_stats = linkage.link(t)
    offsets = market.clock_segments(D[D.direction.notna()], m1)
    G = linkage.grid_orders(t["orders"], t["working_orders"])
    L = cycles.ladders(G)
    P, groups = cycles.close_groups(P)
    L, P, orphans = cycles.score_cycles(L, G, P, orphans, groups)
    gens = cycles.slot_generations(G, P, orphans, L)
    oev = cycles.orphan_evidence(orphans, gens, L, ticks, offsets, market.to_market_time)
    events = linkage.event_stream(t)

    fills = D[D.direction.notna()].copy()
    fills["market_time"] = market.to_market_time(fills.time, offsets)
    fills["price_error"] = [ticks.nearest_error(w, p, s) for w, p, s in zip(fills.market_time, fills.price, fills.type)]

    comp = metrics.compare(t["report_metrics"], metrics.recompute(t))
    eq = metrics.equity_curve(P, D, m1, offsets, market.to_market_time)
    openp = t["open_positions"].assign(close_time=pd.NaT)
    cols = ["open_time", "close_time", "type", "volume"]
    seq = D[D.order.notna()].set_index("order").deal
    rec = pd.concat([P, openp])[cols + ["position", "exit_deal"]]
    extra = oev.rename(columns={"latest_exit_bound": "close_time"})[cols + ["position"]]
    scen = pd.concat([rec, extra])
    rec, scen = (x.assign(entry_deal=x.position.map(seq)) for x in (rec, scen))
    facts = {
        "files": [{"name": f.name, "bytes": f.stat().st_size, "sha256": h} for f, h in zip(files, hashes)],
        "sections": {k: len(v) for k, v in t.items()},
        "m1": market.m1_quality(m1), "ticks": market.tick_quality(T, B, A, *blank),
        "linkage": link_stats, "reconciliation": metrics.reconcile(D),
        "raw_balance_drawdown": metrics.recompute(t)["Balance Drawdown Maximal"],
        "settled_balance_drawdown": metrics.settled_drawdown(D),
        "equity_estimate": metrics.equity_drawdown(eq, D),
        "exposure_recorded_only": metrics.exposure(rec),
        "exposure_if_unrecorded_exits_at_latest_bound": metrics.exposure(scen),
    }
    out = {**t, "positions": P, "orphans": oev, "cycles": L, "close_groups": groups, "slot_generations": gens,
           "event_stream": events, "clock_segments": offsets, "fill_check": fills, "metric_comparison": comp}
    for k, v in out.items():
        v.to_csv(C.PROCESSED / f"{k}.csv", index=False)
    eq.round(2).to_csv(C.PROCESSED / "equity_estimate_m1.csv")
    # Report-only extras (not tables): ticket contiguity and the control for the missing-exit measure.
    cut = pd.Timestamp("2026-11-13")
    ot, dt = t["orders"], D
    ids_o, ids_d = ot.order[ot.open_time < cut], dt.deal[dt.time < cut]
    out["tickets"] = {"orders": len(ids_o), "order_span": int(ids_o.max() - ids_o.min() + 1),
                      "deals": len(ids_d), "deal_span": int(ids_d.max() - ids_d.min() + 1)}
    facts["tickets"] = out["tickets"]
    out["reentry_control"] = cycles.replacement_distance(gens[gens.origin == "AFTER_RECORDED_CLOSE"], ticks,
                                                         offsets, market.to_market_time)
    (C.PROCESSED / "facts.json").write_text(json.dumps(facts, indent=1, default=str))
    reporting.write_all(facts, out, ticks)
    print(f"done in {time.time() - t0:.0f}s; reports in {C.REPORTS}")
    return facts, out


if __name__ == "__main__":
    main()
