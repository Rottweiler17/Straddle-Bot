# Grid-close rules: fit period

Each rule gets the ladder the account really placed and must close it when the account did. The candidate is a hypothesis that reproduces timing; it is not the EA's code.

## Scores on untouched cycles

| rule | cycles | close within 3 s | within 60 s | same positions | too early | too late or never | losing cycles matched | losing cycles | median net error |
|---|---|---|---|---|---|---|---|---|---|
| candidate | 151 | 0.808 | 0.874 | 0.901 | 0.079 | 0.046 | 0.667 | 15 | 0.4 |
| no spike guard | 151 | 0.808 | 0.861 | 0.894 | 0.046 | 0.093 | 0.2 | 15 | 0.4 |
| spike 3 | 151 | 0.702 | 0.788 | 0.808 | 0.179 | 0.033 | 0.467 | 15 | 0.39 |
| spike 3.5 | 151 | 0.735 | 0.808 | 0.834 | 0.159 | 0.033 | 0.467 | 15 | 0.39 |
| spike 4.5 | 151 | 0.834 | 0.887 | 0.927 | 0.06 | 0.053 | 0.6 | 15 | 0.4 |
| spike 5 | 151 | 0.821 | 0.874 | 0.914 | 0.06 | 0.066 | 0.467 | 15 | 0.395 |
| spike 4 / 14 bars | 151 | 0.808 | 0.868 | 0.901 | 0.073 | 0.06 | 0.467 | 15 | 0.4 |
| gross target 8.40 / 6.35 | 151 | 0.788 | 0.874 | 0.881 | 0.086 | 0.04 | 0.6 | 15 | 0.395 |
| one commission 8.20 / 6.15 | 151 | 0.808 | 0.881 | 0.887 | 0.079 | 0.04 | 0.667 | 15 | 0.4 |
| fixed $12 | 151 | 0.159 | 0.391 | 0.762 | 0.046 | 0.563 | 0.6 | 15 | 5 |
| fixed $7 | 151 | 0.49 | 0.762 | 0.874 | 0.119 | 0.119 | 0.6 | 15 | 1.14 |
| 0.35% of balance | 151 | 0.45 | 0.742 | 0.828 | 0.152 | 0.106 | 0.533 | 15 | 1.31 |
| 1.5 x spacing | 151 | 0.51 | 0.788 | 0.874 | 0.113 | 0.099 | 0.6 | 15 | 1.02 |

## Cycles the candidate misses by more than 60 s

| cycle | start | recorded_n | engine_n | reason | delay_s | recorded_net | engine_net | same_positions |
|---|---|---|---|---|---|---|---|---|
| 270 | 2026-11-09 14:40:32 | 7 | 5 | SPIKE | -227.26 | 4.69 | -32.14 | False |
| 271 | 2026-11-09 22:42:58 | 7 | 0 | SPIKE | -25563 | 13.71 | 0 | False |
| 277 | 2026-11-10 18:45:00 | 2 | 2 | TARGET | -1665.88 | 7.98 | 8.22 | True |
| 278 | 2026-11-10 19:18:46 | 2 | 2 | TARGET | -1069.32 | 7.68 | 10.6 | True |
| 279 | 2026-11-10 19:40:07 | 4 | 5 | TARGET | 15711.5 | -17.85 | 9.29 | False |
| 281 | 2026-11-11 15:00:20 | 2 | 2 | TARGET | -171.94 | 8.24 | 8.22 | True |
| 284 | 2026-11-11 20:58:28 | 2 | 2 | TARGET | -64.89 | 8.74 | 8.21 | True |
| 287 | 2026-11-12 03:20:37 | 2 | 2 | TARGET | -75.67 | 8.28 | 8.18 | True |
| 292 | 2026-11-12 13:21:49 | 2 | 4 | SPIKE | 2322.53 | 8.09 | -1.34 | False |
| 293 | 2026-11-12 15:31:31 | 6 | 2 | SPIKE | -867.47 | 29.38 | -10.18 | False |
| 294 | 2026-11-12 16:24:47 | 1 | 2 | TARGET | 209.71 | -1.69 | 8.19 | False |
| 301 | 2026-11-16 07:50:44 | 2 | 5 | TARGET | 822.08 | -10.05 | 9.11 | False |
| 439 | 2026-11-26 16:42:14 | 7 | 8 | TARGET | 89.92 | -38.7 | 8.76 | False |
| 444 | 2026-11-27 07:34:18 | 3 | 7 | TARGET | 5269.37 | -20.17 | 8.05 | False |
| 447 | 2026-11-27 09:41:03 | 2 | 2 | TARGET | 103.16 | 5.9 | 6.27 | True |
| 464 | 2026-11-30 03:22:11 | 2 | 2 | TARGET | -143.2 | 6.17 | 6.19 | True |
| 481 | 2026-11-30 18:25:38 | 7 | 4 | SPIKE | -4183.46 | 4.93 | -27.82 | False |
| 514 | 2026-12-02 15:32:33 | 2 | 1 | SPIKE | -256.41 | 6.03 | 2.39 | False |
| 524 | 2026-12-03 09:06:40 | 2 | 2 | TARGET | -161.49 | 6 | 6.32 | True |

## Cycles with individual, missing or re-placed exits

Excluded above. `rules_alone_net` is what the candidate would have made with the original lots and no other intervention. Recorded P/L omits positions whose exit is missing.

Total recorded $228.12; rules alone $234.69.

