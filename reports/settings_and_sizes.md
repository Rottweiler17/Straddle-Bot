# Other settings, and profit/loss ranges

Dollars per 0.01 lots (1 oz per level). For the cent preset (0.20 cent lots) multiply by $0.20.

**Verdict: UNPROVEN.** The new settings won in both halves of the minute-bar data but lost slightly on average on real ticks. Real ticks cover fewer days, but their path is real; inside minute bars it is assumed.

New settings: 0.3% spacing, 5 levels, $40 target, $200 maximum loss, $300 daily limit.

## Real ticks, week-long runs

| cost | settings | runs | mean week | median week | worst week | best week | winning % | largest drop |
|---|---|---|---|---|---|---|---|---|
| cent | new | 22 | -34.8 | 18.4 | -464.3 | 341.3 | 59.1 | 472.9 |
| cent | old | 22 | -79.2 | -83.2 | -227 | 31.2 | 13.6 | 272 |
| commission | new | 22 | -33.1 | 16.3 | -461.5 | 352.7 | 59.1 | 470.1 |
| commission | old | 22 | 21.6 | 6 | -187.9 | 276.2 | 54.5 | 253.9 |
| wide | new | 22 | -58.7 | 1.6 | -468.8 | 348.3 | 54.5 | 477.4 |
| wide | old | 22 | 32.2 | 16 | -199.1 | 293 | 59.1 | 305.7 |

## Minute bars Oct 9 - Dec 22, new settings

| period | mean | worst | lower quarter | median | upper quarter | best | winning % |
|---|---|---|---|---|---|---|---|
| day | 18.3 | -215.3 | -39.3 | 4.6 | 59.6 | 352.7 | 52.9 |
| week | 101.6 | -415.4 | -21.9 | 91.7 | 212.8 | 579.7 | 69.5 |
| 4 weeks | 546.7 | 51.6 | 352.3 | 534 | 740.8 | 1074.3 | 100 |

All windows come from one 10-week period and overlap heavily, so '100% winning' four-week windows are not a forecast.

## Minute bars, old settings

| period | mean | worst | lower quarter | median | upper quarter | best | winning % |
|---|---|---|---|---|---|---|---|
| day | -6.3 | -154.3 | -62.1 | -2.1 | 42.4 | 209.9 | 49.4 |
| week | -33.3 | -438.4 | -136.4 | -45.8 | 53 | 600.9 | 40.3 |
| 4 weeks | -57 | -908.3 | -232.1 | -84.9 | 184 | 766.3 | 40.7 |

## Search: 72 settings

Correlation between the halves: 0.12. Near zero means a good first half says little about the second.

| spacing | levels | target | max_loss | first half | second half | largest drop |
|---|---|---|---|---|---|---|
| 0.3 | 10 | 40 | 200 | 491 | 415 | 447 |
| 0.3 | 5 | 40 | 200 | 480 | 511 | 447 |
| 0.125 | 5 | 40 | 200 | 381 | 146 | 478 |
| 0.3 | 5 | 40 | 100 | 366 | 36 | 394 |
| 0.125 | 10 | 6 | 200 | 352 | -905 | 1892 |
| 0.3 | 5 | 40 | 50 | 265 | 487 | 294 |
| 0.3 | 10 | 40 | 50 | 265 | 487 | 294 |
| 0.125 | 10 | 40 | 200 | 254 | -254 | 723 |
| 0.125 | 10 | 6 | 50 | 239 | -527 | 888 |
| 0.3 | 10 | 40 | 100 | 230 | 36 | 441 |
| 0.125 | 5 | 15 | 200 | 181 | -505 | 792 |
| 0.2 | 5 | 15 | 200 | 170 | -3 | 685 |

## Neighbours of the new settings (5 levels)

| spacing | target | max_loss | first half | second half | largest drop |
|---|---|---|---|---|---|
| 0.25 | 30 | 150 | -129 | -211 | 611 |
| 0.25 | 30 | 200 | -129 | -550 | 851 |
| 0.25 | 30 | 300 | -129 | -582 | 906 |
| 0.25 | 40 | 150 | 267 | 547 | 429 |
| 0.25 | 40 | 200 | 267 | 332 | 429 |
| 0.25 | 40 | 300 | 267 | 104 | 611 |
| 0.25 | 50 | 150 | 418 | 297 | 551 |
| 0.25 | 50 | 200 | 418 | 274 | 593 |
| 0.25 | 50 | 300 | 418 | 349 | 519 |
| 0.3 | 30 | 150 | 267 | -85 | 466 |
| 0.3 | 30 | 200 | 267 | 4 | 444 |
| 0.3 | 30 | 300 | 267 | 29 | 348 |
| 0.3 | 40 | 150 | 480 | 565 | 371 |
| 0.3 | 40 | 200 | 480 | 511 | 447 |
| 0.3 | 40 | 300 | 480 | 470 | 401 |
| 0.3 | 50 | 150 | 653 | -58 | 544 |
| 0.3 | 50 | 200 | 653 | 115 | 509 |
| 0.3 | 50 | 300 | 653 | -96 | 488 |
| 0.35 | 30 | 150 | 170 | 148 | 379 |
| 0.35 | 30 | 200 | 170 | 199 | 328 |
| 0.35 | 30 | 300 | 170 | 408 | 297 |
| 0.35 | 40 | 150 | 421 | 46 | 519 |
| 0.35 | 40 | 200 | 421 | 261 | 466 |
| 0.35 | 40 | 300 | 421 | 230 | 504 |
| 0.35 | 50 | 150 | 176 | 686 | 376 |
| 0.35 | 50 | 200 | 176 | 643 | 369 |
| 0.35 | 50 | 300 | 176 | 643 | 369 |
| 0.4 | 30 | 150 | 305 | -141 | 444 |
| 0.4 | 30 | 200 | 305 | -174 | 516 |
| 0.4 | 30 | 300 | 305 | -193 | 535 |
| 0.4 | 40 | 150 | 269 | 382 | 596 |
| 0.4 | 40 | 200 | 269 | 449 | 465 |
| 0.4 | 40 | 300 | 269 | 423 | 508 |
| 0.4 | 50 | 150 | 288 | -119 | 410 |
| 0.4 | 50 | 200 | 288 | 151 | 385 |
| 0.4 | 50 | 300 | 288 | 47 | 399 |
