"""Replay the recorded instructions through the engine and report how well it reproduces the broker:  python replay.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from straddle.simulator.validate import main

if __name__ == "__main__":
    main()
