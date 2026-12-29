# Straddle EA research

Reconstructs what an observed XAUUSD grid EA did, from its MT5 history report and market data.
Research only: no live trading, and the original EA has not been reverse-engineered.

    python run.py          # raw files -> data/processed/*.csv -> reports/*.md
    python replay.py       # recorded instructions -> replay engine -> reports/replay_validation.md
    python rules.py        # candidate close rules, fit period (add --holdout for Dec 10-22)
    python lots.py         # lot-size comparison (about 5 minutes)
    python limits.py       # loss-limit comparison for the bot (about 3 minutes)
    python cents.py        # cent-account simulation (about 1 minute)
    python sizes.py        # settings search and profit/loss ranges (about 7 minutes)
    python news.py         # news-filter simulation (about 1 minute)
    python trail.py prepare    # trailing-straddle research; then: python trail.py stress
    python run_tests.py    # all tests, three files at a time

Needs Python 3.9 and `requirements.txt`. Raw files stay in this folder, are only read, and are ignored by git
together with everything in `data/`. Parsed ticks are cached under the raw file's SHA-256.

| Path | Contents |
|---|---|
| `src/straddle/parser.py` | Report workbook to tables |
| `src/straddle/market.py` | Ticks, M1, quality checks, clock alignment |
| `src/straddle/linkage.py` | Order, deal and position links; event stream |
| `src/straddle/cycles.py` | Ladders, cycles, level re-entries, missing exits |
| `src/straddle/metrics.py` | Report metrics, drawdown, exposure |
| `src/straddle/reporting.py` | Markdown reports and case studies |
| `src/straddle/simulator/` | Replay engine, execution rules, validation against the record |
| `docs/HOLDOUT_PLAN.md` | Settings and pass marks fixed before the holdout |
| `docs/MODEL_ASSUMPTIONS.md` | Execution rules and the evidence for them |
| `docs/EVIDENCE_LOG.md` | What is confirmed, inferred, guessed or unknown |
| `docs/DATA_DICTIONARY.md` | Tables and conventions |

Reports: [data quality](reports/data_quality.md), [event reconstruction](reports/event_reconstruction.md),
[metrics and risk](reports/metrics_and_risk.md), [case studies](reports/case_studies.md),
[replay validation](reports/replay_validation.md),
close rules on the [fit](reports/close_rules_fit.md) and [holdout](reports/close_rules_holdout.md) periods,
[lot sizes](reports/lot_sizes.md), [loss limits](reports/loss_limits.md).

The demo-only MT5 bots (standard and cent) are in [mt5](mt5/README.md).
