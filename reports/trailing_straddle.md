# Our own trailing straddle

Dollars per 0.01 lots, with the recorded spread plus $0.05/oz slippage on every fill. Distances are multiples of the average 5-minute range (50 bars).

**Superseded by `trailing_straddle_11_years.md`: over 11 years version 1.00 has no proven edge.** On these 10 weeks it made money in every period, but there are few trades, a few large days carry the result, and moving the trading hours by one hour can turn it into a loss.

Design: entry 2x, stop 4x, trail 16x, entries 10-20h, flat at 23h, daily limit $100, news filter.

It was picked by a rule fixed in advance: the best average of neighbouring settings on Oct 9 - Nov 15. 490 designs were tried. The second half and the real ticks (Nov 26 - Dec 4, Dec 10 - 22) were not used to pick it. The daily limit and the news filter were set afterwards.

## How sure is it?

| data | part | trading days | mean day | 90% range low | 90% range high | chance it is luck % | worst day | best day | largest drop | total without best 3 days |
|---|---|---|---|---|---|---|---|---|---|---|
| M1 path A | all days | 50 | 6.7 | -2.3 | 16.1 | 11.4 | -75.2 | 144.9 | 176.7 | 20.9 |
| M1 path A | unseen days | 24 | 5.6 | -8.7 | 21.1 | 27.8 | -56.3 | 144.9 | 176.7 | -124.2 |
| M1 path B | all days | 50 | 9 | -0.1 | 18.4 | 5.3 | -75.4 | 145 | 115.8 | 135.1 |
| M1 path B | unseen days | 24 | 10.5 | -3.9 | 25.9 | 12.1 | -55.3 | 145 | 78.7 | -26.8 |
| ticks | all days | 13 | 11.4 | -0.4 | 22.4 | 5.7 | -46.1 | 47.4 | 56.4 | 30.2 |
| ticks | unseen days | 13 | 11.4 | -0.4 | 22.4 | 5.7 | -46.1 | 47.4 | 56.4 | 30.2 |

## Attempts to break it

| variation | first half A | second half A | first half B | second half B | ticks | trades | win % |
|---|---|---|---|---|---|---|---|
| pick | 325 | 135.3 | 228.5 | 251.8 | 148.5 | 23 | 43.5 |
| slippage 0.15 | 316.2 | 130.5 | 315.3 | 248.7 | 146 | 23 | 43.5 |
| slippage 0.30 | 244.5 | 119.1 | 263.7 | 238.1 | 141 | 23 | 43.5 |
| hours 9-19 | 296.1 | -183.1 | 340.2 | -81.2 | 178 | 26 | 42.3 |
| hours 11-21 | -59.5 | -36 | -101.1 | -81.1 | -56.8 | 30 | 23.3 |
| hours 10-17 | 197.3 | 128 | 103 | 282 | 152.4 | 22 | 45.5 |
| hours 13-20 | 178.5 | 110.6 | 207.5 | 70.5 | -17.7 | 22 | 31.8 |
| hours 1-22 | 35.2 | -61.6 | 173.5 | 124.4 | 73.6 | 40 | 30 |
| opposite side | -241.8 | 111.8 | -25.5 | -67.1 | -8.7 | 30 | 30 |
| the video's idea, scaled | 469.9 | 302 | 382 | 539.1 | -724.9 | 2170 | 76.5 |
| gap 1.5 stop 4 trail 16 | 140.6 | 120.3 | 46.8 | 94.1 | 18 | 26 | 42.3 |
| gap 2.5 stop 4 trail 16 | 254.2 | 12.7 | 252.5 | 56.1 | 87.4 | 24 | 45.8 |
| gap 2 stop 3.5 trail 16 | 242.1 | 126.2 | 383.5 | 105.3 | 61.5 | 30 | 33.3 |
| gap 2 stop 5 trail 16 | 380 | 177.4 | 283.4 | 25.7 | 134.2 | 24 | 45.8 |
| gap 2 stop 4 trail 8 | 249 | 372.8 | 168.1 | 429.8 | 175.1 | 27 | 48.1 |
| gap 2 stop 4 trail 6 | 167.3 | 290.7 | -8.9 | 358.8 | 183.1 | 34 | 50 |
| gap 2 stop 4 trail 4 | 136.4 | 182.9 | 34.6 | 387.7 | 67.5 | 48 | 52.1 |
| daily limit $100 | 325 | 135.3 | 228.5 | 251.8 | 148.5 | 23 | 43.5 |
| news filter | 199.2 | 135.3 | 196.9 | 251.8 | 148.5 | 23 | 43.5 |
| both, as in the bot | 199.2 | 135.3 | 196.9 | 251.8 | 148.5 | 23 | 43.5 |

A and B are the two possible price paths inside a minute bar. `opposite side` trades the other way at the same moments. `the video's idea, scaled` shows why tight trailing stops must be judged on real ticks only.
