SELECT a.*,t.RevenueCenterId,t.channel_name,t.location_name,e.Deleted AS deleted_record,
 (e.Id IS NULL) AS unknown_employee,
 COALESCE(d.applied_positive_discount,0) AS applied_positive_discount,
 COALESCE(d.discount_events,0) AS own_discount_events,
 COALESCE(d.applied_discount_amount,0) AS own_recorded_discount_amount
FROM eda_employee_ticket a JOIN gold_ticket_metrics t USING(CheckId,LocationId,BusinessDate)
LEFT JOIN eda_employee_discounts d USING(CheckId,LocationId,BusinessDate,EmployeeId)
LEFT JOIN silver_dim_employees e ON a.EmployeeId=e.Id
