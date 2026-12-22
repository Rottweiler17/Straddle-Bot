# Data dictionary

All tables are CSVs in `data/processed/`, rebuilt by `python run.py`.

| Table | One row per | Notes |
|---|---|---|
| `positions` | closed position | `slot` from the entry deal; `exit_deal` / `exit_order` linked by fill signature; `net` = profit + swap + commission; `group`, `cycle` |
| `orphans` | entry with no recorded exit | `latest_exit_bound` = when its level was re-placed, else end of cycle; `move_when_replaced` in $ of price |
| `orders`, `deals`, `open_positions`, `working_orders` | report row | `source_row` is the worksheet row; `*_raw` keeps original text |
| `account_balance_events` | deposit or withdrawal | |
| `report_metrics`, `metric_comparison` | report metric | reported and recomputed |
| `event_stream` | order placed / cancelled, entry, exit, balance change | order inside one second is a convention for order events; deals follow ticket order |
| `cycles` | ladder | centre, spacing, restart delay, start confidence, final close group, recorded P/L |
| `slot_generations` | grid order | generation within cycle + level + price, and what happened to the previous one |
| `close_groups` | closes at most 5 s apart | |
| `clock_segments` | period of constant clock shift | hours to add to report time |
| `fill_check` | deal | distance from the nearest correct-side quote within 2 s |
| `equity_estimate_m1` | minute | recorded positions only, no accrued swap |

Conventions: buys fill at ask, sells at bid. One lot is 100 oz (every closed position's profit agrees).
Missing exits are never given a P/L. Thresholds are in `src/straddle/config.py`.
