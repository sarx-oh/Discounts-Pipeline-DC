SELECT CheckId, LocationId, BusinessDate,
 COUNT(*) AS payment_records,
 CASE WHEN COUNT(DISTINCT PayCatName) = 1 THEN MAX(PayCatName) ELSE 'MULTIPLES/O_DESCONOCIDOS' END AS payment_method,
 CASE WHEN SUM(CASE WHEN IsCreditCard = true THEN 1 ELSE 0 END) = COUNT(*) THEN 'SOLO_TARJETA'
      WHEN SUM(CASE WHEN UPPER(PayCatName) = 'CASH' THEN 1 ELSE 0 END) = COUNT(*) THEN 'SOLO_EFECTIVO'
      ELSE 'OTROS_O_MIXTOS' END AS payment_family,
 SUM(CASE WHEN Gratuity > 0 THEN 1 ELSE 0 END) AS positive_tip_records,
 SUM(CASE WHEN Amount < 0 THEN 1 ELSE 0 END) AS negative_payment_records,
 COUNT(DISTINCT CASE WHEN EmployeeId > 0 THEN EmployeeId END) AS payment_employees,
 SUM(CASE WHEN EmployeeId IS NULL OR EmployeeId <= 0 THEN 1 ELSE 0 END) AS unknown_payment_employee_records,
 MAX(CASE WHEN EmployeeId > 0 THEN EmployeeId END) AS candidate_payment_employee
FROM eda_input_payments GROUP BY CheckId, LocationId, BusinessDate
