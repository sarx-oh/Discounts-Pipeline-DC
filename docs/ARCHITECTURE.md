# Architecture and table responsibilities

## Data path

```text
Complete ticket revision → immutable event file → ticket_events
    → parsed_ticket_events → bronze_checks (latest revision via CDC)
    → Silver headers, child records, dimensions and quality checks
    → Gold ticket metrics and business aggregates
Event + frozen model + policy → ticket_score_events → current candidates
    → gold_review_tickets → application SQL aggregates / paginated queue
Authenticated review action → per-ticket workflow history in a separate Delta table
```

CDC means change data capture: each ticket identity has an ordered revision, so a newer complete revision replaces its current representation. Child arrays belong to that revision. Omitting a child in a newer complete revision removes it from the current representation; an absent ticket is not a deletion event. Previous event/score evidence remains available.

## Required repository layout

`resources/jobs/` contains the reference batch-job JSON and documents triggered orchestration. `resources/pipelines/` contains the verified-shape Lakeflow pipeline JSON. `src/transformations/silver/` and `gold/` contain actual table SELECT logic and the original source notebooks. Python fragments in the Bronze, Silver, shared, quality and scoring folders implement event ingestion, CDC, expectations, fixed precision, model scoring and table registration; the Gold folder holds the serving projection and business SQL.

SQL is stored once as one file per named query in its layer. `src/transformations/manifest.json` defines Python fragment order and SQL names, kinds and paths; it contains no duplicate SQL text. `tools/pipeline_sources.py` reads these sources, and `tools/bundle_ldp.py` injects model/policy inference and builds the single deployable file. Python fragments share the assembled namespace and are not independent executable scripts.

Assembly order: shared registration/settings → Bronze event ingestion and ordered CDC → Silver preparation/quality → registered SQL views and Gold aggregates → optional equivalence gate → streaming scoring/current candidates → Gold review-serving projection. This preserves the exact original declaration order and dependencies.

The notebooks are retained as reference implementations for the original batch workflow and query equivalence tests. They are not active sources for the new pipeline build. Edit the layered files for future changes; update reference comparisons deliberately when changing behavior. `src/declarative/pipeline.py` is only a local compatibility runner; the upload artifact is generated, never a second manually maintained source.

The real pipeline is triggered through pipeline updates. No new orchestration job or schedule is introduced by this reorganization. The original batch job remains separate. The current reconstructed deployment source is byte-for-byte identical to the exported remote file; see `evidence/final/pipeline_equivalence.json`.

## Main tables

| Layer/table | Grain and purpose |
|---|---|
| ticket_events | One immutable input event, including full ticket JSON and integrity hash |
| bronze_checks | One latest revision per ticket identity |
| silver_checks | One prepared ticket header |
| silver_items_sold | Ticket plus item array position |
| silver_payments | Ticket plus payment array position |
| silver_taxes | Ticket plus tax array position |
| silver_voids | Ticket plus void array position |
| silver_discounts | Ticket/item scope plus discount position |
| silver_dim_* | Source reference records for locations, items, employees and channels |
| silver_*_quality | Quality exceptions and integrity checks |
| gold_ticket_metrics | One ticket with reconciled measures and quality indicators |
| gold_daily_location_channel | Business date, location and channel aggregates |
| gold_discount_type_daily | Discount-type/scope aggregates |
| gold_employee_ticket_activity | Recorded employee participation per ticket; not culpability |
| gold_employee_activity_daily | Daily participation aggregates; not employee fraud labels |
| ticket_score_events | Immutable model/policy result associated with an event |
| ticket_candidates_current | Current evidence per ticket |
| gold_review_tickets | Materialized serving view, flattened columns plus detailed candidate JSON |
| workflow table | One row per ticket containing versioned review-event history |

Monetary child arrays are aggregated separately before joins to avoid multiplying amounts. Fixed decimal precision enables incremental sums without silently changing the original values; source conversion checks are part of acceptance evidence. Schema/type changes may require a one-time materialized-view refresh. Ordinary incremental runs should not use full refresh.

The serving view is a managed materialized view, not a Delta table supporting arbitrary DESCRIBE HISTORY/time travel. The app pins event/score versions and checks the completed pipeline publication before and after reading the serving view. During an incomplete or failed publication it rejects reads/actions rather than mixing generations.
