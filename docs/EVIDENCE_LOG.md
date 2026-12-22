# Evidence log

Figures are produced by `python run.py` and `python replay.py`; see `reports/`. Labels follow the project handoff.

## Confirmed in the source data
- 2,952 entries = 2,763 closed + 3 open + 186 with no recorded exit. Handoff counts of 5,739 deals and 17,374 orders are wrong: 5,717 and 17,373.
- 22 of 23 report metrics recompute. The Sharpe ratio does not, because its formula is not known here.
- Ladders are symmetric: the B1-S1 distance is twice the level spacing. 700 of 710 ladders have 20 orders in their first minute.
- Lots by level: 1-3 use 0.01; 4-6 mostly 0.05, later 0.06; 7-10 mostly 0.20, later 0.12. A few October ladders differ.
- The Nov 18 02:23 loss carries the EA's close comment on all 12 positions; it is not marked as a broker stop-out.
- Four closes on Nov 16 and 18 are marked as broker stop-outs.
- Tick data is absent Nov 19 19:23 to Nov 26 10:12 and Dec 4 04:32 to Dec 10 02:04.

## Strong inference
- Spacing is 0.125% of the ladder centre for every ladder from Oct 14 20:15. It was about 0.02% on Oct 7-8.
- A new ladder normally starts about 32 s after the old one is fully closed. Cause (timer, cooldown or processing) unknown.
- History up to about Nov 12 was copied onto the present server (unbroken ticket run; last ladder's tickets precede October's).
- From Oct 13 the EA's `STR CLOSE` comment marks whole-grid closes almost exclusively. Individual closes mostly have no comment, or no recorded exit at all.
- The report clock shifts against market data on about Nov 1, Nov 10 and Nov 13.

- Each new grid is centred on the current price when it is placed (302 grids: median error $0.08). The midpoint fits slightly better than bid or ask, too narrowly to be sure which is used.
- Buy stops trigger on ask and sell stops on bid.

## Hypothesis
- Many positions without an exit were losing when they disappeared, which would flatter recorded results.
- Whole-grid profit closes aim at some P/L target. The median is about $6.4 with a middle half of about $4.8 to $8.2; the rule is not fitted and a fixed $12 is not supported.
- Broker stop-outs came from a temporary margin or leverage change.

## Unknown
- What happened to the 186 positions, and their P/L.
- Individual exit rule, profit-close rule, loss-close rule.
- Broker time zone, margin rules, why swap stops after Nov 18, and why commission stops on Dec 17.

## Risk figures to use
- Balance drawdown 63.80% as reported, 45.5% once each burst of closes has settled. The low point is a mid-close artefact.
- Estimated equity drawdown about 73% (M1 closes, recorded positions only) on Nov 18.

## Cross-check with the one-day export
The one-day report export (made 7 minutes before the main report) holds the same deals for its window and also
shows no exit for that day's affected positions. The gap is therefore not specific to the long export, but both files
come from the same terminal and server, so this does not explain it.
