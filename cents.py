"""Cent-account simulation:  python cents.py  (about 1 minute)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from straddle.simulator.cent_test import main

if __name__ == "__main__":
    main()
