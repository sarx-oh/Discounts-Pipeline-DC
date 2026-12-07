WITH operations AS (
 SELECT CheckId, LocationId, BusinessDate, EmployeeId, 1 AS item_role, 0 AS payment_role, 0 AS discount_role, 0 AS void_role FROM eda_input_items
 UNION ALL SELECT CheckId, LocationId, BusinessDate, EmployeeId, 0, 1, 0, 0 FROM eda_input_payments
 UNION ALL SELECT CheckId, LocationId, BusinessDate, EmployeeId, 0, 0, 1, 0 FROM eda_input_discounts
 UNION ALL SELECT CheckId, LocationId, BusinessDate, EmployeeId, 0, 0, 0, 1 FROM eda_input_voids
)
SELECT CheckId, LocationId, BusinessDate, EmployeeId,
 MAX(item_role) AS item_role, MAX(payment_role) AS payment_role, MAX(discount_role) AS discount_role, MAX(void_role) AS void_role
FROM operations WHERE EmployeeId > 0 GROUP BY CheckId, LocationId, BusinessDate, EmployeeId
