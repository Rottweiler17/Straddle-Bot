# Event reconstruction

## Linkage

| check | value |
|---|---|
| entry_deals | 2952 |
| exit_deals | 2763 |
| closed_positions | 2763 |
| open_positions | 3 |
| orphans | 186 |
| positions_with_entry_deal | 2763 |
| positions_with_exit_deal | 2763 |
| ambiguous_exit_links | 0 |
| unused_exit_deals | 0 |
| deals_with_order_row | 5715 |
| trade_deals | 5715 |
| filled_orders_without_deal | 0 |

## Exit types

| kind | positions |
|---|---|
| EA_CLOSE | 2478 |
| STOP_LOSS | 223 |
| NO_COMMENT | 58 |
| BROKER_STOP_OUT | 4 |

Split by whether the close belonged to the last close group before a new ladder:

| period | close | exit_kind | size | median | min | max |
|---|---|---|---|---|---|---|
| Oct 13 on | individual close | BROKER_STOP_OUT | 4 | -7.47 | -22.27 | 4.54 |
| Oct 13 on | individual close | EA_CLOSE | 4 | -7.84 | -14.2 | -1.48 |
| Oct 13 on | individual close | NO_COMMENT | 53 | 2.45 | -8.34 | 27 |
| Oct 13 on | whole-grid close | EA_CLOSE | 1784 | 5.05 | -361.08 | 136.03 |
| Oct 13 on | whole-grid close | NO_COMMENT | 5 | -9.12 | -21.46 | -3.14 |
| Oct 7-8 | individual close | EA_CLOSE | 103 | 0.95 | -56.5 | 36.6 |
| Oct 7-8 | individual close | STOP_LOSS | 218 | 1.62 | -0.35 | 32.6 |
| Oct 7-8 | whole-grid close | EA_CLOSE | 587 | 0.8 | -75.7 | 62.4 |
| Oct 7-8 | whole-grid close | STOP_LOSS | 5 | 1.85 | 0.2 | 2.72 |

## Positions with no recorded exit

| open_time | positions without exit |
|---|---|
| 2026-10 | 3 |
| 2026-11 | 72 |
| 2026-12 | 111 |

- CONFIRMED: these entries exist, are not open at export, and have no exit deal or closed-position row. The balance chain is exact without them.
- CONFIRMED: from 2026-10-07 to 2026-11-12 the report uses 7592 order tickets in a span of 7592 and 2924 deal tickets in a span of 2924. No deal is missing from that run, so the early missing exits were never deals on this server.
- STRONG INFERENCE: the history up to about 2026-11-12 was copied onto this server. The last ladder of that period holds tickets lower than the first order of October.
- When the level of such a position was re-placed (n=71 with ticks), price stood this far from entry in the position's favour (negative = losing):

| n | p5 | p25 | p50 | p75 | p95 | min | max |
|---|---|---|---|---|---|---|---|
| 71 | -30.29 | -15.58 | -10.85 | -6.2 | -2.72 | -40.19 | -0.97 |

Control, same measure for levels re-placed after a recorded close (n=25):

| n | p5 | p25 | p50 | p75 | p95 | min | max |
|---|---|---|---|---|---|---|---|
| 25 | -13.08 | -2.65 | -0.8 | -0.68 | -0.13 | -22.12 | -0.08 |

- A stop order can only be re-placed from the losing side, so the sign is forced. The *distance* is what differs from the control.
- HYPOTHESIS: many were losing when they disappeared, so recorded P/L may be flattering. Their real P/L is UNKNOWN and is never added to any total here.

## Ladder spacing

Spacing = half the B1-S1 distance; percent is of the ladder centre.

