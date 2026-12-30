# Evidence log

Figures are produced by `python run.py`, `python replay.py` and `python rules.py [--holdout]`; see `reports/`. Labels follow the project handoff.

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
- **Profit close:** the whole grid closes when open P/L minus two entry commissions reaches a fixed cash amount: about $8.00 to Nov 24, $6.00 from Nov 25. Holdout: 90.6% of closes within 60 s, 75% within 3 s. Fixed $12, balance-percent and spacing-based targets do clearly worse. The date change means a setting was changed. After commission ended on Dec 17 the fit weakens (79% within 60 s) and recorded closes come slightly earlier, so the amount or its cost allowance may have changed again.
- Some recorded losses were profit closes that filled badly, such as Dec 2 01:00: about +$13 on screen, -$351 filled at the market open.
- From Oct 13 to Nov 19 there is no routine individual close. Individual exits start on Nov 20, carry no EA comment and show no consistent trailing distance.

## Hypothesis
- Many positions without an exit were losing when they disappeared, which would flatter recorded results.
- **Spike guard:** the grid also closes, at any P/L, when a 5-minute bar's true range reaches about 4 times its 50-bar average, then trading pauses. All 34 pauses that end on a 5-minute mark (to Dec 9) began in an unusually large bar. The exact level is uncertain, it fires wrongly in some cycles, and the holdout had too few cases to confirm it.
- The later individual exits were made by hand or by another tool, not by the EA's own rule.
- Broker stop-outs came from a temporary margin or leverage change.

## Unknown
- What happened to the 186 positions, and their P/L.
- What ends a pause (0.3 to 5.4 hours, on a 5-minute mark). About 10,000 simple volatility rules were tried and none fits.
- Whether any loss limit exists besides the spike guard. No cash or percent limit fits the large losses.
- Who or what made the individual exits.
- Broker time zone, margin rules, why swap stops after Nov 18, and why commission stops on Dec 17.

## Lot-size experiment (candidate rules, simulated weeks; see reports/lot_sizes.md)
- No lot size shows a dependable profit. Fixed 0.01 averages between about -$125 and +$55 a week depending on data, costs and spike guard.
- The original lots win most weeks in most settings but have the largest losses: a drop of up to about $4,500 in one simulated week.
- With fixed 0.01 the largest simulated one-week drop is about $730. Losses over several weeks can add up to more.
- Doubling both lots and target exactly doubles every result, so it adds risk and no edge.
- Whether the spike guard helps is unresolved: its pause length is a placeholder.
- Runs overlap and tick data covers only three short windows, so treat differences between fixed lots as noise.

## Loss limits (our own addition, not original behaviour; see reports/loss_limits.md)
- With the spike guard on, a $100 grid limit and $150 daily limit cut the largest simulated one-week drop at 0.01 lots to about $254. Without limits or guard it was about $610.
- These values were picked after seeing the results, and average weekly profit stays around zero (-$29 to +$22). They limit damage and are not evidence of an edge.

- **Correction:** the $254 figure is not a safe worst case. The same rules with no commission instead of $9 per lot had a largest one-week drop of about $430. Small cost changes reorder the trades, so treat every worst-week figure as a sample.

## Cent account (simulation; see reports/cent_account.md)
- A correctly sized cent account makes every amount 100 times smaller and leaves the strategy's odds unchanged.
- Drawdown as a share of the deposit falls only if the deposit is large next to the lot size, as on any account.
- Results did not get steadily worse with wider spreads. That is not believable as an effect, so it shows how noisy these runs are.

## Scope
The analysed account belongs to a third party. Its owner's manual actions and settings changes cannot be checked, so those
items stay UNKNOWN. The project's aim is a separate bot with similar behaviour, not a verified copy.

## Risk figures to use
- With the original lots, the candidate run unattended reaches zero equity on Dec 18, while the account gained $880 in that window. Small differences in grid position decide between a normal fortnight and ruin.
- Balance drawdown 63.80% as reported, 45.5% once each burst of closes has settled. The low point is a mid-close artefact.
- Estimated equity drawdown about 73% (M1 closes, recorded positions only) on Nov 18.

## Cross-check with the one-day export
The one-day report export (made 7 minutes before the main report) holds the same deals for its window and also
shows no exit for that day's affected positions. The gap is therefore not specific to the long export, but both files
come from the same terminal and server, so this does not explain it.

## Settings search (our own bot, not the original EA)
- CONFIRMED (simulation): over Oct 9 - Dec 22 minute bars the default grid lost on average, with a drop of up to $1,055 per 0.01 lots. The earlier $254 and $430 figures covered single weeks only.
- HYPOTHESIS: 0.30% spacing, 5 levels, $40 target and $200 maximum loss does better. It won in both halves of the minute-bar data, but averaged -$33 to -$59 a week on real ticks. 72 settings were tried, so luck is a real explanation.
- Details: `reports/settings_and_sizes.md`; rerun with `python sizes.py`.

## News filter (our own bot, not the original EA)
- CONFIRMED (simulation): closing everything 20 minutes before confirmed US releases lowered the result in all three data sets, by about $100 a week per 0.01 lots on real ticks. Only blocking new grids changed little.
- UNKNOWN: the effect of ISM surveys and speeches (dates not confirmed), and of periods other than Oct 9 - Dec 22.
- Release times were matched to the price data by the jump at each release. Details: `reports/news_filter.md`.

## Trailing straddle (our own bot; idea from an advertising video, not the original EA)
- CONFIRMED (video frames): one stop order $3 from price that follows it, $5 stop, about $0.50 trail, lots = balance / 2000, spread $0.05. UNKNOWN: how it picks the side.
- CONFIRMED (simulation): on clean real ticks with market fills those rules lose. They only win with a $0.05 spread and perfect fills.
- HYPOTHESIS: a wide version (entry 2x, stop 4x, trail 16x the average 5-minute range, daytime only) makes money. Positive in all periods, but fragile to the trading hours.
- CONFIRMED (data): the tick file has broken quotes on Nov 10 19-20h that flip by up to $22. The trailing research skips the Nov 9-19 ticks. Earlier tick results for the grid bots that start on Nov 9-10 include them.

### Trailing straddle after 11 years of minute data (2026-12-29)
- CONFIRMED (Strategy Tester, 99% real ticks, 2026): version 1.00 made $1,214 on 0.01 lots with a 43% equity drop. Without its best 5 trades: $125.
- CONFIRMED (simulation, 2016-2026): swapping buy and sell gives about the same result, so the entry has no directional edge.
- STRONG INFERENCE: trades with the 50-day trend beat trades against it (11 years, t about 3; on 2026 real ticks the same sign, but within chance).
- HYPOTHESIS: version 1.10 is profitable. It lost in 2016-2021 and gained in 2022-2026.
- CONFIRMED: settings that were best in 2016-2021 were not better in 2022-2026 (rank correlation -0.11). Do not tune them further.

### Correction and the awx.prime reels (2026-12-30)
- CONFIRMED (data): the first 2026 minute file had a wrong clock in March and from late October, plus daily bars among the minutes. Fixed in `history.py`. Version 1.10 has smaller drawdowns than 1.00 but also made less in 2022-2026.
- CONFIRMED (frames): reel 1 is a replay of 16 Dec 2026, 12:25-13:10, with one order on each side of price, no target, spread 0.20.
- STRONG INFERENCE (frames): order distance and stop are about $1. Reel 2 is a stop grid with steps of about $1.90.
- CONFIRMED (simulation): the $1 straddle loses about $1,000-2,300 per 0.01 lots in 3 weeks of real ticks. See `reports/reel_ideas.md`.
