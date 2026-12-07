# CheckMate by DataChicks

A decision-support application for prioritizing restaurant tickets with discounts that warrant review. The intended user is a discount-review analyst with limited time. The product combines policy-rule candidates with a comparison between the recorded discount and an estimated discount for a similar ticket, then presents a review queue with evidence and persistent case history.

A candidate is a request for review, not a confirmed policy violation or fraud finding. Estimated excess discount is not verified financial loss.

## What the product does

1. Reads immutable events containing complete ticket revisions.
2. Validates and prepares ticket headers, sold items, payments, taxes, discounts and voids.
3. Estimates discount occurrence with histogram gradient boosting and positive discount magnitude with Random Forest.
4. Combines the statistical signal with policy rules without duplicating a ticket in the queue.
5. Highlights locations and recurring signals, groups candidates for investigation, and serves receipts and persistent case history through Databricks Apps.

## Verified scope

The historical source contains 2,142,846 tickets from April 28 to August 20, 2026. The deployed publication contains 2,062,973 model-estimated tickets and 10,603 candidates; nine candidates have no monetary estimate. Model selection used a deterministic sample of 103,495 eligible tickets. Full-population processing and sample-based model evaluation are different claims.

In the recorded retrospective evaluation, magnitude MAE decreased from 13.80 to 12.78 percentage points and RMSE from 17.60 to 16.97. Occurrence log loss decreased from 0.29960 to 0.27899. See [model evaluation](docs/MODELS.md) for the selection procedure and limitations.

The real incremental replay added one event and one score for one unchanged-content revision. A run with no new inputs preserved counts and selected NO_OP for 20 materialized views. The HTTPS application API and isolated workflow integration passed acceptance checks. There is no live POS connector, continuous schedule, multi-user load benchmark or business-labelled fraud evaluation.

The current app organizes 10,603 detected tickets into 354 location/signal groups. Overview compares estimated excess, detected-ticket share and weekly recurrence; selecting a location opens its groups. Grouping prioritizes navigation and does not automatically resolve cases. See [investigation groups](docs/INVESTIGATIONS.md).

## Documentation

- [Setup and local execution](docs/SETUP.md)
- [Architecture, repository layout and tables](docs/ARCHITECTURE.md)
- [Data contract and variable catalogue](docs/DATA.md)
- [Model selection, metrics and limitations](docs/MODELS.md)
- [Pipeline operation and recovery](docs/OPERATIONS.md)
- [Application setup and review workflow](docs/APPLICATION.md)
- [Validation and reproducibility](docs/VALIDATION.md)
- [Investigation groups and location insights](docs/INVESTIGATIONS.md)

## Repository structure

```text
resources/
  jobs/incremental_job.json
  pipelines/lakeflow_pipeline.json
src/
  transformations/
    bronze/                    Original ingestion notebook
    silver/                    Silver notebooks and named SQL transformations
    gold/                      Gold notebook and named SQL transformations
  declarative/                 Local compatibility entry point
  scoring/                     Feature calculation and portable inference
  review_app/                  API, investigation groups, publication checks and case history
ui/review-hub/                  Frontend and synthetic local demo
deploy/databricks_app/         Databricks Apps entry point
models/                        Versioned selected and baseline inference artifacts
experiments/                    Model-selection implementation and aggregate results
configs/                       Data and policy configuration
tests/                         Synthetic unit and contract tests
tools/                         Local build, verification and execution utilities
docs/                          Technical documentation
evidence/final/                Aggregate acceptance evidence
```

The table names belong to this restaurant dataset; orders/customers in the supplied template are examples. Resource definitions use the JSON API format of the verified deployment; table logic is under `src/transformations/silver/` and `gold/`. An explicit assembly manifest combines the layer fragments and SQL files into the self-contained deployment file. The generated file matches the exported deployed source byte for byte; publishing this repository does not change an existing job.

## Quick start

Use Python 3.13 and Node.js for JavaScript tests:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-analysis.txt -r deploy/databricks_app/requirements.txt
.venv/bin/python tools/verify_final_release.py
.venv/bin/python tools/restore_release_models.py
.venv/bin/python tools/verify_pipeline_equivalence.py
.venv/bin/python -m unittest discover -s tests
npm --prefix ui/review-hub ci
npm --prefix ui/review-hub test
.venv/bin/python tools/serve_review_hub.py --port 4173
```

Open `http://127.0.0.1:4173` for the synthetic demo. Its records are not real business cases. No Databricks credentials are needed for these local steps. Authorized raw data and workspace resources are required for retraining or real-data deployment; they are not included in this source release.
