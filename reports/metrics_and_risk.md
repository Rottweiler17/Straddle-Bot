# Metrics and risk

## Report metrics recomputed

| metric | reported | recomputed | status |
|---|---|---|---|
| Average loss trade | -22.1067 | -22.1067 | MATCH |
| Average profit trade | 6.90813 | 6.90813 | MATCH |
| Balance Drawdown Absolute | 228.69 | 228.69 | MATCH |
| Balance Drawdown Maximal | 1 357.05 (63.80%) | 1357.05 (63.80%) | MATCH |
| Balance Drawdown Relative | 63.80% (1 357.05) | 63.80% (1357.05) | MATCH |
| Expected Payoff | 0.901451 | 0.901451 | MATCH |
| Gross Loss | -12645 | -12645 | MATCH |
| Gross Profit | 15135.7 | 15135.7 | MATCH |
| Largest loss trade | -360.54 | -360.54 | MATCH |
| Largest profit trade | 136.57 | 136.57 | MATCH |
| Long Trades (won %) | 1349 (77.17%) | 1349 (77.17%) | MATCH |
| Loss Trades (% of total) | 572 (20.70%) | 572 (20.70%) | MATCH |
| Maximal consecutive loss (count) | -380.27 (3) | -380.27 (3) | MATCH |
| Maximal consecutive profit (count) | 527.57 (8) | 527.57 (8) | MATCH |
| Maximum consecutive losses ($) | 8 (-356.29) | 8 (-356.29) | MATCH |
| Maximum consecutive wins ($) | 33 (90.14) | 33 (90.14) | MATCH |
| Profit Factor | 1.19697 | 1.19697 | MATCH |
| Profit Trades (% of total) | 2191 (79.30%) | 2191 (79.30%) | MATCH |
| Recovery Factor | 1.83539 | 1.83539 | MATCH |
| Sharpe Ratio | 0.046921 |  | NOT RECOMPUTED |
| Short Trades (won %) | 1414 (81.33%) | 1414 (81.33%) | MATCH |
| Total Net Profit | 2490.71 | 2490.71 | MATCH |
| Total Trades | 2763 | 2763 | MATCH |

## Balance reconciliation

| item | value |
|---|---|
| deposits | 998.64 |
| withdrawals | -448.67 |
| trading_net | 2490.71 |
| final_balance | 3040.68 |
| max_running_balance_error | 0 |

## Drawdown

| measure | value |
|---|---|
| Balance drawdown, as reported (every deal) | 1357.05 (63.80%) |
| Balance drawdown, after each burst of closes settles | $967.54 (45.49%) at 2026-11-18 19:52:12 |
| Equity drawdown estimate, M1 closes | $1640.0 (72.54%) at 2026-11-18 15:48:00 |
| Equity drawdown bound, M1 extremes | $1696.88 (75.05%) at 2026-11-18 15:48:00 |
| Worst floating P/L, M1 closes | $-849.9 at 2026-11-18 02:12:00 |
| Worst floating P/L bound | $-919.98 at 2026-11-18 02:12:00 |

Equity figures cover recorded positions only, exclude accrued swap, and adjust for the withdrawal.

## Peak exposure

| measure | recorded only | missing exits closed as late as possible |
|---|---|---|
| positions | 16 (2026-10-08 18:15:20) | 16 (2026-10-08 18:15:20) |
| gross_lots | 1.16 (2026-10-08 18:15:20) | 1.16 (2026-10-08 18:15:20) |
| net_lots | 0.8 (2026-10-08 18:15:20) | 0.8 (2026-10-08 18:15:20) |

## Closed-position P/L by lot size

| volume | count | sum | min | max |
|---|---|---|---|---|
| 0.01 | 2234 | 1693.51 | -55.84 | 37.86 |
| 0.05 | 242 | -687.59 | -75.7 | 23.1 |
| 0.06 | 230 | 715.61 | -361.08 | 136.03 |
| 0.12 | 8 | -59.4 | -102.12 | 97.2 |
| 0.2 | 49 | 862.24 | -34.2 | 62.4 |

## By close month

| close_time | count | sum | min |
|---|---|---|---|
| 2026-10 | 1220 | 474.46 | -310.67 |
| 2026-11 | 844 | 853.08 | -361.08 |
| 2026-12 | 699 | 1196.83 | -129.72 |

Positions without a recorded exit contribute only their entry commission to the account totals.
