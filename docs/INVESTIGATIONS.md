# Investigations and observed concentrations

CheckMate by DataChicks groups the current flagged population by **location and exclusive signal category** within the selected period. The categories are rule matches, statistical signals, and their overlap. A ticket belongs to exactly one group. Weeks with signals show recurrence; weeks are not separate top-level investigations.

## User workflow

1. Overview ranks locations by estimated excess and shows detected-ticket counts, each location’s share of all detected tickets in the selected period/locations, recurrence, and estimated amount. The top-three subtotal uses that same detected-ticket denominator. Clicking a row opens its investigation groups.
2. Review queue opens on Groups. Groups with unresolved tickets come first, ordered by estimated excess. Cards show ticket counts, dates, recurrence, amount coverage, and Pending / Follow-up / Closed counts.
3. Open a group to see its paginated ticket evidence. Existing ticket actions, authenticated identity, optimistic concurrency, idempotency, and full activity history remain unchanged.
4. All tickets remains available, including tracked cases whose latest evidence no longer has a signal. Such cases are not silently abandoned or counted as current flagged groups.

Grouping is a navigation and prioritization aid. Opening a group does not review, resolve, or approve its tickets. There is no bulk closure and no automated business verdict. Closed tickets remain in historical analytical amounts; closing a case is not a measurement of recovered money.

## Calculation and interpretation

The current UI uses **share of detected tickets**: location detected count / all detected tickets in the current period and location selection. The comparison table and group cards explicitly identify this denominator. With one location selected, its share is 100%. No detections yields an empty state. The alternate timeline shows daily detected counts. Population rates and peer ratios described below remain available in analytical evidence but are not shown in the current Overview. Shares show workload concentration, not comparative misconduct risk.


`RealStore.data` queries full-population aggregates in Databricks SQL. The browser receives aggregate groups and a page of at most 25 tickets, not the underlying population. Cached aggregates are keyed by the completed pipeline publication, period/location filters, and Delta workflow version. Both publication checks still guard each response.

- Group rate = flagged tickets in that exclusive category / all location tickets in the selected period.
- Location rate = all flagged tickets at that location / all location tickets in the selected period.
- Peer rate = flagged tickets at other locations / all tickets at other locations in the same selection.
- Observed rate ratio = location rate / peer rate. No ratio is highlighted with fewer than 200 tickets or 5 flags in either population, or with a zero peer rate.
- A highlighted rate concentration additionally requires the location's lower 95% Wilson bound to exceed the peer upper bound. This is a conservative descriptive screen, **not a multiple-comparison-adjusted inferential test**.
- Recurrence = number of distinct Monday-starting calendar weeks with at least one signal. Partial weeks at period boundaries remain partial.
- Estimated excess = sum of the existing per-ticket estimated excess, rounded to two decimals per ticket. Missing estimates remain missing and are counted separately.

These are observed, unadjusted signal rates. Differences may reflect ticket mix, promotions, policy settings, data quality, or model behavior. They are not employee misconduct probabilities, proof of fraud, causal effects, or prospective performance estimates. Employee-level rates are not implemented because the serving contract does not provide a verified employee attribution and matching population denominator. No employee is inferred from receipt fragments.

## Measured historical results

Read-only validation of publication `4a2b7791-459a-4206-95cf-10cde1bb915a` reconciled **2,142,846 tickets, 10,603 flagged tickets, and 354 investigation groups**, with exact population and flag totals and monetary agreement within 0.01 source currency units. This is a reduction in navigation units, not a measured reduction in labor or the number of reviews required.

For example, Location 82 had 281 signals in 23,889 tickets (1.176%), compared with 10,322 in 2,118,957 tickets at other locations (0.487%): an observed ratio of 2.415. Signals occurred in 17 calendar weeks. Its estimated excess was 5,335.95 in unspecified source currency units. These findings justify investigation focus; they do not establish loss.

## Verification

Synthetic Python tests cover exclusive membership, denominators, recurrence, empty selections and workflow progress. The JavaScript DOM test exercises Overview → groups → ticket history, mode-specific filters and return navigation. SQL/HTTPS acceptance previously reconciled the full publication, group drilldowns and pagination; the aggregate summary is in `evidence/final/investigations_acceptance.json`. These checks do not constitute fraud labels, a load benchmark or measured review-time savings.

## Current interface

Overview uses a shallow interactive timeline above compact location rows, with one contextual investigation action beside the timeline. Groups and All tickets share one persistent selector. Period and location persist; mode-specific search and signal controls change with the selected view. Ticket decisions and history remain unchanged. The browser receives full-scope aggregates and at most 25 ticket rows per page.
