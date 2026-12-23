"""Settings search and profit/loss ranges:  python sizes.py  (about 7 minutes; or name steps: sweep near final ticks)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from straddle.simulator.size_test import main

if __name__ == "__main__":
    main(sys.argv[1:])
