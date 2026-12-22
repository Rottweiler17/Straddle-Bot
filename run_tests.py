"""Run every test file in parallel:  python run_tests.py"""
import subprocess, sys
from pathlib import Path

jobs = [(f.name, subprocess.Popen([sys.executable, str(f)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
        for f in sorted((Path(__file__).parent / "tests").glob("test_*.py"))]
bad = 0
for name, j in jobs:
    out = j.communicate()[0]
    bad |= j.returncode
    print(f"{'PASS' if j.returncode == 0 else 'FAIL'}  {name}  {out.strip().splitlines()[-1]}")
    if j.returncode:
        print(out)
sys.exit(1 if bad else 0)