| start | ladders | spacing_min | spacing_max | pct_min | pct_max |
|---|---|---|---|---|---|
| 2026-10-07 | 44 | 0.82 | 1.37 | 0.0199 | 0.0334 |
| 2026-10-08 | 85 | 0.82 | 0.83 | 0.0199 | 0.0201 |
| 2026-10-13 | 7 | 1.39 | 4.65 | 0.0334 | 0.1112 |
| 2026-10-14 | 6 | 4.61 | 5.13 | 0.111 | 0.125 |
| 2026-10-15 | 8 | 5.15 | 5.21 | 0.1249 | 0.1251 |
| 2026-10-16 | 5 | 5.19 | 5.22 | 0.1249 | 0.1251 |
| 2026-10-21 | 8 | 5.14 | 5.17 | 0.1249 | 0.1251 |
| 2026-10-22 | 11 | 5.05 | 5.15 | 0.1249 | 0.1251 |
| 2026-10-23 | 10 | 4.98 | 5.04 | 0.1249 | 0.1251 |
| 2026-10-26 | 3 | 4.99 | 5.02 | 0.1249 | 0.1251 |
| 2026-10-27 | 5 | 5 | 5.07 | 0.1249 | 0.125 |
| 2026-10-28 | 8 | 5.04 | 5.09 | 0.1249 | 0.1251 |
| 2026-10-29 | 10 | 5.02 | 5.08 | 0.1249 | 0.1251 |
| 2026-10-30 | 15 | 4.85 | 5.01 | 0.1249 | 0.1251 |
| 2026-11-02 | 5 | 4.88 | 4.96 | 0.1249 | 0.1251 |
| 2026-11-03 | 7 | 4.88 | 4.94 | 0.1249 | 0.1251 |
| 2026-11-04 | 7 | 5.04 | 5.06 | 0.1249 | 0.1251 |
| 2026-11-05 | 9 | 5.1 | 5.17 | 0.1249 | 0.1251 |
| 2026-11-06 | 14 | 5.05 | 5.13 | 0.1249 | 0.1251 |
| 2026-11-09 | 4 | 5.11 | 5.17 | 0.1249 | 0.125 |
| 2026-11-10 | 8 | 5.03 | 5.15 | 0.1249 | 0.1251 |
| 2026-11-11 | 5 | 4.99 | 5.07 | 0.1249 | 0.1251 |
| 2026-11-12 | 11 | 4.84 | 4.99 | 0.1249 | 0.1251 |
| 2026-11-13 | 2 | 4.85 | 4.87 | 0.1249 | 0.1249 |
| 2026-11-16 | 16 | 4.8 | 4.86 | 0.1249 | 0.1251 |
| 2026-11-17 | 4 | 4.82 | 4.85 | 0.1249 | 0.125 |
| 2026-11-18 | 6 | 4.66 | 4.73 | 0.1249 | 0.1251 |
| 2026-11-19 | 15 | 4.54 | 4.7 | 0.1249 | 0.1251 |
| 2026-11-20 | 20 | 4.38 | 4.51 | 0.1249 | 0.1251 |
| 2026-11-23 | 20 | 4.45 | 4.58 | 0.1249 | 0.1251 |
| 2026-11-24 | 11 | 4.52 | 4.58 | 0.1249 | 0.1251 |
| 2026-11-25 | 33 | 4.29 | 4.47 | 0.1249 | 0.1251 |
| 2026-11-26 | 17 | 4.44 | 4.5 | 0.1249 | 0.1251 |
| 2026-11-27 | 15 | 4.54 | 4.6 | 0.1249 | 0.1251 |
| 2026-11-30 | 27 | 4.52 | 4.62 | 0.1249 | 0.1251 |
| 2026-12-01 | 19 | 4.49 | 4.59 | 0.1249 | 0.1251 |
| 2026-12-02 | 17 | 4.47 | 4.58 | 0.1249 | 0.1251 |
| 2026-12-03 | 29 | 4.57 | 4.72 | 0.1249 | 0.1251 |
| 2026-12-04 | 13 | 4.54 | 4.73 | 0.1249 | 0.1251 |
| 2026-12-07 | 16 | 4.69 | 4.75 | 0.1249 | 0.1251 |
| 2026-12-08 | 7 | 4.7 | 4.75 | 0.1249 | 0.1251 |
| 2026-12-09 | 10 | 4.7 | 4.76 | 0.1249 | 0.1251 |
| 2026-12-10 | 15 | 4.62 | 4.77 | 0.1249 | 0.1251 |
| 2026-12-11 | 22 | 4.56 | 4.66 | 0.1249 | 0.1251 |
| 2026-12-14 | 14 | 4.59 | 4.67 | 0.1249 | 0.1251 |
| 2026-12-15 | 8 | 4.6 | 4.66 | 0.1249 | 0.1251 |
| 2026-12-16 | 17 | 4.53 | 4.63 | 0.1249 | 0.1251 |
| 2026-12-17 | 12 | 4.58 | 4.65 | 0.125 | 0.1251 |
| 2026-12-18 | 18 | 4.54 | 4.64 | 0.1249 | 0.1251 |
| 2026-12-21 | 11 | 4.52 | 4.6 | 0.1249 | 0.1251 |
| 2026-12-22 | 1 | 4.5 | 4.5 | 0.125 | 0.125 |

## Lot size by level (orders placed)

