# The trailing straddle over 11 years

Dollars per 0.01 lots. R = result divided by the money at risk.

**Verdict: version 1.00 has NO PROVEN EDGE. Version 1.10 (only with the 50-day trend) has smaller drawdowns, but also less profit in good years. It is NOT PROVEN profitable either.**

- Swapping buy and sell in version 1.00 changes almost nothing: its entry does not predict the direction.
- With-trend trades beat against-trend trades over 11 years. In the 2026 real-tick backtest the difference is small enough to be chance. Version 1.10 still lost in 2016-2021.
- Corrected on 2026-12-30: the first edition used 2026 bars with a wrong clock in some weeks, which made version 1.10 look better than it is.
- The 50-day rule was chosen after looking at all years, so the 1.10 numbers are not an unseen test.

## Real ticks, 2026 (the owner's Strategy Tester run, 0.01 lots)

| index | trades | win % | net $ | profit factor | average R | largest drop $ |
|---|---|---|---|---|---|---|
| version 1.00, all trades | 539 | 33.766 | 1214.35 | 1.176 | 0.098 | 781.57 |
| with the 50-day trend | 255 | 36.078 | 677.12 | 1.217 | 0.152 | 539.62 |
| against the trend | 284 | 31.69 | 537.23 | 1.142 | 0.05 | 496.34 |
| with the trend, risk up to $50 (= the 1.10 rules) | 252 | 35.714 | 710.76 | 1.233 | 0.156 | 471.25 |

The last line only removes trades from the list. A new Strategy Tester run of 1.10 will differ somewhat.

## Minute data, net $ per year

| year | version 1.00 | version 1.10 | against the trend | 1.00 with buy and sell swapped |
|---|---|---|---|---|
| 2016 | 129 | -62 | -199 | -366 |
| 2017 | -141 | -38 | -130 | -33 |
| 2018 | -22 | -193 | -44 | -142 |
| 2019 | -107 | -81 | -52 | -132 |
| 2020 | -451 | -101 | -427 | 318 |
| 2021 | -250 | -83 | -211 | 54 |
| 2022 | 222 | 122 | -393 | 97 |
| 2023 | -274 | 2 | 50 | 43 |
| 2024 | 78 | -53 | -219 | -175 |
| 2025 | 289 | 219 | -420 | 443 |
| 2026 | 1470 | 771 | -1121 | -466 |

## Minute data, two periods

| index | trades | win % | net $ | profit factor | average R | largest drop $ |
|---|---|---|---|---|---|---|
| version 1.00, 2016-2021 | 3243 | 31.082 | -840.86 | 0.901 | -0.056 | 1150.61 |
| version 1.00, 2022-2026 | 3233 | 31.024 | 1783.89 | 1.098 | 0.013 | 848.73 |
| version 1.10, 2016-2021 | 2512 | 31.449 | -558.87 | 0.916 | -0.061 | 633.04 |
| version 1.10, 2022-2026 | 2462 | 32.941 | 1060.33 | 1.074 | 0.069 | 573.46 |
| against the trend, 2016-2021 | 2464 | 29.992 | -1063.8 | 0.842 | -0.097 | 1178.79 |
| against the trend, 2022-2026 | 2531 | 27.697 | -2102.48 | 0.862 | -0.103 | 2229.85 |
| 1.00 with buy and sell swapped, 2016-2021 | 3293 | 31.127 | -301.54 | 0.964 | -0.063 | 706.36 |
| 1.00 with buy and sell swapped, 2022-2026 | 3299 | 30.282 | -57.98 | 0.997 | 0 | 1235.1 |

Minute data includes $0.05/oz slippage per fill. For 2026 its daily results have a correlation of 0.94 with the real-tick tester report. 2016-2018 and 2026 use other brokers' bars, moved to the same clock. The 2026 bars agree with every entry month of the tester report.
