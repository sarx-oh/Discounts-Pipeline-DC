# Validation and reproducibility

## Local verification

The source release includes synthetic tests for data contracts, event ordering, scoring, query extraction and layer assembly, model serialization, workflow state transitions, concurrency and HTTP boundaries. Run Python and JavaScript tests from the README. Build the self-contained pipeline and application packages from the extracted archive, not only from a working checkout. Verify SHA256 before changing files. Changes invalidate the original manifest by design.

The recorded development suite passed 138 Python and 9 JavaScript tests. Packaging checks separately record the result for the delivered archive. Tests do not use real receipts as fixtures or generate business decisions.

## Evidence map

| Evidence file under evidence/final | What it establishes |
|---|---|
| pipeline_equivalence.json | Live read-only source export and SHA256 match to layer-generated deployment file |
| publication_validation.json | Counts, unique keys, model version, 125 raw-ticket parity checks, paging/filter/receipt checks, original-source isolation |
| real_replay_validation.json | One identical-content real revision adds one event and one score |
| real_noop_validation.json | Unchanged counts and 20 NO_OP view plans without new inputs |
| workflow_validation.json | Isolated remote QA transitions, conflict detection, retries and history |
| http_workflow_validation.json | HTTP-handler integration with real SQL and injected test identity; not an SSO test |
| app_live_validation.json | Authenticated deployed HTTPS reads, receipts, pagination and invalid-origin rejection |
| investigations_acceptance.json | Recorded group counts, reconciliation and authenticated group/drilldown acceptance; aggregate-only summary |
| decimal_validation.json | Full-source exactness checks for the decimal conversions used in incremental aggregates |
| compact_v2_validation.json | Compressed model bundle and prediction equivalence |

Full remote event logs and per-ticket values are excluded. Aggregate evidence may describe historical resource IDs; it does not guarantee those resources remain available. No remote resource is modified by local packaging.

## Model evidence

`experiments/model_selection_20261206/` contains aggregate evaluation, selected-variable lists, ablations, permutation importance, search coverage and controlled behavior results. Complete training uses private input data not distributed here. The historical reproduction manifest identifies training artifacts; the release SHA256 identifies these packaged files. Formula documentation is English; source-field names and observed category labels preserve the original data contract.

Controlled selected-model checks used 30 synthetic contexts at five discount levels, plus idempotency and missing-data cases. They demonstrate expected behavior, not precision or recall of fraud. No case has been labelled a confirmed business violation by these technical tests.

## Limits

The final evaluation period was previously explored; prospective generalization is unverified. The source currency is unidentified. Review usefulness, financial savings, live-feed latency, multi-reviewer capacity and visual browser acceptance remain outside the proved scope. JSON settings retain the observed deployed behavior; destination names and paths are parameters. A new environment still requires authorized data and permissions. The generated Python source has an exact byte-level match to the captured deployed file, verified with `tools/verify_pipeline_equivalence.py`.