| cycle | start | missing_exits | recorded_net | rules_alone_net | reason | recorded_hours | rules_alone_hours | worst_equity_drop |
|---|---|---|---|---|---|---|---|---|
| 534 | 2026-12-03 12:54:01 | 4 | 7.26 | 6.18 | TARGET | 1.6 | 0.1 | 3.08 |
| 527 | 2026-12-03 11:45:14 | 0 | 10.22 | 6.19 | TARGET | 0.1 | 0.1 | 2.51 |
| 543 | 2026-12-03 16:10:26 | 1 | 10.77 | 6.19 | TARGET | 0.3 | 0.3 | 13.11 |
| 507 | 2026-12-02 07:56:24 | 1 | 7.49 | 6.19 | TARGET | 0.5 | 0.5 | 15.8 |
| 546 | 2026-12-03 17:54:52 | 0 | 7.09 | 6.23 | TARGET | 7.1 | 0.2 | 4.3 |
| 508 | 2026-12-02 08:26:49 | 1 | 6.16 | 6.23 | TARGET | 1.6 | 1.6 | 20.44 |
| 485 | 2026-12-01 04:37:51 | 1 | 6.14 | 6.26 | TARGET | 1.1 | 1.1 | 26.42 |
| 538 | 2026-12-03 15:11:31 | 1 | 17.99 | 6.28 | TARGET | 0.3 | 0.1 | 5.43 |
| 449 | 2026-11-27 10:20:13 | 1 | 6.09 | 6.91 | TARGET | 4.5 | 4.9 | 21.27 |
| 516 | 2026-12-02 18:20:00 | 1 | 6.94 | 6.92 | TARGET | 2.3 | 3 | 16.73 |
| 480 | 2026-11-30 17:03:18 | 1 | 2.39 | 7.05 | TARGET | 1.4 | 6 | 39.35 |
| 484 | 2026-12-01 04:16:09 | 1 | 7.74 | 7.09 | TARGET | 0.4 | 0.5 | 12.53 |
| 545 | 2026-12-03 16:56:25 | 3 | 6.37 | 7.14 | TARGET | 1 | 1.7 | 46.59 |
| 510 | 2026-12-02 10:30:15 | 1 | 18.07 | 7.15 | TARGET | 4.3 | 4.8 | 26.29 |
| 530 | 2026-12-03 12:00:35 | 2 | 8.07 | 7.17 | TARGET | 0.3 | 0.9 | 32.38 |
| 539 | 2026-12-03 15:30:41 | 2 | 11.51 | 7.35 | TARGET | 0.3 | 0.7 | 41.6 |
| 544 | 2026-12-03 16:30:27 | 2 | 6.16 | 7.44 | TARGET | 0.4 | 0.7 | 35.02 |
| 502 | 2026-12-02 02:37:49 | 2 | 6.57 | 7.68 | TARGET | 2.6 | 4.8 | 87.01 |
| 501 | 2026-12-02 01:55:01 | 0 | 1.27 | 7.68 | TARGET | 0.7 | 1.4 | 60.48 |
| 492 | 2026-12-01 14:45:30 | 1 | 6.21 | 7.75 | TARGET | 0.7 | 0.9 | 13.65 |
| 468 | 2026-11-30 05:14:55 | 1 | 12 | 7.78 | TARGET | 2.3 | 2.3 | 22.7 |
| 487 | 2026-12-01 05:58:19 | 2 | -6.53 | 7.83 | TARGET | 4.7 | 7.4 | 131.54 |
| 475 | 2026-11-30 15:34:39 | 1 | 6.26 | 8.16 | TARGET | 0.6 | 1.4 | 64.08 |
| 526 | 2026-12-03 10:16:20 | 0 | 9.56 | 8.34 | TARGET | 1.5 | 1.5 | 16.06 |
| 280 | 2026-11-11 11:58:38 | 1 | 8.06 | 8.41 | TARGET | 3 | 3 | 19.4 |
| 309 | 2026-11-16 17:36:48 | 0 | 7.99 | 9.37 | TARGET | 2.5 | 2.5 | 12.95 |
| 320 | 2026-11-18 10:32:03 | 0 | 14.37 | 9.84 | TARGET | 9.3 | 4.4 | 85.58 |
| 471 | 2026-11-30 08:29:36 | 2 | 7.84 | 10.68 | TARGET | 5.6 | 5.6 | 45.18 |
| 517 | 2026-12-02 20:36:09 | 6 | 6.85 | 13.22 | TARGET | 9.4 | 15.4 | 1168.63 |
| 482 | 2026-12-01 02:10:18 | 4 | 1.21 | 13.98 | TARGET | 2 | 9.3 | 854.25 |

## Free run

The candidate runs unattended from the start of each window. The pause length after a spike is a placeholder, there are no individual exits, and margin calls are not modelled, so this shows risk and is not a forecast.

| measure | Nov 09 - Nov 19 | Nov 26 - Dec 04 |
|---|---|---|
| cycles recorded | 65 | 118 |
| cycles engine | 77 | 90 |
| net recorded | -553.47 | 355.55 |
| net engine | -373 | -23.81 |
| worst cycle recorded | -959.82 | -350.88 |
| worst cycle engine | -995.17 | -610.66 |
| spike closes engine | 9 | 4 |
| open P/L at end | -171.23 | -0.36 |
| worst cycle engine opened | 2026-11-17 12:06:49 | 2026-12-01 21:53:36 |
| equity reached zero | no | no |
| max equity drawdown engine % | 58.7 | 44.5 |
| max positions engine | 12 | 12 |
