"""Paths and explicit research assumptions. Nothing here is recovered EA logic."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORT_XLSX = ROOT / "Last 3 month data.xlsx"
M1_CSV = ROOT / "XAUUSD_M1_bars_3months.csv"
TICKS_CSV = ROOT / "XAUUSD_ticks.csv"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

TICK_WORKERS = 3
TICK_GAP_MINUTES = 10          # report gaps longer than this
STALE_QUOTE_MS = 60_000        # a quote older than this is treated as missing
CLUSTER_GAP_S = 5              # closes at most this far apart form one group
LADDER_PAIR_S = 5              # B1 and S1 placed within this = new ladder
LADDER_BUILD_S = 60            # orders placed this soon after B1/S1 belong to the new ladder
LADDER_MIN_ORDERS = 12         # fewer than this is not treated as a full fresh ladder
CONTRACT_SIZE = 100            # verified against every closed position
