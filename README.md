# Straddle EA research

Reconstructs what an observed XAUUSD grid EA did, from its MT5 history report and market data.
Research only: no live trading, and the original EA has not been reverse-engineered.

    python run.py          # raw files -> data/processed/*.csv -> reports/*.md
    python run_tests.py    # all tests, in parallel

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
| `docs/EVIDENCE_LOG.md` | What is confirmed, inferred, guessed or unknown |
| `docs/DATA_DICTIONARY.md` | Tables and conventions |

Reports: [data quality](reports/data_quality.md), [event reconstruction](reports/event_reconstruction.md),
[metrics and risk](reports/metrics_and_risk.md), [case studies](reports/case_studies.md).
