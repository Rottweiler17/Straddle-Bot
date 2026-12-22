"""Event-driven engine over a tick array.

Between events nothing changes, so each span is scanned with numpy for the first tick that
triggers a stop, meets a strategy condition, or reaches a scheduled time. Buys open at ask and
close at bid; sells the reverse. Equity drawdown is measured on every tick, not only at events.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .execution import Execution, ms, nights_charged

DAY = 86_400_000
EPS = 1e-9


@dataclass
class Order:
    id: int
    side: str
    price: float
    lots: float
    tag: object
    placed: int


@dataclass
class Position:
    id: int
    side: str
    price: float
    lots: float
    tag: object
    opened: int
    commission: float
    swap: float = 0.0


class Strategy:
    """Override what is needed. Callbacks may call engine.place_stop / cancel / close / drop."""

    def start(self, engine): ...
    def next_time(self): return None                       # ms of the next scheduled wake-up
    def condition(self, engine, t, bid, ask): return None  # boolean array over the span, or None
    def on_time(self, engine): ...
    def on_condition(self, engine): ...
    def on_fill(self, engine, position): ...


class Engine:
    def __init__(self, T, B, A, balance, execution=None):
        self.T, self.B, self.A = T, B, A
        self.x = execution or Execution()
        self.balance = self.peak = float(balance)
        self.orders, self.positions = {}, {}
        self.trades, self.log = [], []
        self.i = self.now = 0
        self._id = 0
        self.max_dd = (0.0, 0.0, None)          # amount, share of peak, time
        self.min_equity = (float(balance), None)
        self.max_positions, self.max_gross, self.max_net = 0, 0.0, 0.0
        self.ruined_at = None
        self.halted = False                      # a strategy sets this to end the run

    # -- strategy actions -------------------------------------------------------------
    def quote(self):
        return float(self.B[self.i]), float(self.A[self.i])

    def place_stop(self, side, price, lots, tag=None):
        self._id += 1
        self.orders[self._id] = Order(self._id, side, float(price), float(lots), tag, self.now)
        self._note("PLACE", side, price, lots, tag)
        return self._id

    def cancel(self, oid):
        o = self.orders.pop(oid, None)
        if o:
            self._note("CANCEL", o.side, o.price, o.lots, o.tag)
        return o is not None

    def close(self, pid):
        """Market close at the first tick at or after now + latency."""
        p = self.positions.pop(pid)
        j = self.i
        if self.x.latency_ms:
            j = min(int(np.searchsorted(self.T, self.now + self.x.latency_ms)), len(self.T) - 1)
        price = self.B[j] - self.x.slippage if p.side == "buy" else self.A[j] + self.x.slippage
        profit = round(self._pnl(p, float(price)), 2)
        self.balance += profit + p.swap
        self.trades.append({"tag": p.tag, "side": p.side, "lots": p.lots, "opened": p.opened, "open_price": p.price,
                            "closed": int(max(self.T[j], self.now)), "close_price": round(float(price), 2), "profit": profit,
                            "swap": round(p.swap, 2), "commission": -p.commission,
                            "net": round(profit + p.swap - p.commission, 2)})
        self._note("CLOSE", p.side, price, p.lots, p.tag)

    def drop(self, pid):
        """Remove a position with no P/L. Only for replaying records whose exit is unknown."""
        p = self.positions.pop(pid)
        self._note("DROP", p.side, p.price, p.lots, p.tag)

    # -- accounting -------------------------------------------------------------------
    def _pnl(self, p, price):
        return (price - p.price if p.side == "buy" else p.price - price) * p.lots * self.x.contract_size

    def _linear(self):
        """Equity = c + kb * bid + ka * ask for the current book."""
        c, kb, ka = self.balance, 0.0, 0.0
        for p in self.positions.values():
            k = p.lots * self.x.contract_size
            c += p.swap
            if p.side == "buy":
                kb += k; c -= k * p.price
            else:
                ka -= k; c += k * p.price
        return c, kb, ka

    def equity(self):
        c, kb, ka = self._linear()
        b, a = self.quote()
        return c + kb * b + ka * a

    def floating(self):
        return self.equity() - self.balance

    def _measure(self, lo, hi):
        """Peak, drawdown and minimum equity over ticks [lo, hi)."""
        if hi <= lo:
            return
        c, kb, ka = self._linear()
        if not self.positions:
            eq = np.array([c])
        else:
            eq = c + kb * np.asarray(self.B[lo:hi]) + ka * np.asarray(self.A[lo:hi])
        peak = np.maximum(np.maximum.accumulate(eq), self.peak)
        dd = peak - eq
        k = int(dd.argmax())
        if dd[k] > self.max_dd[0]:
            self.max_dd = (float(dd[k]), float(dd[k] / peak[k]), int(self.T[lo + k]))
        self.peak = float(peak[-1])
        m = int(eq.argmin())
        if eq[m] < self.min_equity[0]:
            self.min_equity = (float(eq[m]), int(self.T[lo + m]))
        if self.ruined_at is None and eq[m] <= 0:
            self.ruined_at = int(self.T[lo + int((eq <= 0).argmax())])

    def _note(self, event, side, price, lots, tag):
        self.log.append((self.now, event, side, round(float(price), 2), lots, tag))

    # -- main loop --------------------------------------------------------------------
    def _fill(self, o):
        q = float(self.A[self.i] if o.side == "buy" else self.B[self.i])
        price = o.price if self.x.stop_fill.at(self.now) == "order_price" else q
        price += self.x.slippage if o.side == "buy" else -self.x.slippage
        del self.orders[o.id]
        com = round(self.x.commission_per_lot.at(self.now) * o.lots, 2)
        self.balance -= com
        p = Position(o.id, o.side, round(price, 2), o.lots, o.tag, self.now, com)
        self.positions[p.id] = p
        self._note("FILL", p.side, p.price, p.lots, p.tag)
        buy = sum(q.lots for q in self.positions.values() if q.side == "buy")
        sell = sum(q.lots for q in self.positions.values() if q.side == "sell")
        self.max_positions = max(self.max_positions, len(self.positions))
        self.max_gross, self.max_net = max(self.max_gross, round(buy + sell, 2)), max(self.max_net, round(abs(buy - sell), 2))
        return p

    def _rollover(self, day_ms):
        n = nights_charged(pd.Timestamp(day_ms, unit="ms"))
        for p in self.positions.values():
            rate = (self.x.swap_long if p.side == "buy" else self.x.swap_short).at(day_ms)
            p.swap += rate * p.lots * n

    def _scan(self, lo, hi, strategy):
        """First index in [lo, hi) with a trigger or met condition; (hi, None) if none."""
        buys = min((o.price for o in self.orders.values() if o.side == "buy"), default=np.inf)
        sells = max((o.price for o in self.orders.values() if o.side == "sell"), default=-np.inf)
        size = 4096
        while lo < hi:
            e = min(lo + size, hi)
            b, a = np.asarray(self.B[lo:e]), np.asarray(self.A[lo:e])
            trig = (a >= buys - EPS) | (b <= sells + EPS)
            cond = strategy.condition(self, self.T[lo:e], b, a)
            hit = trig if cond is None else trig | cond
            k = int(hit.argmax())
            if hit[k]:
                return lo + k, ("trigger" if trig[k] else "condition")
            lo, size = e, min(size * 4, 1 << 20)
        return hi, None

    def run(self, strategy, start, end):
        self.now, end = ms(start), ms(end)
        self.i = min(int(np.searchsorted(self.T, self.now)), len(self.T) - 1)
        strategy.start(self)
        lo = self.i                                       # first tick not yet examined
        day = self.now // DAY * DAY
        while True:
            wake = strategy.next_time()
            wake = max(wake, self.now) if wake is not None else None
            stop = min(end, day + DAY, wake if wake is not None else end)
            hi = int(np.searchsorted(self.T, stop))       # ticks strictly before the scheduled time
            j, why = self._scan(lo, hi, strategy)
            self._measure(lo, min(j + 1, hi))
            if why:
                self.i, self.now = j, int(self.T[j])
                lo = j + 1
                if why == "trigger":
                    q = self.A[j], self.B[j]
                    due = [o for o in self.orders.values()
                           if (q[0] >= o.price - EPS if o.side == "buy" else q[1] <= o.price + EPS)]
                    for o in sorted(due, key=lambda o: (o.side, o.price if o.side == "buy" else -o.price, o.id)):
                        strategy.on_fill(self, self._fill(o))
                else:
                    strategy.on_condition(self)
                self._measure(j, j + 1)                   # equity right after the event
                if self.halted:
                    return self
                continue
            lo, self.now = max(lo, hi), stop
            self.i = min(max(hi, 0), len(self.T) - 1)     # next available quote
            if stop == day + DAY:
                self._rollover(day)
                day += DAY
            if wake is not None and stop == wake:
                strategy.on_time(self)
            if stop >= end or self.halted:
                return self
