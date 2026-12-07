# Model selection and evaluation

## Prediction tasks

Occurrence estimates the probability that a completed ticket has any recorded discount. Magnitude estimates discount/gross conditional on a positive discount, within the supported ratio range up to one. Policy rules and high positive magnitude residuals generate review candidates. Occurrence is auxiliary context; it is not multiplied into a fraud probability.

The reference baseline is a frozen logistic occurrence model and fractional-regression magnitude model with 11 contextual variables. The selected pair is histogram gradient boosting for occurrence (200 iterations) and Random Forest for magnitude (140 trees).

## Search design

A census covered 119 original JSON files and 2,142,846 tickets. Model training/comparison used the same deterministic eligible sample of 103,495 tickets. There were 57 constructed candidate variables, of which 43 varied in the earliest training window and entered automatic selection.

Optuna TPE jointly selected feature-inclusion masks and model hyperparameters. Six families were tested for both tasks: logistic/fractional regression, Elastic Net, histogram boosting, Random Forest, Extra Trees and a tree-augmented naive Bayes network (TAN). Each family/task completed 25 configurations, for 300 completed configurations. Repeated feature masks with different hyperparameters are not distinct feature sets. This is a finite search, not exhaustive enumeration.

Each trial used two temporal development folds: training through May 31 and validating in June; training through June 30 and validating July 1–25. Magnitude selection minimized development RMSE; occurrence selection minimized log loss. Winners were fixed before evaluating the final period. Final fitting used data through June 30, with July 1–25 calibration. Final retrospective evaluation used July 26–August 20: 21,796 tickets, including 2,240 positive-discount tickets.

The final period had been explored in previous analyses and July served development and calibration purposes. This is not an untouched prospective holdout. New-period confirmation is required. Two completed configurations had convergence warnings; neither was selected. An earlier nonconvergent SAGA implementation was excluded from the 300 completed configurations and replaced by the documented SGD Elastic Net occurrence search.

## Results

Magnitude errors are percentage points of discount/gross, not currency units.

| Model | MAE | RMSE |
|---|---:|---:|
| Frozen baseline | 13.80 | 17.60 |
| Tuned fractional regression | 13.16 | 17.07 |
| Elastic Net | 13.57 | 17.45 |
| Histogram boosting | 13.11 | 17.24 |
| **Random Forest** | **12.78** | **16.97** |
| Extra Trees | 13.24 | 17.18 |
| TAN Bayesian network | 12.18 | 17.91 |

Random Forest reduced MAE by 7.43% and RMSE by 3.54% relative to the baseline. TAN had lower MAE but worse RMSE; it did not win the predeclared criterion that penalizes large errors. A day-bootstrap interval for Random Forest's mean squared error improvement was positive, [0.00146, 0.00291], in ratio-squared units. This is retrospective statistical evidence, not review-yield validation.

Boosting reduced occurrence log loss from 0.29960 to 0.27899 (6.88%) and Brier score from 0.08677 to 0.08105 (6.60%). These are probability-loss measures; they are not classification accuracy percentages or fraud precision.

## Variables and supporting experiments

The selected magnitude model has 33 variables and occurrence has 35; see `selected_model.json` and `feature_definitions.json` in the experiment directory. Fixed-hyperparameter magnitude ablations on development data had RMSE 17.68 pp with original inputs, 16.96 with all eligible inputs, 16.92 with automatic selection, 17.15 after removing tips, and 16.95 after removing voids. Tips contributed more than voids in this experiment. The small void improvement should not be presented as strong independent evidence.

Three seeded permutations on July development data identified gross amount, duration, tip/gross and category concentration as leading magnitude variables. Cash share, tip/gross, card share, dominant subcategory and duration led occurrence. Correlated predictors may share or mask importance; these are not causal effects.

Quantile P90/P95/P99 coverage was 86.74%/92.32%/96.74% on positive-discount evaluation tickets, indicating a calibration gap. Isolation Forest flagged 1,100 unusual contexts, of which 240 had discounts. These secondary diagnostics have different objectives and were not given 25 optimized trials per task or evaluated as labelled fraud detectors.

## Inference and publication

The selected portable JSON artifact is `models/selected/model.json`; the frozen baseline is `models/baseline/model.json`. The SHA256 model fingerprint covers the artifact except the fingerprint field itself. Pure-Python inference matched fitted-model predictions on 103,495 rows per task with maximum absolute differences below 3e-16. Real publication checks compared 125 original ticket payloads with remote scoring.

A threshold of approximately 0.32861 ratio points on positive magnitude residual was calibrated and frozen. Versioned model, policy and evidence identifiers support reproducibility. The top 50 selected statistical cases overlapped the baseline in 45 cases in the evaluation sample; overlap is not correctness.

No verified fraud labels or reviewer outcomes exist. Predictive-error improvement does not demonstrate improved fraud precision, financial recovery or business ROI. The recommended next evaluation is a fresh time period plus blinded business review of candidates and controls under a fixed review budget.
