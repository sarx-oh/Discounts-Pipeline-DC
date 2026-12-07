WITH lines AS (
 SELECT CheckId,LocationId,BusinessDate,SUM(CASE WHEN mismatch THEN 1 ELSE 0 END) AS mismatched_item_lines,
 SUM(CASE WHEN NOT assessable THEN 1 ELSE 0 END) AS unassessable_item_lines
 FROM silver_item_quality GROUP BY CheckId,LocationId,BusinessDate
)
SELECT t.CheckId,t.LocationId,t.BusinessDate,t.assessable,t.reconciled,t.account_status,t.reconciliation_error,
 t.discount_denominator_valid,COALESCE(t.positive_tip_records,0) AS positive_tip_records,
 COALESCE(t.negative_payment_records,0) AS negative_payment_records,
 COALESCE(l.mismatched_item_lines,0) AS mismatched_item_lines,
 COALESCE(l.unassessable_item_lines,0) AS unassessable_item_lines,
 (t.payment_count=0) AS missing_payments,(t.item_line_count=0) AS missing_items,
 (t.OpenTime IS NOT NULL AND t.open_local IS NULL) AS invalid_open_time,
 (t.CloseTime IS NOT NULL AND t.close_local IS NULL) AS invalid_close_time,
 COALESCE(t.close_local<t.open_local,false) AS close_before_open
FROM eda_tickets t LEFT JOIN lines l USING(CheckId,LocationId,BusinessDate)
