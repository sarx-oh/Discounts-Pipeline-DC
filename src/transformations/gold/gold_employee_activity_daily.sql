SELECT BusinessDate,LocationId,MAX(location_name) AS location_name,RevenueCenterId,MAX(channel_name) AS channel_name,EmployeeId,
 COUNT(*) AS associated_tickets,SUM(item_role) AS tickets_item_role,SUM(payment_role) AS tickets_payment_role,
 SUM(discount_role) AS tickets_discount_role,SUM(void_role) AS tickets_void_role,
 SUM(applied_positive_discount) AS tickets_with_own_positive_discount,
 SUM(CASE WHEN payment_role=1 THEN applied_positive_discount ELSE 0 END) AS payment_role_tickets_with_own_discount,
 SUM(own_discount_events) AS own_discount_events,SUM(own_recorded_discount_amount) AS own_recorded_discount_amount
FROM gold_employee_ticket_activity GROUP BY BusinessDate,LocationId,RevenueCenterId,EmployeeId
