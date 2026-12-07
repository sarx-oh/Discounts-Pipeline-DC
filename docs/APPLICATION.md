# Application and case workflow

## User experience

Overview shows estimated excess, an interactive amount/detected-ticket timeline and a compact location comparison. A contextual action opens the highest-estimated-excess location's groups. Review queue has a persistent Groups / All tickets selector. Period and location filters persist between modes; Groups adds signal and status filters, while All tickets adds search and status. Group drilldown stays within the same workspace. Opening a ticket shows its receipt, reasons, model evidence and case history. Charts summarize the full query population, not just the visible page.

Groups combine location and exclusive signal category within the selected period. They prioritize unresolved cases and estimated excess. Opening a group does not approve or close its tickets. All tickets also retains tracked cases whose current evidence is no longer flagged. See [investigation definitions](INVESTIGATIONS.md).

The interface has three case states:

| State | Meaning | Available progression |
|---|---|---|
| Pending | Awaiting review or returned for another review | Follow up or close with evidence |
| Follow-up | Further information or additional review is needed | Set reason/date, then resume or close |
| Closed | Review recorded with a supported justification | Reopen when reconsideration is needed |

Each action includes a note, authenticated actor, timestamp and evidence/publication context. Follow-up requires a reason and valid date; closure requires a supported justification. There is no email notification, external escalation integration or employee sanction workflow. Previous legacy status names are normalized without deleting history. New evidence can reopen a previously closed case.

## Backend and storage

`deploy/databricks_app/app.py` serves the frontend and API using Flask/Gunicorn. `src/review_app/real_store.py` reads the published pipeline through a SQL warehouse. It uses SQL aggregates and pagination instead of loading the full source into browser memory. Receipt details are fetched only when opening a case. Aggregate caches are keyed by publication, period/location filters and workflow version; publication consistency guards still apply.

The real workflow table uses one row per ticket with an append-only logical event history and a monotonic version. Serializable conditional writes detect concurrent changes; clients must reload after a conflict. UUIDs and fingerprints make retries idempotent. The history limit is 2 MB per ticket, not across the whole queue. The local demo uses SQLite and is separate from the remote history.

## Identity and permissions

Databricks Apps supplies authenticated user headers. The backend ignores a reviewer name submitted by the browser and uses the trusted proxy identity. Trust these headers only behind the Databricks Apps proxy. Workflow POST requests validate exact application origin and a session token. No OAuth token is embedded in source or frontend code.

The app service principal needs CAN_USE on its SQL warehouse, CAN_VIEW on its pipeline, USE CATALOG/SCHEMA plus SELECT on the published serving view and event/score tables, and SELECT/MODIFY on its workflow table. It does not need write access to the original source pipeline. A separate QA workflow table is used for technical integration tests. Current reviewers share the authorized population; per-location reviewer authorization is not implemented.

## Configuration

Set `DATABRICKS_WAREHOUSE_ID`, `PIPELINE_ID`, `SOURCE_SCHEMA`, `WORKFLOW_TABLE`, `APP_ORIGIN` and `REAL_DATA=true` in the deployment configuration. The warehouse may be supplied as an Apps resource using `valueFrom`. Set an HTTPS origin matching the deployed app exactly. Create and permission the workflow table before enabling writes.

The workflow table schema is `ticket_key STRING, version BIGINT, events STRING, case_id STRING, status STRING, due STRING`. Use Delta with Serializable isolation, row tracking and deletion vectors as supported by the workspace. Preserve existing workflow records when updating an app; do not replace the table with QA fixtures.

Package with `tools/package_databricks_app.py`. The build produces an allowlisted directory and manifest. Upload only this directory to the configured Workspace source path and deploy an Apps snapshot. A successful process health check is insufficient: validate authenticated `/api/data`, `/api/case`, pagination, filters and workflow persistence separately.

## Acceptance and limits

Recorded HTTPS checks passed for real data, receipts, pagination and rejection of an invalid-origin POST. Workflow transitions, idempotency, concurrency and history passed in isolated remote QA, including HTTP-handler integration. No technical decisions were written into the production history. Visual browser validation is not included in the verified scope.

During an incomplete/failed pipeline publication, the app rejects requests to avoid mixed-version results. There is no multi-user load benchmark. The app and SQL warehouse consume compute; stopping the app does not erase Delta history. No financial-loss or fraud accuracy claim is implied by successful operation.
