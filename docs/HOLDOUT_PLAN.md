# Holdout plan (written before the holdout was opened)

Holdout: tick window Dec 10 - Dec 22. Fit: Nov 9 - Nov 19 and Nov 26 - Dec 4. The tick-level rule tests used only the fit windows.
Limits: earlier milestones already looked at Dec 10-22 for data quality, re-entries, overall close totals and one-day
detail (Dec 22), so this period is unseen for rule fitting but not wholly unseen.

Frozen settings (`CloseRules` defaults in `src/straddle/simulator/candidate.py`):
- Close all when open P/L minus two entry commissions reaches $6.00 (from Nov 25; $8.00 before).
- Close all when the current 5-minute bar's true range reaches 4.0 times its 50-bar simple average.

Pass marks for cycles without individual or missing exits:
1. At least 80% of closes within 60 s of the record.
2. Beats fixed $12, balance-percent and spacing-based targets on closes within 3 s.
3. Spike guard: helps if it matches more losing cycles than "no spike guard" without lowering the 60 s share by more than 2 points.

After Dec 17 commission is zero, so the $6.00 rule and the gross $6.35 rule predict different closes. That comparison is
informative and was not tuned on.
