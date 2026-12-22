# Grid-close rules: holdout period

Each rule gets the ladder the account really placed and must close it when the account did. The candidate is a hypothesis that reproduces timing; it is not the EA's code.

## Scores on untouched cycles

| rule | cycles | close within 3 s | within 60 s | same positions | too early | too late or never | losing cycles matched | losing cycles | median net error |
|---|---|---|---|---|---|---|---|---|---|
| candidate | 96 | 0.75 | 0.906 | 0.927 | 0.031 | 0.062 | 0.5 | 2 | 0.66 |
| no spike guard | 96 | 0.75 | 0.906 | 0.938 | 0.031 | 0.062 | 0.5 | 2 | 0.68 |
| spike 3 | 96 | 0.688 | 0.823 | 0.844 | 0.115 | 0.062 | 0.5 | 2 | 0.66 |
| spike 3.5 | 96 | 0.719 | 0.875 | 0.896 | 0.062 | 0.062 | 0.5 | 2 | 0.685 |
| spike 4.5 | 96 | 0.75 | 0.906 | 0.938 | 0.031 | 0.062 | 0.5 | 2 | 0.68 |
| spike 5 | 96 | 0.75 | 0.906 | 0.938 | 0.031 | 0.062 | 0.5 | 2 | 0.68 |
| spike 4 / 14 bars | 96 | 0.75 | 0.906 | 0.938 | 0.031 | 0.062 | 0.5 | 2 | 0.68 |
| gross target 8.40 / 6.35 | 96 | 0.677 | 0.885 | 0.906 | 0.042 | 0.073 | 0.5 | 2 | 0.69 |
| one commission 8.20 / 6.15 | 96 | 0.688 | 0.885 | 0.917 | 0.042 | 0.073 | 0.5 | 2 | 0.78 |
| fixed $12 | 96 | 0.083 | 0.26 | 0.771 | 0.01 | 0.729 | 0.5 | 2 | 4.94 |
| fixed $7 | 96 | 0.531 | 0.781 | 0.927 | 0.021 | 0.198 | 0.5 | 2 | 1.32 |
| 0.35% of balance | 96 | 0.219 | 0.469 | 0.885 | 0.021 | 0.51 | 0.5 | 2 | 2.71 |
| 1.5 x spacing | 96 | 0.542 | 0.802 | 0.927 | 0.021 | 0.177 | 0.5 | 2 | 1.28 |

## Cycles the candidate misses by more than 60 s

| cycle | start | recorded_n | engine_n | reason | delay_s | recorded_net | engine_net | same_positions |
|---|---|---|---|---|---|---|---|---|
| 608 | 2026-12-11 01:33:38 | 5 | 5 | TARGET | -179.6 | 4.37 | 7.35 | True |
| 614 | 2026-12-11 09:39:18 | 2 | 2 | TARGET | -209.24 | 5.94 | 6.19 | True |
| 675 | 2026-12-17 19:00:52 | 2 | 2 | TARGET | 80.12 | 5.37 | 6.05 | True |
| 677 | 2026-12-17 19:38:12 | 2 | 2 | TARGET | 326 | 5.34 | 6.03 | True |
| 678 | 2026-12-17 19:56:44 | 2 | 0 | NONE |  | 5.28 |  | False |
| 688 | 2026-12-18 12:11:26 | 2 | 2 | TARGET | 321.1 | 5.04 | 6.04 | True |
| 691 | 2026-12-18 15:46:35 | 2 | 2 | TARGET | 537.85 | 5.15 | 6.02 | True |
| 693 | 2026-12-18 16:41:55 | 2 | 2 | TARGET | 95.01 | 5.17 | 6.02 | True |
| 698 | 2026-12-18 23:55:55 | 6 | 2 | TARGET | -8599.64 | -75.31 | 6.63 | False |

## Cycles with individual, missing or re-placed exits

Excluded above. `rules_alone_net` is what the candidate would have made with the original lots and no other intervention. Recorded P/L omits positions whose exit is missing.

Total recorded $335.78; rules alone $-338.84.

