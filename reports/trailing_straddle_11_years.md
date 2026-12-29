# The trailing straddle over 11 years

Dollars per 0.01 lots. R = result divided by the money at risk.

**Verdict: version 1.00 has NO PROVEN EDGE. Version 1.10 (only with the 50-day trend) is clearly better, but still NOT PROVEN profitable.**

- Swapping buy and sell in version 1.00 changes almost nothing: its entry does not predict the direction.
- With-trend trades beat against-trend trades both in the real-tick backtest and over 11 years. Version 1.10 still lost in 2016-2021.
- The 50-day rule was chosen after looking at all years, so the 1.10 numbers are not an unseen test.

## Real ticks, 2026 (the owner's Strategy Tester run, 0.01 lots)

| index | trades | win % | net $ | profit factor | average R | largest drop $ |
|---|---|---|---|---|---|---|
| version 1.00, all trades | 539 | 33.766 | 1214.35 | 1.176 | 0.098 | 781.57 |
| with the 50-day trend | 256 | 36.719 | 874.83 | 1.282 | 0.202 | 421.59 |
| against the trend | 283 | 31.095 | 339.52 | 1.089 | 0.004 | 644.74 |
| with the trend, risk up to $50 (= the 1.10 rules) | 253 | 36.364 | 908.47 | 1.299 | 0.207 | 361.8 |

The last line only removes trades from the list. A new Strategy Tester run of 1.10 will differ somewhat.

## Minute data, net $ per year

| year | version 1.00 | version 1.10 | against the trend | 1.00 with buy and sell swapped |
|---|---|---|---|---|
| 2016 | 82 | -57 | -236 | -318 |
| 2017 | -141 | -29 | -157 | -16 |
| 2018 | -13 | -160 | -78 | -117 |
| 2019 | -107 | -81 | -52 | -132 |
| 2020 | -450 | -101 | -425 | 319 |
| 2021 | -282 | -78 | -217 | 71 |
| 2022 | 225 | 124 | -392 | 100 |
| 2023 | -273 | 3 | 51 | 44 |
| 2024 | 79 | -53 | -218 | -174 |
| 2025 | 289 | 219 | -420 | 443 |
| 2026 | 772 | 1008 | -1301 | -86 |

## Minute data, two periods

| index | trades | win % | net $ | profit factor | average R | largest drop $ |
|---|---|---|---|---|---|---|
| version 1.00, 2016-2021 | 3249 | 31.025 | -911.4 | 0.894 | -0.059 | 1152.04 |
| version 1.00, 2022-2026 | 3258 | 30.632 | 1091.46 | 1.059 | -0.001 | 875.56 |
| version 1.10, 2016-2021 | 2568 | 31.581 | -505.6 | 0.925 | -0.053 | 590.68 |
| version 1.10, 2022-2026 | 2482 | 32.998 | 1301.34 | 1.09 | 0.074 | 709.29 |
| against the trend, 2016-2021 | 2538 | 29.708 | -1165.45 | 0.832 | -0.105 | 1256.48 |
| against the trend, 2022-2026 | 2569 | 27.754 | -2281.34 | 0.855 | -0.11 | 2383.51 |
| 1.00 with buy and sell swapped, 2016-2021 | 3282 | 31.292 | -193.11 | 0.977 | -0.054 | 616.4 |
| 1.00 with buy and sell swapped, 2022-2026 | 3312 | 30.435 | 326.41 | 1.017 | 0.001 | 941.07 |

Minute data includes $0.05/oz slippage per fill and comes out about $1 per trade too low compared with real ticks, so read it for comparisons, not for exact profits. 2016-2018 and 2026 use another broker's bars, moved by one hour to the same clock.
