"""Trailing-straddle research (needs Visual C++):  python trail.py prepare   then   python trail.py stress"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from straddle.simulator.trail_test import main

if __name__ == "__main__":
    main(sys.argv[1:])
