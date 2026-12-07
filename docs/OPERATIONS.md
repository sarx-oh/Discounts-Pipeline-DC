# Pipeline operation and recovery

## Normal update

Create immutable event files for new or corrected complete tickets in the configured volume. Use a monotonically increasing revision per ticket identity. Start a triggered pipeline update after validating the event files. Monitor update state and expectations. A completed publication is required before the app serves the new results.

The original source pipeline remains an independent read-only boundary. The new pipeline operates in a separate schema with its own volume, scoring tables and serving view. Never point the new schema variable at the original source schema.

## Incremental behavior

Auto Loader discovers new immutable event files. Ordered CDC maintains the current ticket revision. Silver and Gold propagate changes through incremental maintenance; scoring appends results for new events. Replaying a new event with unchanged business content still adds one event and one score while retaining equivalent current evidence. Repeating a run with no new files leaves counts unchanged.

The recorded real-data acceptance tests proved one unchanged-content revision and a no-input repeat. Controlled synthetic tests also exercised new tickets, changed content, stale revisions and failure recovery. These tests do not quantify peak ingestion throughput or cost savings. A historical full load demonstrates population processing, not a live POS integration.

## Failures and recovery

Invalid identity, payload hash or required numeric conversions should fail validation rather than produce silent corrupt rows. Inspect the pipeline event log and expectation results. Correct the source data in a new immutable event with an appropriate revision; do not overwrite an ingested file. Do not treat a failed update as a valid serving publication.

Schema/type changes can require a one-time materialized-view refresh, including dependent quality views. This occurred during initialization of the accepted pipeline. Such migration resets are distinct from normal incremental operation. Investigate dependency state before refreshing, and never reset source/score history merely to remove an error.

A model change requires a new model fingerprint and explicit rescoring strategy. Updating a JSON artifact alone does not recompute old events. Build and validate in an isolated schema, compare candidate counts and parity, and switch consumers only to a coherent completed publication. Preserve previous model and workflow evidence for auditability.

## Operational checks

Check latest update state, duplicate current keys, source/current/score counts, candidate classifications, missing estimates, model version and key monetary totals. Confirm policy and model versions together. Compare a deterministic sample of original tickets with local inference. Check original source/job settings when validating isolation.

No daily job or enabled schedule is shipped for the real review pipeline. No continuous ingestion schedule or automatic shutdown is asserted. Production rollout requires ownership of monitoring, failure response, retention, access segmentation, capacity testing and business review criteria.
