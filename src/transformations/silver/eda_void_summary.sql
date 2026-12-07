SELECT CheckId, LocationId, BusinessDate,
 SUM(Amount) AS void_amount_raw, SUM(Quantity) AS void_quantity_raw
FROM eda_input_voids GROUP BY CheckId, LocationId, BusinessDate
