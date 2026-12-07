SELECT CheckId, LocationId, BusinessDate, EmployeeId,
 COUNT(*) AS discount_events, SUM(Amount) AS applied_discount_amount,
 MAX(CASE WHEN Amount > 0 THEN 1 ELSE 0 END) AS applied_positive_discount
FROM eda_input_discounts WHERE EmployeeId > 0 GROUP BY CheckId, LocationId, BusinessDate, EmployeeId
