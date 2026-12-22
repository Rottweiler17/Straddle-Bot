"""Candidate grid-close rules, inferred from the record. A hypothesis under test, not the EA's code."""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .engine import Strategy
from .execution import Schedule, ms

BAR = 300_000                                                 # the spike guard works on 5-minute bars


@dataclass(frozen=True)
class CloseRules:
    target: Schedule = field(default_factory=lambda: Schedule((("2026-10-13", 8.0), ("2026-11-25", 6.0))))
    commissions_reserved: float = 2.0       # target is compared with open P/L minus this many entry commissions
    target_unit: str = "cash"               # "cash", "balance_pct" or "spacing" (multiples of level spacing, per 0.01 lot)
    spike_multiple: float = 4.0             # close when the current bar's true range reaches this many average ranges
    spike_period: int = 50                  # simple average of completed bars; multiple <= 0 disables the guard


def spike_ratio(T, B, m1, period):
    """For every tick: true range of its 5-minute bar so far, over the average true range of earlier bars."""
    b = m1.resample("5min").agg({"high": "max", "low": "min", "close": "last"}).dropna()
    pc = b.close.shift()
    tr = np.maximum(b.high - b.low, np.maximum((b.high - pc).abs(), (b.low - pc).abs()))
    avg = tr.rolling(period).mean().shift(1).values            # completed bars only
    bar = np.asarray(T) // BAR
    g = pd.Series(np.asarray(B)).groupby(bar)
    hi, lo = g.cummax().values, g.cummin().values
    k = np.searchsorted(b.index.values.astype("datetime64[ms]").astype("i8"), bar * BAR, "right") - 1
    last = pc.values[k]
    return np.maximum(hi - lo, np.maximum(np.abs(hi - last), np.abs(lo - last))) / avg[k]


class GridClose(Strategy):
    """Holds one given ladder and closes everything when a rule fires, then halts."""

    def __init__(self, orders, rules, ratio=None, spacing=None):
        self.o, self.r, self.ratio, self.spacing = orders, rules, ratio, spacing
        self.reason, self.closed_at, self.n = None, None, 0

    def start(self, e):
        for x in self.o:
            e.place_stop(*x)
        self.start_balance = e.balance

    def _target(self, e):
        x = self.r.target.at(e.now)
        if self.r.target_unit == "balance_pct":
            return x / 100 * self.start_balance
        return x * self.spacing if self.r.target_unit == "spacing" else x

    def _profit(self, e, bid, ask):
        c, kb, ka = e._linear()
        com = sum(p.commission for p in e.positions.values())
        return c - e.balance + kb * bid + ka * ask - self.r.commissions_reserved * com

    def _spike(self, e, t):
        if self.r.spike_multiple <= 0:
            return np.zeros(len(t), bool)
        i = int(np.searchsorted(e.T, t[0]))
        return self.ratio[i:i + len(t)] >= self.r.spike_multiple

    def condition(self, e, t, bid, ask):
        hit = self._spike(e, t)
        return hit | (self._profit(e, bid, ask) >= self._target(e) - 1e-6) if e.positions else hit

    def on_condition(self, e):
        b, a = e.quote()
        won = bool(e.positions) and self._profit(e, b, a) >= self._target(e) - 1e-6
        self.reason, self.closed_at, self.n = ("TARGET" if won else "SPIKE"), e.now, len(e.positions)
        for p in list(e.positions):
            e.close(p)
        e.halted = True


@dataclass(frozen=True)
class GridRules:
    close: CloseRules = field(default_factory=CloseRules)
    lots: tuple = (.01,) * 3 + (.06,) * 3 + (.12,) * 4
    spacing_pct: float = .125
    restart_s: float = 33.0
    pause_bars: int = 31                    # PLACEHOLDER: median observed pause. The real release rule is unknown


class GridEA(GridClose):
    """Free-running candidate: ladder, close rules, restart. No individual exits (none seen as an EA rule)."""

    def __init__(self, rules, ratio):
        super().__init__([], rules.close, ratio)
        self.g, self.wake, self.cycles = rules, None, []

    def start(self, e):
        self.wake = e.now

    def next_time(self):
        return self.wake

    def on_time(self, e):
        self.wake = None
        bid, ask = e.quote()
        mid = (bid + ask) / 2
        self.spacing = round(mid * self.g.spacing_pct / 100, 2)
        self.start_balance, self.opened = e.balance, e.now
        for k, v in enumerate(self.g.lots, 1):
            e.place_stop("buy", round(mid + k * self.spacing, 2), v, f"B{k}")
            e.place_stop("sell", round(mid - k * self.spacing, 2), v, f"S{k}")

    def condition(self, e, t, bid, ask):
        return super().condition(e, t, bid, ask) if e.orders or e.positions else None

    def on_condition(self, e):
        super().on_condition(e)
        e.halted = False
        for o in list(e.orders):
            e.cancel(o)
        self.cycles.append({"opened": self.opened, "closed": e.now, "reason": self.reason, "positions": self.n,
                            "net": round(e.balance - self.start_balance, 2)})
        self.wake = e.now + int(self.g.restart_s * 1000)
        if self.reason == "SPIKE":
            self.wake = (e.now // BAR + self.g.pause_bars) * BAR
