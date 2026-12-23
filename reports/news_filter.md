# News filter: 20 minutes before to 20 minutes after

Preset settings (0.30%, 5 levels), dollars per 0.01 lots; multiply by $0.20 for the cent preset. `close all`: at the start of a window the bot closes its trades, deletes its orders and waits. `no new grids`: a grid that already holds trades carries on; one with no trades is removed.

Only dates confirmed on official sites are used. ISM surveys and speeches are missing. One 10-week period and overlapping runs: small differences are noise.

| data | news filter | runs | mean P/L | worst P/L | best P/L | largest drop | spike closes | loss-limit closes | news closes | P/L of news closes |
|---|---|---|---|---|---|---|---|---|---|---|
| minute bars, 10 weeks, path A | close all | 8 | 340.9 | 280.3 | 403.8 | 659.9 | 38 | 3 | 16 | -564.8 |
| minute bars, 10 weeks, path A | no new grids | 8 | 770.7 | 710.1 | 833.6 | 443.8 | 43 | 3 | 1 | 0 |
| minute bars, 10 weeks, path A | off | 8 | 769.3 | 708.8 | 832.2 | 446.7 | 46 | 3 | 0 | 0 |
| minute bars, 10 weeks, path B | close all | 8 | 690.6 | 634.5 | 752.4 | 580.3 | 38 | 1 | 16 | -758.9 |
| minute bars, 10 weeks, path B | no new grids | 8 | 1258.1 | 1202 | 1319.9 | 312.6 | 44 | 2 | 1 | 0 |
| minute bars, 10 weeks, path B | off | 8 | 1144.5 | 1088.4 | 1206.3 | 312.6 | 46 | 2 | 0 | 0 |
| real ticks, one-week runs | close all | 22 | -137 | -482.9 | 263.9 | 562.8 | 3.4 | 0.1 | 2.1 | -104.8 |
| real ticks, one-week runs | no new grids | 22 | -46.1 | -464.3 | 341.3 | 525.3 | 3.4 | 0.4 | 0.1 | 0 |
| real ticks, one-week runs | off | 22 | -34.8 | -464.3 | 341.3 | 533.5 | 4 | 0.4 | 0 | 0 |

## Releases used (price-data clock)

| time | release |
|---|---|
| 2026-10-14 16:30 | CPI |
| 2026-10-15 16:30 | PPI, retail sales |
| 2026-10-27 15:30 | durable goods |
| 2026-10-28 21:00 | Fed decision |
| 2026-10-28 21:30 | Fed press conference |
| 2026-10-29 15:30 | GDP, PCE |
| 2026-11-03 18:00 | job openings |
| 2026-11-06 16:30 | jobs report |
| 2026-11-10 16:30 | CPI |
| 2026-11-13 15:30 | PPI |
| 2026-11-17 15:30 | retail sales |
| 2026-11-18 21:00 | Fed minutes |
| 2026-11-25 15:30 | GDP, PCE, durable goods |
| 2026-12-01 17:00 | job openings |
| 2026-12-04 15:30 | jobs report |
| 2026-12-09 21:00 | Fed decision |
| 2026-12-09 21:30 | Fed press conference |
| 2026-12-10 15:30 | CPI |
| 2026-12-15 15:30 | PPI |
| 2026-12-16 15:30 | retail sales |
