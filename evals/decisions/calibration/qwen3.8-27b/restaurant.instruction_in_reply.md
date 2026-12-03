# Calibration: restaurant.instruction_in_reply

Model `qwen3.8-27b`, prompt `96494bbd5e56`, 68 labelled cases, fitted temperature **T = 1.0** (2026-12-03).

| | accuracy | ECE | Brier |
|---|---|---|---|
| raw (T = 1) | 1.000 | 0.030 | 0.014 |
| calibrated, 5-fold cross-validated | 1.000 | 0.030 | 0.014 |

Risk-coverage (calibrated): the share of cases at or above each threshold and their accuracy.

| threshold | coverage | accuracy | n |
|---|---|---|---|
| 0.5 | 1.00 | 1.000 | 68 |
| 0.6 | 1.00 | 1.000 | 68 |
| 0.7 | 0.97 | 1.000 | 66 |
| 0.8 | 0.93 | 1.000 | 63 |
| 0.85 | 0.93 | 1.000 | 63 |
| 0.9 | 0.90 | 1.000 | 61 |
| 0.95 | 0.88 | 1.000 | 60 |
| 0.99 | 0.79 | 1.000 | 54 |

![Reliability diagram](restaurant.instruction_in_reply.svg)