| cycle | start | missing_exits | recorded_net | rules_alone_net | reason | recorded_hours | rules_alone_hours | worst_equity_drop |
|---|---|---|---|---|---|---|---|---|
| 598 | 2026-12-10 04:54:17 | 6 | -1.84 | -440.73 | SPIKE | 4.9 | 10.6 | 644.99 |
| 670 | 2026-12-17 01:40:25 | 3 | 12.51 | -24.53 | SPIKE | 5.3 | 1.4 | 25.34 |
| 709 | 2026-12-21 17:00:50 | 2 | 58.48 | -11.43 | SPIKE | 13.7 | 8.3 | 27.18 |
| 674 | 2026-12-17 17:14:29 | 1 | 5.76 | 6.08 | TARGET | 1.8 | 2.1 | 10.12 |
| 685 | 2026-12-18 04:39:52 | 2 | 5.74 | 6.17 | TARGET | 5.9 | 6.4 | 21.32 |
| 645 | 2026-12-15 06:59:32 | 2 | 111.7 | 6.19 | TARGET | 9 | 0.8 | 5.82 |
| 600 | 2026-12-10 10:10:54 | 0 | 9.68 | 6.2 | TARGET | 0.4 | 0.3 | 10.18 |
| 627 | 2026-12-11 17:16:43 | 0 | 11.28 | 6.25 | TARGET | 0.2 | 0.1 | 3.68 |
| 599 | 2026-12-10 09:46:04 | 0 | 8.07 | 6.28 | TARGET | 0.4 | 0.4 | 10.88 |
| 671 | 2026-12-17 07:00:03 | 3 | -7.52 | 6.4 | TARGET | 5.6 | 2.4 | 8.31 |
| 626 | 2026-12-11 16:53:54 | 0 | 8.32 | 6.44 | TARGET | 0.4 | 0.1 | 6.03 |
| 634 | 2026-12-14 10:18:18 | 1 | 6.07 | 7.03 | TARGET | 4.3 | 4.5 | 55.34 |
| 612 | 2026-12-11 04:31:19 | 1 | 12.03 | 7.15 | TARGET | 4.2 | 4.2 | 27.97 |
| 602 | 2026-12-10 10:53:02 | 3 | 12.49 | 7.3 | TARGET | 3.8 | 4.4 | 137.33 |
| 628 | 2026-12-11 17:31:11 | 1 | 8.18 | 8.02 | TARGET | 0.9 | 0.9 | 15.13 |
| 622 | 2026-12-11 12:46:09 | 0 | 7.3 | 8.21 | TARGET | 2 | 2.2 | 15.93 |
| 629 | 2026-12-11 18:25:22 | 1 | 6.86 | 8.46 | TARGET | 55.1 | 55.1 | 36.75 |
| 611 | 2026-12-11 03:52:05 | 2 | 6.99 | 8.79 | TARGET | 0.6 | 5.8 | 68.13 |
| 625 | 2026-12-11 15:15:30 | 0 | 29.65 | 9.78 | TARGET | 1.6 | 1.6 | 40.58 |
| 703 | 2026-12-21 05:58:41 | 4 | 6.77 | 10.05 | TARGET | 5.3 | 9.8 | 194.17 |
| 643 | 2026-12-14 17:09:54 | 4 | 17.26 | 13.05 | TARGET | 12.7 | 22.1 | 730.24 |

## Free run

The candidate runs unattended from the start of each window. The pause length after a spike is a placeholder, there are no individual exits, and margin calls are not modelled, so this shows risk and is not a forecast.

| measure | Dec 10 - Dec 22 |
|---|---|
| cycles recorded | 117 |
| cycles engine | 108 |
| net recorded | 880.06 |
| net engine | -2313.72 |
| worst cycle recorded | -75.31 |
| worst cycle engine | -2506.13 |
| spike closes engine | 6 |
| open P/L at end | 0 |
| worst cycle engine opened | 2026-12-17 10:53:33 |
| equity reached zero | 2026-12-18 11:01:47 |
| max equity drawdown engine % | 113.3 |
| max positions engine | 17 |
