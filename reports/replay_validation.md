# Replay validation

The engine receives the recorded order placements, cancellations and close times. It decides on its own whether, when and at what price each stop order fills, and at what price each close executes. This tests the execution model only. It says nothing about why the EA acted.

## Summary by window

| measure | ticks Nov 09 - Nov 19 | ticks Nov 26 - Dec 04 | ticks Dec 10 - Dec 22 | M1 OHLC Oct 7 - 8 | M1 OHLC Oct 13 - Nov 9 | M1 OLHC Oct 7 - 8 | M1 OLHC Oct 13 - Nov 9 |
|---|---|---|---|---|---|---|---|
| cycles | 65 | 117 | 117 | 129 | 139 | 129 | 139 |
| recorded_fills | 256 | 378 | 392 | 914 | 453 | 914 | 453 |
| engine_filled | 251 | 377 | 387 | 803 | 431 | 783 | 428 |
| missed | 5 | 1 | 5 | 111 | 22 | 131 | 25 |
| cancelled_orders | 1047 | 2012 | 1990 | 1858 | 2368 | 1858 | 2368 |
| false_fills | 5 | 0 | 0 | 53 | 11 | 46 | 10 |
| fill_within_2s | 0.769 | 0.875 | 0.835 | 0.065 | 0.06 | 0.064 | 0.07 |
| fill_within_60s | 0.972 | 0.976 | 0.966 | 0.934 | 0.896 | 0.931 | 0.89 |
| entry_price_exact | 1 | 0.716 | 1 | 1 | 1 | 1 | 1 |
| exit_price_error_p50 | 0.13 | 0.1 | 0.1 | 0.78 | 1.27 | 0.79 | 1.21 |
| exit_price_error_p95 | 1.19 | 0.82 | 0.77 | 3.49 | 6.09 | 3.2 | 4.85 |
| recorded_net | -567.12 | 349.19 | 879.14 | 169.03 | 572.89 | 129.89 | 566.95 |
| engine_net | -554.38 | 336.07 | 919.61 | -262.32 | 71.68 | -233 | 493.88 |
| recorded_net_of_missed | 5.54 | 0.61 | 0.92 | -18.41 | 130.26 | 20.73 | 136.2 |
| cycle_net_error_p50 | 0.43 | 0.21 | 0.28 | 4.02 | 2.57 | 3.58 | 2.25 |
| cycle_net_error_p95 | 10.41 | 2.6 | 3.26 | 79.82 | 28.92 | 61.82 | 21.44 |
| unknown_exits | 12 | 42 | 36 | 1 | 2 | 1 | 2 |
| max_equity_dd | 1506.47 | 754.08 | 466.2 |  |  |  |  |
| max_equity_dd_pct | 71.45 | 31.78 | 14.47 |  |  |  |  |
| max_equity_dd_at | 2026-11-18 15:51:42 | 2026-12-02 01:00:00 | 2026-12-21 03:28:15 |  |  |  |  |
| min_equity | 601.83 | 1618.61 | 2112.57 |  |  |  |  |
| max_positions | 12 | 8 | 7 |  |  |  |  |
| max_gross_lots | 0.54 | 0.23 | 0.22 |  |  |  |  |
| max_equity_dd_if_unknown_held | 2373.88 | 754.08 | 466.2 |  |  |  |  |
| max_equity_dd_pct_if_unknown_held | 82.06 | 31.78 | 14.47 |  |  |  |  |
| max_equity_dd_at_if_unknown_held | 2026-11-13 08:48:19 | 2026-12-02 01:00:00 | 2026-12-21 03:28:15 |  |  |  |  |
| min_equity_if_unknown_held | 518.81 | 1618.61 | 1939.06 |  |  |  |  |
| max_positions_if_unknown_held | 12 | 9 | 9 |  |  |  |  |
| max_gross_lots_if_unknown_held | 0.7 | 0.24 | 0.24 |  |  |  |  |

Drawdown is measured on every tick within each window. The main figures leave out positions with no recorded exit; `_if_unknown_held` keeps them until the latest time they can have closed. The truth is unknown and may be outside both.

`engine_net` and `recorded_net` cover the same matched positions. Positions with no recorded exit are removed without P/L, as in the report.

## Tick windows: entry time error, seconds (engine minus report)

