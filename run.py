"""Rebuild every derived table and report from the raw files:  python run.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from straddle.pipeline import main

if __name__ == "__main__":
    main()
