WITH d AS (
 SELECT CheckId,LocationId,BusinessDate,item_pos,SUM(Amount) AS item_discount
 FROM eda_input_discounts WHERE discount_scope='item' GROUP BY CheckId,LocationId,BusinessDate,item_pos
)
SELECT i.CheckId,i.LocationId,i.BusinessDate,i.item_pos,i.ItemId,i.EmployeeId,i.GrossPrice,i.SoldPrice,
 COALESCE(d.item_discount,0) AS item_discount,
 i.GrossPrice-i.SoldPrice-COALESCE(d.item_discount,0) AS line_error,
 (i.GrossPrice IS NOT NULL AND i.SoldPrice IS NOT NULL) AS assessable,
 COALESCE(ABS(i.GrossPrice-i.SoldPrice-COALESCE(d.item_discount,0))>0.02,false) AS mismatch
FROM eda_input_items i LEFT JOIN d USING(CheckId,LocationId,BusinessDate,item_pos)
