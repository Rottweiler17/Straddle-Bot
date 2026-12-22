# Model assumptions

The replay engine models the broker, not the EA. Defaults live in `src/straddle/simulator/execution.py`.

| Rule | Default | Evidence |
|---|---|---|
| Buy stop triggers on ask, sell stop on bid | fixed | Better match to recorded fill times than the opposite side, for both directions |
| Stop fills at its own price | except the next row | Holds for every other recorded fill in tick coverage, even when price jumped past the level |
| Stop fills at the current quote | Dec 1 11:00 to Dec 3 14:30 | Off-price fills occur only there and follow the size of the jump. Not every fill in the period slips. Cause unknown |
| Market close at bid (buys) or ask (sells) | no added latency or slippage | Median exit error about $0.10 |
| Commission $9 per lot at entry | zero after Dec 17 14:00 | Every entry; the change falls between 12:15 and 16:34 |
| Swap per lot per night: buys -$47, sells +$24, triple on Wednesday | zero after Nov 18 | Every overnight position |
| 100 oz per lot | fixed | Every closed position |

Filling at the order price when price has jumped is generous. New experiments should also be run with
`stop_fill="market"` and some slippage, and judged on the worse result.

Not modelled: margin calls and stop-outs (rules unknown), minimum stop distance, order rejections, partial fills.
The engine flags the moment equity reaches zero (`ruined_at`) but does not stop trading there.

Recorded times have one-second resolution. The replay places orders at the end of their second and closes in the middle.
M1 bars are replayed along both possible paths (open-high-low-close and open-low-high-close).
In the lot-size experiment, minute-bar paths are walked in small steps so that stops are not charged for jumps that never happened.
