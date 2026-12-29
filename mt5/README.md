# StraddleGridDemo: setup

A research grid for XAUUSD. **It runs on demo accounts only** and refuses to start on a real or contest account.
Simulations showed no dependable profit. Its purpose is to collect evidence.

## Install
1. In MT5, log in to a **demo, hedging, USD** account that nothing else trades on.
2. File > Open Data Folder, then copy `StraddleGridDemo.mq5` into `MQL5/Experts`.
3. Open it in MetaEditor and press F7. Expect 0 errors.
4. First try it in the Strategy Tester: XAUUSD, any timeframe, "Every tick based on real ticks", USD.
5. Then drag it onto one XAUUSD chart, allow algo trading, and switch on the Algo Trading button.

## What it does
| Rule | Default | Source |
|---|---|---|
| 10 buy stops above and 10 sell stops below the price, 0.125% apart | 0.01 lots each | Spacing from the record; lots are our choice |
| Close all at open profit after round-trip commission | $6 | From the record |
| Close all at open loss after costs | $100 | Our choice |
| Stop until the next server day at equity loss | $150 | Our choice |
| Close all when a 5-minute bar reaches 4 x its 50-bar average range | on | Likely in the original, unconfirmed |
| New grid after a profit close | 33 s | From the record |
| Pause after a spike or maximum loss | about 2.5 hours | Placeholder; the original's rule is unknown |

Lots above 0.03 are refused, because larger sizes were not tested.

## Know before you run it
- **The loss limits only work while MT5 is running and connected.** Orders and positions sit at the broker without their own
  stop-loss. If the PC sleeps or goes offline, stops can still fill and nothing closes them.
- **Removing the bot does not close its trades.** Close the positions and delete the pending orders yourself.
- Limits are not guarantees: a gap or fast market can close well past $100 or $150.
- The daily limit uses the whole account's equity, so other trades, deposits and withdrawals affect it.
- After a restart it carries on with its open grid. An unfinished grid is removed.
- Each closed grid is added to `MQL5/Files/StraddleGridDemo_grids.csv` for comparison with the simulator.

## How it was checked
`tests/test_mt5.py` runs this exact source against a simulated broker on real ticks (Dec 14 - 18) and compares it with the Python bot:
all 34 grids closed on the same tick, for the same reason and within 3 cents. It also covers non-demo accounts, restarts,
a rejected order and failed closes. It has **not** yet run inside MetaTrader or against a real broker server.

# StraddleGridCent: the cent-account version

Same trading code as StraddleGridDemo, for accounts kept in US cents (USC). Also **demo accounts only**.
It has its own file name, magic number, saved state and results file (`StraddleGridCent_grids.csv`), so it does not touch the first bot.

- Target and limits are in cents: 6, 100 and 150 cents, or $0.06, $1.00 and $1.50.
- One lot must earn 100 cents per $1 gold move. Brokers define cent lots differently, so the bot measures this and refuses
  to start if it is wrong. With a full-size contract, 0.01 lots would risk 100 times more.
- Some brokers offer no demo cent account. Ask before planning around one.
- A cent account makes losses small in money. It does not improve the odds; see `reports/cent_account.md`.

# Presets

In the bot's Inputs tab press Load and pick a file from `mt5/presets`.

| File | Bot | Account |
|---|---|---|
| `Cent_1000.set` | StraddleGridCent | demo cent account (USC) with $1,000 = 100,000 cents |
| `Demo100k_as_Cent1000.set` | StraddleGridCent | $100,000 USD demo standing in for it; each demo dollar is one cent |
| `USD_1000_or_2000_news.set` | StraddleGridUsdNews | the same, with the news filter |
| `USD_1000_or_2000.set` | StraddleGridDemo | $1,000 or $2,000 USD demo. High risk: 0.01 is the smallest lot |

They use a wider grid than the defaults (0.30%, 5 levels). It is **not proven profitable**; see `reports/settings_and_sizes.md`.
`tests/test_mt5_presets.py` runs each file through the real bot source. Run one bot per account: the daily limit uses the whole account.
The cent bot now accepts up to 0.20 lots, the size in its presets.

# News filter (StraddleGridCent and StraddleGridUsdNews)

Around high-impact USD news the bot stops from 20 minutes before to 20 minutes after. It reads MT5's own calendar; no setup is needed.

| Input | Default | Meaning |
|---|---|---|
| `InpNewsFilter` | true | Filter on or off |
| `InpNewsBefore` / `InpNewsAfter` | 20 / 20 | Minutes |
| `InpNewsCloseAll` | false | true: also close open trades when the window starts. false: a grid with open trades carries on; only new grids wait |

- MT5's "high" rating is not Forex Factory's red folder. Most big releases match, some differ. The chart shows the next one, and the
  Experts log lists the week in server time: compare it with Forex Factory once.
- If the calendar cannot be read, no new grid opens. An open grid keeps its normal exits.
- The calendar does not exist in the Strategy Tester, so the filter is off there.
- In simulation closing everything made results worse, and only blocking new grids made little difference: `reports/news_filter.md`.

`StraddleGridUsdNews` is StraddleGridDemo plus this filter, with its own magic number, saved state and results file
(`StraddleGridUsdNews_grids.csv`). It does not take over an open StraddleGridDemo grid: let that one close first.

# StraddleTrailDemo: one trade at a time, always with a stop loss

Built from the idea in a video, redesigned after testing. **Demo accounts only. A profit is not proven**; see `reports/trailing_straddle.md`.

- Two lines (blue = buy, red = sell) wait at 2x the average 5-minute range from price and follow it. The first line hit opens one trade.
- The bot opens trades itself when a line is hit, so no pending orders sit at the broker. No line works while MT5 is offline.
- The stop loss (4x the range) is stored at the broker and also works while MT5 is offline.
- New trades 10:00-20:00, everything closed at 23:00, server time. Tested on a GMT+2 winter clock: the chart shows your broker's offset.
  If it differs, shift the three hours by the difference.
- Stops for the day at -$100. No new trades 20 minutes before and after red news; an open trade keeps its stop.
- Preset: `TrailDemo_USD.set` (same as the defaults). Results: `MQL5/Files/StraddleTrailDemo_trades.csv`.
- `tests/test_mt5_trail.py` runs this exact source on 3 weeks of real ticks: every trade matches the simulator.

**Version 1.10** (after the one-year backtest; see `reports/trailing_straddle_11_years.md`)

| Input | Default | Meaning |
|---|---|---|
| `InpTrendDays` | 50 | Only buys while the last daily close is above its 50-day average, only sells while below. 0 = both directions, as in 1.00 |
| `InpMaxRisk` | 50 | Skips a trade whose stop loss would cost more than this, in dollars |

A trade left open by an early market close (holidays) is closed at the first price of the next day.
The Strategy Tester has no news calendar, so the news filter is off there.
