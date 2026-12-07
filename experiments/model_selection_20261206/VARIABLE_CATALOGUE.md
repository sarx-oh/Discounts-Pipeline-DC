# Audited field and feature catalogue

96 observed source field paths; 57 constructed candidates. Selection uses training-window variability, not full-sample statistics.

## Source fields

| Field | Present | Null | Disposition | Reason |
|---|---:|---:|---|---|
| `checks.BusinessDate` | 2142846 | 0 | KEY_OR_TEMPORAL_SPLIT | Identity or temporal split. BusinessDate derives weekday; absolute date is not a predictor. |
| `checks.CloseTime` | 2142846 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.Discounts` | 2142846 | 0 | TARGET_RULES_EVIDENCE | Observed discounts are targets, reconciliation inputs, policy evidence; not response predictors. |
| `checks.Discounts[].Amount` | 240699 | 0 | TARGET_RULES_EVIDENCE | Observed discounts are targets, reconciliation inputs, policy evidence; not response predictors. |
| `checks.Discounts[].DiscountId` | 240699 | 0 | TARGET_RULES_EVIDENCE | Observed discounts are targets, reconciliation inputs, policy evidence; not response predictors. |
| `checks.Discounts[].DiscountName` | 240699 | 0 | TARGET_RULES_EVIDENCE | Observed discounts are targets, reconciliation inputs, policy evidence; not response predictors. |
| `checks.Discounts[].EmployeeId` | 240699 | 0 | TARGET_RULES_EVIDENCE | Observed discounts are targets, reconciliation inputs, policy evidence; not response predictors. |
| `checks.Discounts[].ManagerId` | 240699 | 0 | TARGET_RULES_EVIDENCE | Observed discounts are targets, reconciliation inputs, policy evidence; not response predictors. |
| `checks.Id` | 2142846 | 0 | KEY_OR_TEMPORAL_SPLIT | Identity or temporal split. BusinessDate derives weekday; absolute date is not a predictor. |
| `checks.ItemsSold` | 2142846 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.ItemsSold[].Discounts` | 28558925 | 0 | TARGET_RULES_EVIDENCE | Observed discounts are targets, reconciliation inputs, policy evidence; not response predictors. |
| `checks.ItemsSold[].Discounts[].Amount` | 275991 | 0 | TARGET_RULES_EVIDENCE | Observed discounts are targets, reconciliation inputs, policy evidence; not response predictors. |
| `checks.ItemsSold[].Discounts[].DiscountId` | 275991 | 0 | TARGET_RULES_EVIDENCE | Observed discounts are targets, reconciliation inputs, policy evidence; not response predictors. |
| `checks.ItemsSold[].Discounts[].DiscountName` | 275991 | 0 | TARGET_RULES_EVIDENCE | Observed discounts are targets, reconciliation inputs, policy evidence; not response predictors. |
| `checks.ItemsSold[].Discounts[].EmployeeId` | 275991 | 0 | TARGET_RULES_EVIDENCE | Observed discounts are targets, reconciliation inputs, policy evidence; not response predictors. |
| `checks.ItemsSold[].Discounts[].ManagerId` | 275991 | 0 | TARGET_RULES_EVIDENCE | Observed discounts are targets, reconciliation inputs, policy evidence; not response predictors. |
| `checks.ItemsSold[].EmployeeId` | 28558925 | 0 | DERIVED_COUNTS_ONLY | Count participating employees without using their identities. |
| `checks.ItemsSold[].GrossPrice` | 28558925 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.ItemsSold[].ItemId` | 28558925 | 0 | KEY_OR_REDUNDANT_ENCODING | Keys or redundant encodings; use diversity and interpretable categories instead of individual identifiers. |
| `checks.ItemsSold[].ItemMajorCatId` | 28558925 | 0 | KEY_OR_REDUNDANT_ENCODING | Keys or redundant encodings; use diversity and interpretable categories instead of individual identifiers. |
| `checks.ItemsSold[].ItemMajorCatName` | 28558925 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.ItemsSold[].ItemName` | 28558925 | 0 | KEY_OR_REDUNDANT_ENCODING | Keys or redundant encodings; use diversity and interpretable categories instead of individual identifiers. |
| `checks.ItemsSold[].ItemPLU` | 28558925 | 0 | KEY_OR_REDUNDANT_ENCODING | Keys or redundant encodings; use diversity and interpretable categories instead of individual identifiers. |
| `checks.ItemsSold[].ItemSubCatId` | 28558925 | 0 | KEY_OR_REDUNDANT_ENCODING | Keys or redundant encodings; use diversity and interpretable categories instead of individual identifiers. |
| `checks.ItemsSold[].ItemSubCatName` | 28558925 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.ItemsSold[].OrderTime` | 28558925 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.ItemsSold[].ParentSequence` | 28558925 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.ItemsSold[].PosSourceId` | 28558925 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.ItemsSold[].Quantity` | 28558925 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.ItemsSold[].RevenueCenterId` | 28558925 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.ItemsSold[].Seat` | 28558925 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.ItemsSold[].Sequence` | 28558925 | 0 | KEY_OR_REDUNDANT_ENCODING | Keys or redundant encodings; use diversity and interpretable categories instead of individual identifiers. |
| `checks.ItemsSold[].SoldPrice` | 28558925 | 0 | RECONCILIATION_EVIDENCE | Post-discount or discount-related amount, used for reconciliation/evidence, not prediction. |
| `checks.LocationId` | 2142846 | 0 | CANDIDATE_CONTEXT | Recorded baseline context; TrafficCount is not asserted to be a verified guest count. |
| `checks.LoyaltyId` | 2142846 | 2142846 | EXCLUDED_CONSTANT_OR_NULL | No variation in the source census; no predictive selection value in this population. |
| `checks.OpenTime` | 2142846 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.Payments` | 2142846 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.Payments[].Amount` | 2232092 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.Payments[].EmployeeId` | 2232092 | 0 | DERIVED_COUNTS_ONLY | Count participating employees without using their identities. |
| `checks.Payments[].Gratuity` | 2232092 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.Payments[].IsCashDebit` | 2232092 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.Payments[].IsCreditCard` | 2232092 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.Payments[].IsGiftCard` | 2232092 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.Payments[].IsGiftCert` | 2232092 | 0 | EXCLUDED_CONSTANT_OR_NULL | No variation in the source census; no predictive selection value in this population. |
| `checks.Payments[].IsNonPOS` | 2232092 | 0 | EXCLUDED_CONSTANT_OR_NULL | No variation in the source census; no predictive selection value in this population. |
| `checks.Payments[].IsPettyCash` | 2232092 | 0 | EXCLUDED_CONSTANT_OR_NULL | No variation in the source census; no predictive selection value in this population. |
| `checks.Payments[].PayCatName` | 2232092 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.Payments[].PayCatNo` | 2232092 | 0 | KEY_OR_REDUNDANT_ENCODING | Keys or redundant encodings; use diversity and interpretable categories instead of individual identifiers. |
| `checks.Payments[].PaymentCategoryId` | 2232092 | 0 | KEY_OR_REDUNDANT_ENCODING | Keys or redundant encodings; use diversity and interpretable categories instead of individual identifiers. |
| `checks.Payments[].PosSourceId` | 2232092 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.RevenueCenterId` | 2142846 | 0 | CANDIDATE_CONTEXT | Recorded baseline context; TrafficCount is not asserted to be a verified guest count. |
| `checks.ServiceCharge` | 2142846 | 0 | EXCLUDED_CONSTANT_OR_NULL | No variation in the source census; no predictive selection value in this population. |
| `checks.TableName` | 2142846 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.Tax` | 2142846 | 0 | RECONCILIATION_EVIDENCE | Post-discount or discount-related amount, used for reconciliation/evidence, not prediction. |
| `checks.Tax[].Amount` | 2569636 | 0 | RECONCILIATION_EVIDENCE | Post-discount or discount-related amount, used for reconciliation/evidence, not prediction. |
| `checks.Tax[].TaxCategoryId` | 2569636 | 0 | RECONCILIATION_EVIDENCE | Post-discount or discount-related amount, used for reconciliation/evidence, not prediction. |
| `checks.Tax[].TaxCategoryName` | 2569636 | 0 | RECONCILIATION_EVIDENCE | Post-discount or discount-related amount, used for reconciliation/evidence, not prediction. |
| `checks.TrafficCount` | 2142846 | 0 | CANDIDATE_CONTEXT | Recorded baseline context; TrafficCount is not asserted to be a verified guest count. |
| `checks.Voids` | 2142846 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.Voids[].Amount` | 178303 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.Voids[].EmployeeId` | 178303 | 0 | DERIVED_COUNTS_ONLY | Count participating employees without using their identities. |
| `checks.Voids[].ItemId` | 178303 | 0 | KEY_OR_REDUNDANT_ENCODING | Keys or redundant encodings; use diversity and interpretable categories instead of individual identifiers. |
| `checks.Voids[].ItemName` | 178303 | 0 | KEY_OR_REDUNDANT_ENCODING | Keys or redundant encodings; use diversity and interpretable categories instead of individual identifiers. |
| `checks.Voids[].ItemPLU` | 178303 | 0 | KEY_OR_REDUNDANT_ENCODING | Keys or redundant encodings; use diversity and interpretable categories instead of individual identifiers. |
| `checks.Voids[].ManagerId` | 178303 | 0 | EVIDENCE_ONLY | No verified authorization/role semantics; not a predictor of personal misconduct. |
| `checks.Voids[].Quantity` | 178303 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `checks.Voids[].VoidCategoryId` | 178303 | 0 | KEY_OR_REDUNDANT_ENCODING | Keys or redundant encodings; use diversity and interpretable categories instead of individual identifiers. |
| `checks.Voids[].VoidCategoryName` | 178303 | 0 | DERIVED_CANDIDATE_INPUT | Input to per-ticket derived features; retrospective association, not causality. |
| `employees.AlternateEmployeeId` | 156975 | 0 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.Borrowed` | 156975 | 0 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.DateOfBirth` | 156975 | 9184 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.Deleted` | 156975 | 0 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.HireDate` | 156975 | 5351 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.HomeLocationId` | 156975 | 0 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.Id` | 156975 | 0 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.IsEmancipated` | 156975 | 156975 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.IsMinor` | 156975 | 0 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.JobID` | 156975 | 0 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.JobID[]` | 670557 | 0 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.LocationEmployeeId` | 156975 | 0 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.LocationId` | 156975 | 0 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.Name` | 156975 | 0 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.PayrollEmployeeId` | 156975 | 0 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `employees.PrimaryJobID` | 156975 | 0 | EXCLUDED_PERSONAL_OR_UNVERSIONED | Personal identity, demographics or unversioned employment snapshot excluded. IDs only support lineage or non-identifying counts. |
| `items.ExternalId` | 16697 | 16697 | EXCLUDED_CONSTANT_OR_NULL | No variation in the source census; no predictive selection value in this population. |
| `items.Id` | 16697 | 0 | REFERENCE_ONLY | Reference catalog without reliable temporal history. Names and fields require source-semantic validation; observed ticket category context is used instead. |
| `items.Name` | 16697 | 0 | REFERENCE_ONLY | Reference catalog without reliable temporal history. Names and fields require source-semantic validation; observed ticket category context is used instead. |
| `items.Plu` | 16697 | 0 | REFERENCE_ONLY | Reference catalog without reliable temporal history. Names and fields require source-semantic validation; observed ticket category context is used instead. |
| `items.SalesCategoryId` | 16697 | 0 | REFERENCE_ONLY | Reference catalog without reliable temporal history. Names and fields require source-semantic validation; observed ticket category context is used instead. |
| `locations.ClosedDate` | 185 | 127 | REFERENCE_ONLY | Reference catalog without reliable temporal history. Names and fields require source-semantic validation; observed ticket category context is used instead. |
| `locations.Id` | 185 | 0 | JOIN_AND_CONTEXT | Reference join for location/channel context, eligible for evaluation, not guaranteed selection. |
| `locations.Name` | 185 | 0 | REFERENCE_ONLY | Reference catalog without reliable temporal history. Names and fields require source-semantic validation; observed ticket category context is used instead. |
| `locations.OpenDate` | 185 | 0 | REFERENCE_ONLY | Reference catalog without reliable temporal history. Names and fields require source-semantic validation; observed ticket category context is used instead. |
| `locations.TimeZoneName` | 185 | 0 | REFERENCE_ONLY | Reference catalog without reliable temporal history. Names and fields require source-semantic validation; observed ticket category context is used instead. |
| `revenue_centers.Id` | 23 | 0 | JOIN_AND_CONTEXT | Reference join for location/channel context, eligible for evaluation, not guaranteed selection. |
| `revenue_centers.Name` | 23 | 0 | JOIN_AND_CONTEXT | Reference join for location/channel context, eligible for evaluation, not guaranteed selection. |

## Constructed variables

| Variable | Kind | Definition |
|---|---|---|
| `log_gross` | numeric | log1p of summed item GrossPrice; not net sales |
| `log_lines` | numeric | log1p of the number of ItemsSold records |
| `TrafficCount` | numeric | Recorded TrafficCount; not reinterpreted as a verified guest count |
| `category_count` | numeric | Number of distinct ItemMajorCatName values |
| `dominant_category_share` | numeric | Gross amount in the largest category divided by ticket gross |
| `gross_per_line` | numeric | Gross amount divided by number of item lines |
| `unit_count` | numeric | Complete sum of nonnegative item Quantity; null if missing or negative |
| `gross_per_unit` | numeric | Gross amount divided by positive sold units; null for invalid denominator |
| `quantity_missing` | numeric | Number of item lines with uninterpretable Quantity |
| `category_concentration` | numeric | Sum of squared category shares of gross amount |
| `subcategory_count` | numeric | Number of distinct ItemSubCatName values |
| `unique_items` | numeric | Number of distinct ItemId values; specific identities are not predictors |
| `modifier_share` | numeric | Share of lines with ParentSequence other than null/0; exploratory interpretation |
| `seat_count` | numeric | Number of distinct recorded Seat values; not a verified guest count |
| `order_span_minutes` | numeric | Minutes between first and last OrderTime, valid within [0,1440] |
| `duration_minutes` | numeric | CloseTime minus OpenTime in minutes, valid within [0,1440] |
| `duration_invalid` | numeric | Opening/closing time missing, incompatible, or outside the valid duration range |
| `weekend` | numeric | BusinessDate is Saturday or Sunday |
| `hour_sin` | numeric | sin(2*pi*(hour+minute/60)/24) |
| `hour_cos` | numeric | cos(2*pi*(hour+minute/60)/24) |
| `table_present` | numeric | TableName is nonempty; the specific table name/number is not used |
| `loyalty_present` | numeric | LoyaltyId is not null, empty or zero; no customer identity is used |
| `payment_count` | numeric | Number of Payments records; not necessarily number of payers |
| `payment_mixed` | numeric | More than one payment family is present |
| `card_share` | numeric | Card payment amount divided by complete nonnegative total payment amount with positive denominator |
| `cash_share` | numeric | Cash payment amount divided by valid total; CASH takes precedence for overlapping flags |
| `other_share` | numeric | Non-cash/non-card payment amount divided by valid total |
| `gift_payment_present` | numeric | At least one IsGiftCard or IsGiftCert flag is true |
| `nonpos_payment_present` | numeric | At least one IsNonPOS flag is true |
| `cashdebit_present` | numeric | At least one IsCashDebit flag is true |
| `pettycash_present` | numeric | At least one IsPettyCash flag is true |
| `payment_amount_missing` | numeric | Number of uninterpretable payment Amount values |
| `tip_observed` | numeric | Payments exist, Gratuity is complete and all recorded values are nonpositive |
| `tip_zero` | numeric | Interpretable recorded tip equals zero; null if uninterpretable, not proof of no cash tip |
| `log_tip` | numeric | log1p(-sum of Gratuity) only when tip_observed is true |
| `tip_gross_ratio` | numeric | -sum of Gratuity divided by gross, only when tip_observed is true |
| `void_present` | numeric | At least one Voids record exists |
| `void_count` | numeric | Number of Voids records |
| `void_amount` | numeric | Complete sum of Voids Amount; null if any value is missing |
| `void_gross_ratio` | numeric | Voided amount divided by gross; may exceed one and is not a share of all attempted sales |
| `void_units` | numeric | Complete sum of Voids Quantity; null if any value is missing |
| `void_unit_ratio` | numeric | Voided units divided by positive sold units; not a share of all attempted units |
| `void_amount_missing` | numeric | Number of uninterpretable Voids Amount values |
| `void_reason_count` | numeric | Number of distinct VoidCategoryName values; UNKNOWN for missing reasons |
| `item_channel_count` | numeric | Number of distinct RevenueCenterId values in item lines |
| `item_pos_source_count` | numeric | Number of distinct PosSourceId values in item lines |
| `payment_pos_source_count` | numeric | Number of distinct PosSourceId values in payments |
| `item_employee_count` | numeric | Number of distinct EmployeeId values in items; no specific identity |
| `payment_employee_count` | numeric | Number of distinct EmployeeId values in payments; no specific identity |
| `LocationId` | categorical | Location identifier treated as a contextual category |
| `channel_name` | categorical | Channel name joined through RevenueCenterId |
| `open_hour` | categorical | Recorded local opening hour, categorical 0–23 |
| `day_of_week` | categorical | BusinessDate weekday, Sunday=1 and Saturday=7 |
| `payment_bits` | categorical | Presence of cash, card and other payment families regardless of amount |
| `dominant_category` | categorical | ItemMajorCatName with the largest summed GrossPrice |
| `dominant_subcategory` | categorical | ItemSubCatName with largest summed GrossPrice; deterministic lexicographic tie break |
| `dominant_void_reason` | categorical | Most frequent VoidCategoryName; NONE when there are no voids |