| level | 0.01 | 0.04 | 0.05 | 0.06 | 0.12 | 0.18 | 0.2 |
|---|---|---|---|---|---|---|---|
| 1 | 1560 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | 1532 | 0 | 0 | 0 | 0 | 0 | 0 |
| 3 | 1475 | 0 | 0 | 0 | 0 | 0 | 0 |
| 4 | 4 | 16 | 274 | 1157 | 0 | 0 | 0 |
| 5 | 4 | 16 | 268 | 1149 | 0 | 0 | 0 |
| 6 | 4 | 16 | 268 | 1143 | 0 | 0 | 0 |
| 7 | 0 | 0 | 4 | 0 | 1144 | 16 | 263 |
| 8 | 0 | 0 | 4 | 0 | 1142 | 16 | 262 |
| 9 | 0 | 0 | 4 | 0 | 1141 | 16 | 262 |
| 10 | 0 | 0 | 4 | 0 | 1142 | 16 | 262 |
| 11 | 0 | 0 | 4 | 0 | 0 | 0 | 0 |
| 12 | 0 | 0 | 4 | 0 | 0 | 0 | 0 |
| 13 | 0 | 0 | 4 | 0 | 0 | 0 | 0 |
| 14 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| 15 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| 16 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| 17 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| 18 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| 19 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| 20 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |

## Same cycle, same level, same price re-entry

| origin | orders |
|---|---|
| FIRST | 14280 |
| AFTER_RECORDED_CLOSE | 190 |
| AFTER_UNRECORDED_EXIT | 154 |

Seconds from recorded close to re-placement:

| n | p5 | p25 | p50 | p75 | p95 | min | max |
|---|---|---|---|---|---|---|---|
| 190 | 0.45 | 26 | 114.5 | 322 | 1040.7 | 0 | 5610 |

## Cycle starts

| confidence | cycles |
|---|---|
| HIGH | 707 |
| MEDIUM | 3 |

HIGH = no recorded position open, no older grid order alive, full new ladder placed.

Exceptions:

| cycle | start | old_orders_alive | open_at_start | ladder_orders | start_confidence |
|---|---|---|---|---|---|
| 9 | 2026-10-07 16:42:54 | 0 | 0 | 3 | MEDIUM |
| 296 | 2026-11-13 10:55:37 | 9 | 0 | 20 | MEDIUM |
| 297 | 2026-11-13 18:40:00 | 9 | 0 | 20 | MEDIUM |

Seconds from the last close/cancellation to the new ladder:

| n | p5 | p25 | p50 | p75 | p95 | min | max |
|---|---|---|---|---|---|---|---|
| 709 | 11 | 32 | 32 | 33 | 4767.8 | 0 | 418815 |

## P/L at cycle end

Final close group (recorded positions only):

| n | p5 | p25 | p50 | p75 | p95 | min | max |
|---|---|---|---|---|---|---|---|
| 703 | -8.25 | 4.82 | 6.36 | 8.19 | 13.01 | -959.82 | 344.01 |

All recorded P/L of the cycle, cycles without missing exits only (n=633):

| n | p5 | p25 | p50 | p75 | p95 | min | max |
|---|---|---|---|---|---|---|---|
| 633 | -6.08 | 4.65 | 6.36 | 8.21 | 12.87 | -959.82 | 344.01 |

Descriptive only. No trigger rule has been fitted.

Worst close groups:

| group | first | last | n | lots | net | winners | stop_outs |
|---|---|---|---|---|---|---|---|
| 519 | 2026-11-18 02:23:39 | 2026-11-18 02:23:40 | 12 | 0.42 | -959.82 | 5 | 0 |
| 356 | 2026-10-19 21:35:37 | 2026-10-19 21:35:41 | 11 | 0.42 | -382.6 | 5 | 0 |
| 704 | 2026-12-02 01:00:00 | 2026-12-02 01:00:00 | 8 | 0.23 | -350.88 | 1 | 0 |
| 332 | 2026-10-08 18:48:46 | 2026-10-08 18:48:48 | 16 | 1.16 | -178.6 | 7 | 0 |
| 389 | 2026-10-27 02:08:40 | 2026-10-27 02:08:42 | 3 | 0.08 | -172.9 | 0 | 0 |
| 252 | 2026-10-08 13:25:22 | 2026-10-08 13:25:23 | 9 | 0.78 | -109.8 | 3 | 0 |
| 781 | 2026-12-07 01:00:02 | 2026-12-07 01:00:02 | 7 | 0.22 | -107.89 | 3 | 0 |
| 273 | 2026-10-08 14:40:51 | 2026-10-08 14:40:52 | 8 | 0.77 | -101.94 | 3 | 0 |
