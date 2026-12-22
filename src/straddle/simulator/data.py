"""Market arrays for the engine: cached ticks, or pseudo-ticks from M1 bars."""
import json

import numpy as np

from .. import config as C, market


def load_cached_ticks():
    """Memory-mapped ticks written by run.py for exactly this raw file and parser version."""
    facts = json.loads((C.PROCESSED / "facts.json").read_text())
    f = next(x for x in facts["files"] if x["name"] == C.TICKS_CSV.name)
    if C.TICKS_CSV.stat().st_size != f["bytes"]:
        raise SystemExit("raw tick file changed: run `python run.py` first")
    key = f"{f['sha256'][:16]}_{market.sha256(market.__file__)[:8]}"
    try:
        return tuple(np.load(C.PROCESSED / f"ticks_{key}_{n}.npy", mmap_mode="r") for n in "TBA")
    except FileNotFoundError:
        raise SystemExit("tick cache missing: run `python run.py` first")


def ticks_from_m1(m1, path):
    """Four pseudo-ticks per bar along open-high-low-close or open-low-high-close.

    The real path inside a bar is unknown. Run both and treat any difference as ambiguous.
    """
    if path not in ("OHLC", "OLHC"):
        raise ValueError(path)
    cols = {"O": "open", "H": "high", "L": "low", "C": "close"}
    t = m1.index.values.astype("datetime64[ms]").astype("i8")
    T = (t[:, None] + np.array([0, 20_000, 40_000, 59_000])).ravel()
    B = np.column_stack([m1[cols[c]].values for c in path]).ravel()
    return T, B, B + np.repeat(m1.spread.values * .01, 4)


def tick_windows(T, gap_hours=60):
    """Continuous coverage windows, split at gaps longer than a weekend."""
    cut = np.where(np.diff(T) > gap_hours * 3_600_000)[0]
    lo, hi = np.r_[0, cut + 1], np.r_[cut, len(T) - 1]
    return [(int(T[a]), int(T[b])) for a, b in zip(lo, hi)]
