WITH base AS (
 SELECT f.*, l.Name AS location_name, l.TimeZoneName AS location_timezone, c.Name AS channel_name,
 p.payment_method, p.payment_family, p.positive_tip_records, p.negative_payment_records,
 p.payment_employees, p.unknown_payment_employee_records,
 CASE WHEN p.payment_employees = 1 AND p.unknown_payment_employee_records = 0
      THEN p.candidate_payment_employee END AS payment_employee_id,
 COALESCE(v.void_amount_raw, 0) AS void_amount_raw, COALESCE(v.void_quantity_raw, 0) AS void_quantity_raw,
 COALESCE(f.ticket_discount_amount, 0) + COALESCE(f.item_discount_amount, 0) AS discount_total_raw,
 f.soldprice_sum_unvalidated - COALESCE(f.ticket_discount_amount, 0) AS net_sales_candidate,
 f.soldprice_sum_unvalidated - COALESCE(f.ticket_discount_amount, 0)
   + COALESCE(f.tax_amount, 0) + COALESCE(f.ServiceCharge, 0) AS account_candidate,
 (f.payment_count > 0 AND f.item_line_count > 0 AND f.payment_amount_raw IS NOT NULL
  AND f.gratuity_raw IS NOT NULL AND f.soldprice_sum_unvalidated IS NOT NULL) AS assessable
 FROM eda_input_facts f
 LEFT JOIN eda_input_locations l ON f.LocationId = l.Id
 LEFT JOIN eda_input_channels c ON f.RevenueCenterId = c.Id
 LEFT JOIN eda_payment_summary p USING (CheckId, LocationId, BusinessDate)
 LEFT JOIN eda_void_summary v USING (CheckId, LocationId, BusinessDate)
), reconciled AS (
 SELECT *, payment_amount_raw + gratuity_raw - account_candidate AS reconciliation_error
 FROM base
), classified AS (
 SELECT *,
 CASE WHEN payment_count = 0 AND item_line_count = 0 THEN 'SIN_PRODUCTOS_NI_PAGOS'
      WHEN payment_count = 0 THEN 'SIN_PAGOS'
      WHEN item_line_count = 0 THEN 'SIN_PRODUCTOS'
      WHEN NOT assessable THEN 'IMPORTES_INCOMPLETOS'
      WHEN ABS(reconciliation_error) > p.tolerance THEN 'NO_CONCILIA'
      WHEN account_candidate <= 0 THEN 'CONCILIA_CUENTA_NO_POSITIVA'
      ELSE 'CONCILIA_CUENTA_POSITIVA' END AS account_status,
 COALESCE(assessable AND ABS(reconciliation_error) <= p.tolerance, false) AS reconciled,
 (grossprice_sum_unvalidated > 0 AND discount_total_raw >= 0
  AND discount_total_raw <= grossprice_sum_unvalidated + p.tolerance) AS discount_denominator_valid
 FROM reconciled CROSS JOIN eda_parameters p
)
SELECT *,
 CASE WHEN reconciled AND discount_denominator_valid
      THEN 100.0 * TRY_DIVIDE(discount_total_raw, grossprice_sum_unvalidated) END AS discount_pct,
 CASE WHEN reconciled AND account_candidate > 0 AND positive_tip_records = 0 AND gratuity_raw <= 0
      THEN -gratuity_raw END AS tip_amount_interpreted,
 CASE WHEN reconciled AND account_candidate > 0 AND positive_tip_records = 0 AND gratuity_raw <= 0
      THEN 100.0 * TRY_DIVIDE(-gratuity_raw, account_candidate) END AS tip_pct,
 COALESCE(reconciled AND account_candidate > 0 AND positive_tip_records = 0
          AND gratuity_raw <= 0 AND payment_family = 'SOLO_TARJETA', false) AS tip_comparable
FROM classified
