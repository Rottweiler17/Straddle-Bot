# Data quality

## Files

| name | bytes | sha256 |
|---|---|---|
| Last 3 month data.xlsx | 2946767 | 281539a9bf2c10dda49c578d552f2f3be5b3d0b299df51bd8cac69f30867afd7 |
| XAUUSD_M1_bars_3months.csv | 5057623 | 0de3dbc6b176fe49caff834f8827048600680c292710e04a8d4ec246407cf0a7 |
| XAUUSD_ticks.csv | 1312817103 | d1e101b8332ac6dac02316a022ff601f0e05ddb62c5ff7e57682f347172589b7 |

## Workbook sections

| table | rows |
|---|---|
| positions | 2763 |
| orders | 17373 |
| deals | 5717 |
| open_positions | 3 |
| working_orders | 16 |
| report_metrics | 23 |
| account_balance_events | 2 |

## M1 bars

| check | value |
|---|---|
| rows | 81435 |
| first | 2026-10-01 00:00:00 |
| last | 2026-12-22 00:00:00 |
| sorted | True |
| duplicates | 0 |
| invalid_ohlc | 0 |
| zero_spread_bars | 588 |
| max_spread_points | 62 |

Gaps over 75 minutes:

- 2026-10-03 00:59:00 -> 2026-10-05 01:00:00
- 2026-10-10 00:59:00 -> 2026-10-12 01:00:00
- 2026-10-17 00:59:00 -> 2026-10-19 01:00:00
- 2026-10-24 00:59:00 -> 2026-10-26 00:00:00
- 2026-10-30 23:59:00 -> 2026-11-02 01:00:00
- 2026-11-07 00:59:00 -> 2026-11-09 01:00:00
- 2026-11-13 23:59:00 -> 2026-11-16 01:00:00
- 2026-11-20 23:59:00 -> 2026-11-23 01:00:00
- 2026-11-26 21:29:00 -> 2026-11-27 01:00:00
- 2026-11-27 21:45:00 -> 2026-11-30 01:00:00
- 2026-12-04 23:59:00 -> 2026-12-07 01:00:00
- 2026-12-11 23:57:00 -> 2026-12-14 01:00:00
- 2026-12-18 23:59:00 -> 2026-12-21 01:00:00

## Ticks

| check | value |
|---|---|
| rows | 29290868 |
| first | 2026-11-09T13:19:17.017 |
| last | 2026-12-22T10:20:28.853 |
| backward_steps | 0 |
| same_millisecond | 2987 |
| exact_duplicates | 0 |
| blank_bid | 373518 |
| blank_ask | 379626 |
| nonpositive_bid | 0 |
| negative_spread | 0 |
| spread_percentiles | {'p1': 0.11, 'p50': 0.11, 'p95': 0.16, 'p99': 0.16, 'max': 38.33} |

A blank bid or ask means that side did not change; the previous value is carried forward.

**Multi-day gaps (more than a weekend). No tick-level claim is possible inside them:**

- 2026-11-19T19:23:56.899 -> 2026-11-26T10:12:39.598 (158.81 h)
- 2026-12-04T04:32:19.719 -> 2026-12-10T02:04:19.113 (141.53 h)

## Report clock against market data

Hours to add to a report timestamp. The true time zone is UNKNOWN.

| start | last_deal | offset_h | deals | match_rate |
|---|---|---|---|---|
| 2026-10-07 16:16:09 | 2026-10-30 21:43:19 | 1 | 2445 | 1 |
| 2026-11-02 02:02:00 | 2026-11-10 19:48:38 | 0 | 361 | 0.9917 |
| 2026-11-10 21:33:26 | 2026-11-12 19:55:32 | -1 | 117 | 1 |
| 2026-11-13 02:09:39 | 2026-12-22 12:36:24 | 0 | 2792 | 0.9937 |

## Fill check against ticks

Smallest gap between each reported fill and the quote within +/-2 s (buys: ask, sells: bid).

| n | p50 | p90 | p99 | min | max |
|---|---|---|---|---|---|
| 1993 | 0 | 0.05 | 0.18 | 0 | 8.67 |

Fills more than $0.50 from any nearby quote (10), unexplained:

| time | type | direction | price | price_error | comment |
|---|---|---|---|---|---|
| 2026-11-10 16:30:04 | sell | in | 4064.82 | 8.25 | STR S1 |
| 2026-11-10 16:30:04 | sell | in | 4059.73 | 8.67 | STR S2 |
| 2026-11-10 16:30:04 | sell | in | 4054.64 | 3.58 | STR S3 |
| 2026-11-10 16:30:05 | sell | out | 4054.62 | 3.56 | STR CLOSE |
| 2026-11-10 16:30:05 | buy | out | 4054.94 | 2.64 | STR CLOSE |
| 2026-11-10 16:30:06 | buy | out | 4059.13 | 1.13 | STR CLOSE |
| 2026-11-16 01:00:00 | sell | in | 3868.77 | 2.26 | STR S3 |
| 2026-12-01 01:00:00 | sell | in | 3623 | 1.25 | STR S2 |
| 2026-12-10 15:30:01 | buy | in | 3811.64 | 0.87 | STR B3 |
| 2026-12-21 15:45:43 | sell | in | 3628.29 | 0.65 | STR S4 |
