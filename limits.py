"""Test loss limits for the bot:  python limits.py  (about 3 minutes)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from straddle.simulator.limit_test import main

if __name__ == "__main__":
    main()
