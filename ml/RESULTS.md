# Prediction model: results

Written by `python -m ml` from the full generated dataset. A statistical model of the generator's own data: **it learns the generator, not medicine**, and says nothing about real patients.

## Data

| | Starts | Events (K⁺ ≥ 5.5 in 30 days) |
| --- | ---: | ---: |
| Training (70%, by patient) | 2128 | 124 |
| Test (30%) | 936 | 51 |
| Left out: potassium not measured | 1187 | |

## Test set: model against the rule baseline

| | AUROC | Brier score |
| --- | ---: | ---: |
| Logistic regression | 0.7227 | 0.0465 |
| Rule score (baseline) | 0.6748 | 0.0491 |

AUROC: how well the scores rank starts with an event above those without (0.5 is chance). Brier score: the mean squared error of the probabilities (lower is better). Calibration: [calibration.png](calibration.png).

## Check against the truth (planted value within the 99% interval)

| Feature | Planted OR | Fitted OR | Interval | Sign right | Within |
| --- | ---: | ---: | --- | --- | --- |
| egfr_per_10_below_60 | 1.3499 | 1.4257 | 1.1137–1.8252 | yes | yes |
| potassium_per_mmol_above_4_5 | 3.3201 | 3.2012 | 1.6025–6.3948 | yes | yes |
| diabetes | 1.6487 | 2.1917 | 1.2354–3.8882 | yes | yes |
| age_per_10_years_above_60 | 1.284 | 1.3124 | 1.0073–1.71 | yes | yes |
| combination | 2.7183 | 2.3963 | 0.9752–5.8885 | yes | yes |
| loop_or_thiazide | 0.4966 | 0.458 | 0.2334–0.8985 | yes | yes |
| egfr_missing | 1.0 | 0.7558 | 0.2662–2.1462 | yes | yes |
| potassium_missing | 1.0 | 1.1015 | 0.395–3.0719 | yes | yes |
| heart_failure | 1.0 | 1.1795 | 0.4857–2.8643 | yes | yes |
| ckd | 1.0 | 0.7625 | 0.335–1.7351 | yes | yes |
| female | 1.0 | 1.2801 | 0.7606–2.1546 | yes | yes |
