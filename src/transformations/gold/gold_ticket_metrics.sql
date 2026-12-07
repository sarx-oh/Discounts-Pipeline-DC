SELECT t.*,q.mismatched_item_lines,q.unassessable_item_lines,q.missing_payments,q.missing_items,
 q.invalid_open_time,q.invalid_close_time,q.close_before_open,
 COALESCE(t.account_candidate>0 AND t.account_candidate<5,false) AS small_account,
 100.0*TRY_DIVIDE(t.tip_amount_interpreted,t.account_candidate+t.discount_total_raw) AS tip_pct_before_discount_proxy
FROM eda_tickets t JOIN silver_ticket_quality q USING(CheckId,LocationId,BusinessDate)
