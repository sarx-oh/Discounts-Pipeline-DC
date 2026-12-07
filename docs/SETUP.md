# Setup and execution

## Local environment

Start from the repository root, the directory containing README.md. Create a Python 3.13 virtual environment and install `requirements-analysis.txt` and `deploy/databricks_app/requirements.txt`. Node.js 22 or later is required for the DOM test dependency. Scientific dependencies are pinned to the recorded analysis environment. The model inference implementation itself uses the standard library; full tests also exercise scientific estimators and the Flask backend.

Run `python tools/verify_final_release.py` before changing files. It checks the packaged manifest, model fingerprints, source syntax and excluded artifact patterns. Run `python tools/restore_release_models.py` to copy the selected and baseline JSON artifacts from `models/` into ignored `runtime/` paths. It refuses to overwrite a different model.

Run `python -m unittest discover -s tests` and `npm --prefix ui/review-hub ci` followed by `npm --prefix ui/review-hub test`. Start the local synthetic application with `python tools/serve_review_hub.py --port 4173`. The demo stores history in `runtime/ui_demo/workflow.sqlite`; it does not write production decisions. Stop the terminal process to stop the server.

## Build deployment artifacts locally

```sh
python tools/bundle_ldp.py --model runtime/selected_model_20261206/model.json --inline-parameters --refresh-policy incremental_strict --quality-refresh-policy incremental_strict --materialize-ticket-features
python tools/package_databricks_app.py
```

The pipeline build writes `runtime/deploy_optimized/pipeline.py`. SQL files in `src/transformations/` are the single active query source. The manifest stores only their names, kinds, paths and order. The app build writes `runtime/databricks_app_bundle/`; only the allowed application files are staged. These commands do not upload files or start compute.

## Databricks prerequisites

You need an authorized workspace, Unity Catalog catalog and isolated schema, a volume for immutable events, a SQL warehouse, Lakeflow serverless capability and permission to create an app/service principal. Reference source tables must have the documented ticket schema and catalogs. OAuth authentication is configured separately with your own workspace host and profile. Never store tokens in the repository.

The original notebooks support the established source environment; this is not an empty-workspace installer for an arbitrary POS schema. Adapt and validate the source contract before loading unrelated data. Source catalog tables are read-only inputs to the parallel pipeline.

## JSON pipeline configuration

`resources/pipelines/lakeflow_pipeline.json` uses the same API configuration shape and behavioral options as the observed deployed pipeline. Replace the explicit placeholders with your authorized catalog, new isolated schema, read-only source schema, immutable event volume path and uploaded pipeline file path. No YAML conversion or bundle deployment is required. `build_options.json` records the exact source-build flags.

The original deployment was created/configured through the Databricks pipeline API and run with triggered updates. No new daily job was used. `resources/jobs/incremental_job.json` is the preserved reference batch job, not a replacement scheduler for the review pipeline. There is no enabled schedule in this release.

Upload the generated file to your chosen Workspace path and prepare a configured JSON copy outside source control. Typical CLI operations are:

```sh
databricks workspace import /Users/YOUR_USER/review/pipeline.py --format RAW --file runtime/deploy_optimized/pipeline.py --overwrite --profile YOUR_PROFILE
databricks pipelines create --json @runtime/configured_pipeline.json --profile YOUR_PROFILE
databricks pipelines start-update YOUR_NEW_PIPELINE_ID --profile YOUR_PROFILE
```

These commands write remote resources and consume compute; they are not part of local checks. Never use the original source schema as the destination. For an existing deployment, compare settings first and apply updates deliberately rather than creating duplicate resources. `tools/verify_pipeline_equivalence.py` locally verifies the generated source against the hash captured from the existing remote file; it does not claim an arbitrary new environment has the required data or permissions.

For the app, configure `deploy/databricks_app/app.yaml` with the actual new pipeline ID, schema, workflow table, warehouse resource and application origin, then package/upload the staged directory and deploy it as an Apps snapshot. See APPLICATION.md for permissions and serving checks.

## Retraining inputs

Raw JSON, receipts, private feature tables and individual predictions are excluded. To reproduce sample construction, provide an authorized data root through `APPLEBEES_PROJECT_ROOT` containing `DB/` and the recorded deterministic sample inputs under `output/discount_deep_20261027/`. The historical input hashes are in the aggregate audit and reproduction manifest. The source release cannot reproduce private input files from hashes alone.

The optimization scripts write private intermediate files alongside their results; keep these ignored. Follow the temporal protocol in MODELS.md. Replacing the packaged model requires a new fingerprint, validation and controlled publication; it is not a UI-only change.
