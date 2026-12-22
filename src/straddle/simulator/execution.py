"""Execution and cost assumptions. Defaults are what the broker's own records show (docs/MODEL_ASSUMPTIONS.md)."""
from bisect import bisect_right
from dataclasses import dataclass, field
from typing import Tuple

import pandas as pd


def ms(t):
    return pd.Timestamp(t).value // 10**6


@dataclass(frozen=True)
class Schedule:
    """Piecewise-constant setting: ((start time, value), ...). Before the first start, the first value applies."""
    steps: Tuple

    def at(self, t_ms):
        keys = [ms(s) for s, _ in self.steps]
        return self.steps[max(bisect_right(keys, t_ms) - 1, 0)][1]


@dataclass(frozen=True)
class Execution:
    # "order_price": a stop fills at its own price. "market": it fills at the triggering quote.
    stop_fill: Schedule = field(default_factory=lambda: OBSERVED_STOP_FILL)
    commission_per_lot: Schedule = field(default_factory=lambda: OBSERVED_COMMISSION)   # charged at entry
    swap_long: Schedule = field(default_factory=lambda: OBSERVED_SWAP_LONG)             # per lot per night
    swap_short: Schedule = field(default_factory=lambda: OBSERVED_SWAP_SHORT)
    latency_ms: int = 0            # delay before a market close executes
    slippage: float = 0.0          # $ per oz, always against the trader, on every fill
    contract_size: float = 100.0


OBSERVED_STOP_FILL = Schedule((("2026-10-01", "order_price"), ("2026-12-01 11:00", "market"),
                                ("2026-12-03 14:30", "order_price")))
OBSERVED_COMMISSION = Schedule((("2026-10-01", 9.0), ("2026-12-17 14:00", 0.0)))
OBSERVED_SWAP_LONG = Schedule((("2026-10-01", -47.0), ("2026-11-19", 0.0)))
OBSERVED_SWAP_SHORT = Schedule((("2026-10-01", 24.0), ("2026-11-19", 0.0)))


def nights_charged(day):
    """Rollover at the end of `day`: Wednesday counts three, weekends none."""
    return {2: 3, 5: 0, 6: 0}.get(day.dayofweek, 1)
