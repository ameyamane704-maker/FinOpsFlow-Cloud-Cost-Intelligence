# FinOpsFlow Data Dictionary

Columns follow the FOCUS billing specification. **Check this list against our Parquet file** and remove or add rows to match:

    python -c "import duckdb; print(duckdb.sql(\"DESCRIBE SELECT * FROM 'PATH.parquet'\"))"

## Billing data

| Column | Meaning |
|---|---|
| BillingAccountId / BillingAccountName | Account that receives the invoice (ID kept as text) |
| SubAccountId / SubAccountName | Account, subscription or project under the billing account |
| BillingPeriodStart / BillingPeriodEnd | Invoice period (start inclusive, end exclusive) |
| ChargePeriodStart / ChargePeriodEnd | When the usage or charge happened (start inclusive, end exclusive) |
| BillingCurrency | Currency of the billed, effective, list and contracted costs |
| BilledCost | Amount invoiced for the charge |
| EffectiveCost | Cost after discounts, with prepaid purchases amortized |
| ListCost | Cost at public list price |
| ContractedCost | Cost at negotiated price |
| ChargeCategory | Usage, Purchase, Tax, Credit or Adjustment |
| ChargeClass | "Correction" if it fixes an earlier invoice |
| ChargeDescription | Text description of the charge |
| ChargeFrequency | One-Time, Recurring or Usage-Based |
| ProviderName | Company providing the service |
| PublisherName | Company that produced the service |
| InvoiceIssuerName | Company that sends the invoice |
| ServiceCategory / ServiceName | Type of service and its name |
| RegionId / RegionName | Where the resource runs |
| ResourceId / ResourceName / ResourceType | The billed resource (ID kept as text) |
| SkuId / SkuPriceId | Product and price identifiers (text) |
| PricingCategory | Standard, Committed, Dynamic or Other |
| PricingQuantity / PricingUnit | Quantity and unit used for pricing |
| ConsumedQuantity / ConsumedUnit | Quantity and unit actually used |
| ListUnitPrice / ContractedUnitPrice | Price per pricing unit |
| CommitmentDiscountId / Name / Type / Category / Status | Details of any commitment discount |
| Tags | Key-value labels on the resource |

## Cleaning rules

- Times saved with a dot (from Excel) are converted to use a colon.
- ID columns are stored as text.
- Blank columns are filled with placeholder labels.

## Telemetry data

Daily generated (synthetic) user and API figures across the billing dates, used for unit economics.
TODO: list the exact column names from the telemetry script.

## Scaled test data

`src/scale_test_data.py` writes `data/scaled/billing_scaled.parquet` for speed testing only. Rows are repeated, so cost totals are multiplied by the scale factor. Do not use it for reporting.

## Export checks

Run `python src/check_exports.py EXPORT_FOLDER` on exported CSV/JSON files. It checks that:

- CSV files have data rows, unique non-blank column names, even row widths and no NaN or infinity.
- JSON files are valid and not empty.

It does not check that the numbers are correct.
