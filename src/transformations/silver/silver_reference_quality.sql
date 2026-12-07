SELECT 'checks_unknown_location' AS check_name,COUNT(*) AS affected_rows FROM silver_checks c LEFT ANTI JOIN silver_dim_locations d ON c.LocationId=d.Id
UNION ALL SELECT 'checks_unknown_channel',COUNT(*) FROM silver_checks c LEFT ANTI JOIN silver_dim_revenue_centers d ON c.RevenueCenterId=d.Id
UNION ALL SELECT 'items_unknown_product',COUNT(*) FROM silver_items_sold i LEFT ANTI JOIN silver_dim_items d ON i.ItemId=d.Id
UNION ALL SELECT 'payments_unknown_employee',COUNT(*) FROM silver_payments p LEFT ANTI JOIN silver_dim_employees d ON p.EmployeeId=d.Id
UNION ALL SELECT 'discounts_unknown_employee',COUNT(*) FROM silver_discounts p LEFT ANTI JOIN silver_dim_employees d ON p.EmployeeId=d.Id
