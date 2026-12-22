"""The user's own bot: the candidate grid at fixed lots plus two loss limits the original did not show.

The MT5 version is mt5/StraddleGridDemo.mq5. Keep the two in step.
"""
from dataclasses import dataclass, field

import numpy as np

from .candidate import BAR, CloseRules, GridEA, GridRules
from .engine import DAY
from .execution import Schedule


def _grid():
    return GridRules(close=CloseRules(target=Schedule((("2026-10-01", 6.0),))), lots=(.01,) * 10)


@dataclass(frozen=True)
class BotRules:
    grid: GridRules = field(default_factory=_grid)
    max_loss: float = 0.0        # close the grid when open P/L after costs is this far below zero; 0 = off
    daily_loss: float = 0.0      # close and stop for the day when equity is this far below its level at midnight; 0 = off


class Bot(GridEA):
    def __init__(self, rules, ratio):
        super().__init__(rules.grid, ratio)
        self.b, self.day, self.day_equity = rules, None, None

    def _new_day(self, t, equity):
        if t // DAY != self.day:
            self.day, self.day_equity = t // DAY, equity

    def on_time(self, e):
        self._new_day(e.now, e.equity())
        super().on_time(e)

    def _losses(self, e, bid, ask):
        c, kb, ka = e._linear()
        eq = c + kb * bid + ka * ask
        grid = self._profit(e, bid, ask) <= -self.b.max_loss if self.b.max_loss else eq < -np.inf
        day = eq - self.day_equity <= -self.b.daily_loss if self.b.daily_loss else eq < -np.inf
        return grid, day

    def condition(self, e, t, bid, ask):
        if not (e.orders or e.positions):
            return None
        c, kb, ka = e._linear()
        self._new_day(int(t[0]), c + kb * float(bid[0]) + ka * float(ask[0]))   # the engine never scans across midnight
        hit = super().condition(e, t, bid, ask)
        if e.positions:
            grid, day = self._losses(e, bid, ask)
            hit = hit | grid | day
        return hit

    def on_condition(self, e):
        grid, day = self._losses(e, *e.quote()) if e.positions else (False, False)
        super().on_condition(e)
        if self.reason == "TARGET" or not (grid or day):
            return
        self.reason = self.cycles[-1]["reason"] = "DAY LIMIT" if day else "MAX LOSS"
        self.wake = (e.now // DAY + 1) * DAY if day else (e.now // BAR + self.g.pause_bars) * BAR


DEMO = BotRules(max_loss=100.0, daily_loss=150.0)             # the defaults of the MT5 demo bot
