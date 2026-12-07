SELECT d.BusinessDate,d.LocationId,MAX(t.location_name) AS location_name,t.RevenueCenterId,
 MAX(t.channel_name) AS channel_name,d.discount_scope,d.DiscountId,d.DiscountName,
 COUNT(*) AS applications,SUM(CASE WHEN d.Amount>0 THEN 1 ELSE 0 END) AS positive_applications,
 COUNT(DISTINCT CASE WHEN d.Amount>0 THEN d.CheckId END) AS positive_discount_tickets,
 SUM(d.Amount) AS recorded_amount,SUM(CASE WHEN t.reconciled THEN d.Amount ELSE 0 END) AS amount_on_reconciled_tickets
FROM silver_discounts d JOIN gold_ticket_metrics t USING(CheckId,LocationId,BusinessDate)
GROUP BY d.BusinessDate,d.LocationId,t.RevenueCenterId,d.discount_scope,d.DiscountId,d.DiscountName
