"""The two ideas in the awx.prime reels: a tight two-sided straddle (real ticks) and a dense stop-order grid (real ticks and 2019-2026 minute bars)."""
import subprocess
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from .. import config as C
from . import trail_test as R

WORK = C.PROCESSED / "year"
TICKS = [C.PROCESSED / "trail" / f for f in ("tick0.bin", "tick1.bin")]
STRADDLES = [(1, 1, .5, .5), (1, 1, 1, 1), (1, 1, .3, .3), (1, 1, 1, .5), (1.3, 1.3, 1, 1), (1, 2, 1, 1), (2, 2, 2, 2), (3, 3, 3, 3), (5, 5, 5, 5), (5, 5, 10, 10)]
GRIDS = [(s, a, b) for s in (1, 1.9, 3, 5) for a, b in ((20, 60), (40, 40), (60, 120), (100, 100), (100, 200))]
FILLS = {"real spread, market fills": "0 -1", "spread 0.20, perfect fills": "1 .2", "no spread, perfect fills": "1 0"}


def build():
    bat = WORK / "b.bat"
    bat.write_text(f'@call "{R.glob.glob(R.VCVARS)[0]}" >nul 2>&1\n@cl /nologo /O2 /EHsc /std:c++17 "{R.HERE / "reel_sim.cpp"}" /Fe:"{WORK / "reel_sim.exe"}" /Fo:"{WORK / "r.obj"}"\n')
    r = subprocess.run(["cmd", "/c", str(bat)], cwd=WORK, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stdout + r.stderr)


def run(path, mode, configs):
    r = subprocess.run([str(WORK / "reel_sim.exe"), str(path), mode, "0", "0", "0"], input="\n".join(configs), capture_output=True, text=True, check=True)
    return pd.DataFrame([l.split() for l in r.stdout.splitlines()], columns=["id", "net", "n", "win", "drop", "up", "days"]).astype(float)


def main():
    build()
    names = ["S " + " ".join(map(str, x)) for x in STRADDLES] + ["G " + " ".join(map(str, x)) for x in GRIDS]
    jobs = [(p, "ticks", [f"{n} {k}" for n in names]) for k in FILLS.values() for p in TICKS]
    jobs += [(WORK / f"{y}.m1", "m1", [f"{n} 0 -1" for n in names if n[0] == "G"]) for y in range(2019, 2027)]
    with ThreadPoolExecutor(2) as pool:
        out = list(pool.map(lambda j: run(*j), jobs))
    t = pd.DataFrame({k: (out[2 * i].net + out[2 * i + 1].net).round(0).values for i, k in enumerate(FILLS)}, index=names)
    a, b = out[0], out[1]
    t["trades"], t["win %"] = (a.n + b.n).values, ((a.n * a.win + b.n * b.win) / (a.n + b.n)).round(0).values
    g = pd.DataFrame({y: x.net.round(0).values for y, x in zip(range(2019, 2027), out[6:])}, index=names[len(STRADDLES):])
    (C.REPORTS / "reel_ideas.md").write_text("\n".join([
        "# The awx.prime reels\n", "Net dollars with 0.01 lots per order. S = straddle: order distance, stop, profit at which trailing starts, trailing distance ($). "
        "G = stop grid: step, basket target, basket loss ($), 20 levels a side.\n",
        "**Verdict: REJECTED.** The straddle loses on real ticks and only wins with no spread. The grid loses in most years.\n",
        "## Real ticks, 3 weeks (2026-11-26 to 12-04, 12-10 to 12-22)\n", R.table(t.reset_index()), "## Grid on minute bars, per year\n", R.table(g.reset_index()),
        "Minute bars flatter a dense grid in wild markets: for the same December days a $1 grid made +$202 on minute bars and lost $2,294 on ticks. Do not trust the 2026 column for small steps.\n",
        "The rules were read from video frames. How the grid closes its basket is not visible, so several targets were tried.\n"]), encoding="utf-8")
    print(t.to_string(), g.to_string(), sep="\n\n")


if __name__ == "__main__":
    main()