| n | p5 | p25 | p50 | p75 | p95 | min | max |
|---|---|---|---|---|---|---|---|
| 1015 | -0 | 0.26 | 0.62 | 0.93 | 18.69 | -662.48 | 19259.7 |

## Tick windows: exit price error, $ (engine minus report)

| n | p5 | p25 | p50 | p75 | p95 | min | max |
|---|---|---|---|---|---|---|---|
| 928 | -0.64 | -0.1 | 0.01 | 0.11 | 0.51 | -7.2 | 5.43 |

## Recorded fills the tick replay never triggered (11)

| window | order | slot | price | m_done | rec_net |
|---|---|---|---|---|---|
| ticks Nov 09 - Nov 19 | 17324674 | STR S1 | 4064.82 | 2026-11-10 16:30:04 | 9.79 |
| ticks Nov 09 - Nov 19 | 17324676 | STR S2 | 4059.73 | 2026-11-10 16:30:04 | 7.22 |
| ticks Nov 09 - Nov 19 | 17324678 | STR S3 | 4054.64 | 2026-11-10 16:30:04 | -4.58 |
| ticks Nov 09 - Nov 19 | 21327634 | STR S2 | 3853.64 | 2026-11-16 20:01:08 | -0.29 |
| ticks Nov 09 - Nov 19 | 23025751 | STR B6 | 3736.42 | 2026-11-19 07:30:00 | -6.6 |
| ticks Nov 26 - Dec 04 | 62727536 | STR B2 | 3668.61 | 2026-12-01 14:31:40 | 0.61 |
| ticks Dec 10 - Dec 22 | 115073469 | STR S3 | 3769.74 | 2026-12-10 08:13:32 |  |
| ticks Dec 10 - Dec 22 | 162731152 | STR B2 | 3685.96 | 2026-12-17 11:28:07 |  |
| ticks Dec 10 - Dec 22 | 167645307 | STR B2 | 3718.79 | 2026-12-17 20:26:03 | 0.29 |
| ticks Dec 10 - Dec 22 | 170076447 | STR B2 | 3686.54 | 2026-12-18 04:51:11 |  |
| ticks Dec 10 - Dec 22 | 176266876 | STR B2 | 3658.83 | 2026-12-18 23:55:22 | 0.63 |

## Fills more than 60 s away (29)

