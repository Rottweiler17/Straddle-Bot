"""Run every test file, three at a time (more would run out of memory):  python run_tests.py"""
import subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


def run(f):
    t = time.time()
    r = subprocess.run([sys.executable, str(f)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return f.name, r.returncode, r.stdout, time.time() - t


bad = 0
files = sorted((Path(__file__).parent / "tests").glob("test_*.py"), key=lambda f: ("presets" not in f.name, "mt5" not in f.name, f.name))
with ThreadPoolExecutor(3) as pool:
    for j in as_completed([pool.submit(run, f) for f in files]):  # slowest files start first
        name, code, out, s = j.result()
        bad |= code != 0
        print(f"{'FAIL' if code else 'PASS'}  {name}  {s:.0f}s  {out.strip().splitlines()[-1]}", flush=True)
        if code:
            print(out)
sys.exit(1 if bad else 0)
