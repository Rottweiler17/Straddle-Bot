"""Compare lot sizes over many week-long runs:  python lots.py  (about 4 minutes)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from straddle.simulator.lot_test import main

if __name__ == "__main__":
    main()
