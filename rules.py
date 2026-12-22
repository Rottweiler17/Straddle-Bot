"""Test candidate close rules cycle by cycle:  python rules.py  (fit period)  |  python rules.py --holdout"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from straddle.simulator.rule_test import main

if __name__ == "__main__":
    main()
