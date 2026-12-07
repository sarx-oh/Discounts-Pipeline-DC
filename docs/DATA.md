# Data contract and feature catalogue

## Ticket identity and events

A ticket is identified by source Id, LocationId and BusinessDate. A revision is a nonnegative ordered integer for that identity. Event files contain `event_id`, `ticket_key`, `revision`, `payload_sha256` and `ticket_json`. The key must match the payload identity. The payload hash must match the JSON string. Use immutable filenames; do not overwrite previously ingested files. Corrections carry the complete ticket payload, not partial child arrays.

Nested source arrays describe sold items, payments, taxes, voids (cancelled entries), ticket discounts and item discounts. Reference catalogs describe locations, items, employees and revenue centers. BusinessDate and timestamps are interpreted from recorded source values, not assumed UTC POS timestamps.

## Input quality

Checks cover missing identity, inconsistent event identity, malformed payload, monetary conversion, source-date consistency, array amounts and reference integrity. Not every quality exception means a policy violation. Missing or unsupported model inputs produce an explicit ineligible/unsupported result instead of a fabricated monetary estimate. There are 79,873 historical tickets without a model estimate in the accepted publication.

## Variables

`experiments/model_selection_20261206/feature_definitions.json` defines all 57 constructed variables in English. `variable_catalogue.json` covers all 96 observed field paths, their completeness and disposition. The catalogue is metadata and aggregate counts; it contains no individual receipt samples.

Groups include ticket size, item/category composition, order duration, time of day, payment composition, tips and voids. Tip ratios use recorded gratuity normalized by gross amount; gratuity signs are interpreted according to the audited source convention. Void amount/gross and void units/sold units are ratios to the completed sale, not percentages of all attempted sales; they may exceed one. Missing/invalid denominators remain missing.

TrafficCount and distinct Seat counts are retained as recorded fields; they are not asserted to equal verified guest counts. Distinct POS-source counts describe recording context. Employee/customer identities and demographic snapshots are excluded as model predictors. Discount amounts and algebraic derivatives of the response are not predictors. Payment amounts are used as family shares, not net-total shortcuts. These features are available after ticket completion, so this is retrospective review support.

The selected model uses 33 magnitude variables and 35 occurrence variables. The exact lists and model fingerprint are in `selected_model.json`. Selection does not prove causality or that every included feature adds a material independent contribution. Correlated fields can substitute for one another.

## Money and policy interpretation

Magnitude predicts the conditional discount ratio. A positive observed-minus-expected residual, converted using gross amount, is an estimated excess. The historical aggregate of 190,851.98 is in unidentified source currency units; do not relabel it as confirmed loss or recovered money. Nine flagged tickets lack a monetary estimate.

Policy-rule candidates require confirmation of business mappings and scope. Statistical occurrence is the probability of any recorded discount, not the probability of fraud. Review outcomes must be based on evidence and applicable business policy.