| window | order | slot | price | m_done | entry_time_error_s |
|---|---|---|---|---|---|
| ticks Nov 09 - Nov 19 | 17324720 | STR S1 | 4028.14 | 2026-11-10 19:21:12 | -139.485 |
| ticks Nov 09 - Nov 19 | 17324722 | STR S2 | 4023.1 | 2026-11-10 19:29:55 | -662.485 |
| ticks Nov 09 - Nov 19 | 17324974 | STR S1 | 3970.26 | 2026-11-12 07:27:02 | -404.909 |
| ticks Nov 09 - Nov 19 | 17325075 | STR S2 | 3929.41 | 2026-11-12 15:11:45 | -104.193 |
| ticks Nov 09 - Nov 19 | 17325079 | STR S4 | 3919.57 | 2026-11-12 15:24:02 | -449.118 |
| ticks Nov 09 - Nov 19 | 18380556 | STR S1 | 3892.92 | 2026-11-13 12:39:00 | 260.123 |
| ticks Nov 09 - Nov 19 | 19333806 | STR B1 | 3888.17 | 2026-11-13 19:38:12 | 558.482 |
| ticks Nov 26 - Dec 04 | 50018181 | STR B2 | 3662.94 | 2026-11-27 09:03:25 | 115.371 |
| ticks Nov 26 - Dec 04 | 52154964 | STR B2 | 3637.35 | 2026-11-27 16:43:36 | 89.892 |
| ticks Nov 26 - Dec 04 | 63146960 | STR S2 | 3642.76 | 2026-12-01 15:40:12 | 1128.15 |
| ticks Nov 26 - Dec 04 | 72181142 | STR B2 | 3635.03 | 2026-12-02 13:30:14 | 133.523 |
| ticks Nov 26 - Dec 04 | 73687089 | STR B2 | 3649.58 | 2026-12-02 15:27:41 | 222.907 |
| ticks Nov 26 - Dec 04 | 75801153 | STR B3 | 3669.81 | 2026-12-02 22:42:54 | 19259.6 |
| ticks Nov 26 - Dec 04 | 78847633 | STR B1 | 3660.5 | 2026-12-03 11:17:39 | 310.702 |
| ticks Nov 26 - Dec 04 | 79557636 | STR B1 | 3716.75 | 2026-12-03 12:02:30 | 101.628 |
| ticks Nov 26 - Dec 04 | 82208714 | STR S5 | 3730.43 | 2026-12-03 23:42:45 | 103.059 |
| ticks Dec 10 - Dec 22 | 115417074 | STR B1 | 3788.66 | 2026-12-10 06:18:00 | 155.883 |
| ticks Dec 10 - Dec 22 | 123250124 | STR S4 | 3657.62 | 2026-12-11 02:20:16 | 164.382 |
| ticks Dec 10 - Dec 22 | 124986436 | STR B2 | 3658.08 | 2026-12-11 07:55:38 | 2528.14 |
| ticks Dec 10 - Dec 22 | 139390977 | STR S2 | 3678.7 | 2026-12-14 17:05:00 | 255.402 |
| ticks Dec 10 - Dec 22 | 144021114 | STR B1 | 3708.65 | 2026-12-15 07:09:44 | 7696.27 |
| ticks Dec 10 - Dec 22 | 167517174 | STR B2 | 3710.59 | 2026-12-17 19:54:11 | 121.079 |
| ticks Dec 10 - Dec 22 | 167864276 | STR B1 | 3713.95 | 2026-12-17 21:41:26 | 1084.03 |
| ticks Dec 10 - Dec 22 | 167864300 | STR S3 | 3695.39 | 2026-12-17 23:36:18 | 69.402 |
| ticks Dec 10 - Dec 22 | 169913582 | STR S1 | 3693.63 | 2026-12-18 04:17:07 | 473.087 |
| ticks Dec 10 - Dec 22 | 172228655 | STR S2 | 3647.19 | 2026-12-18 12:06:31 | 232.568 |
| ticks Dec 10 - Dec 22 | 172648261 | STR B2 | 3655.42 | 2026-12-18 14:05:25 | 84.321 |
| ticks Dec 10 - Dec 22 | 174422388 | STR B2 | 3640.12 | 2026-12-18 17:26:10 | 2055.17 |
| ticks Dec 10 - Dec 22 | 180176659 | STR S1 | 3641.97 | 2026-12-21 12:52:15 | 3040.66 |

## Orders filled by the engine but cancelled at the broker (5 on ticks)

| order | cycle | slot | price | m_open | m_done | window |
|---|---|---|---|---|---|---|
| 17324680 | 276 | STR S4 | 4049.55 | 2026-11-10 14:06:43 | 2026-11-10 16:30:07 | ticks Nov 09 - Nov 19 |
| 17324702 | 277 | STR S3 | 4030.84 | 2026-11-10 18:45:01 | 2026-11-10 19:18:10 | ticks Nov 09 - Nov 19 |
| 17324704 | 277 | STR S4 | 4025.78 | 2026-11-10 18:45:01 | 2026-11-10 19:18:10 | ticks Nov 09 - Nov 19 |
| 17324724 | 278 | STR S3 | 4018.06 | 2026-11-10 19:18:46 | 2026-11-10 19:39:53 | ticks Nov 09 - Nov 19 |
| 17325050 | 292 | STR B1 | 3955.74 | 2026-11-12 12:21:49 | 2026-11-12 14:30:55 | ticks Nov 09 - Nov 19 |

## Broker rules measured from ticks

Which side of the quote triggers a stop:

| stop | trigger side tested | fills | share within -1/+2 s | never triggered |
|---|---|---|---|---|
| buy | ask | 516 | 0.839 | 26 |
| buy | bid | 516 | 0.64 | 63 |
| sell | ask | 525 | 0.589 | 58 |
| sell | bid | 525 | 0.817 | 17 |

Distance of each new ladder's centre from the quote when it was placed, $:

| compared with | n | p50 | p90 | min | max |
|---|---|---|---|---|---|
| midpoint | 302 | 0.08 | 0.38 | 0 | 2.94 |
| bid | 302 | 0.11 | 0.38 | 0 | 2.86 |
| ask | 302 | 0.09 | 0.41 | 0 | 3.01 |

## M1 bars

Oct 13 - Nov 9: the two possible paths inside a bar put 16 of 453 fills in different minutes or fill only one of them. Results that depend on the path must be reported as a range. Closes priced from bars miss by dollars rather than cents, so drawdown is not shown for these windows and October P/L cannot be validated this way.
