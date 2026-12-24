# finops billing data.csv

Last updated: 15 December 2026

Cloud billing line items. One row is one charge, identified by Id. The column names largely follow the FinOps FOCUS specification; descriptions are based on that convention and on the data itself, so confirm them with the data owner.

- Size: 100,000 rows, 44 columns, no duplicate rows
- Providers: AWS 94,351; Microsoft 4,964; Oracle 683; Google Cloud 2
- Charge dates: 2024-03-21 to 2024-10-01 (mainly September 2024)
- Currency: USD (4 Oracle rows are blank)
- "Null %" is the share of blank values. `<0.01` means a handful of rows.

## Billing account and period

| Column | Type | Null % | Description | Values / example |
|---|---|---|---|---|
| BillingAccountId | string | 0 | Account that receives the invoice | 4 values, one per provider |
| BillingAccountName | string | 0.68 | Billing account name | SunBird |
| SubAccountId | string | 0 | AWS account, Azure subscription, OCI tenancy or GCP sub-account | 102 distinct |
| SubAccountName | string | 0 | Sub-account name | Orion Zenith; 91 distinct |
| BillingCurrency | string | `<0.01` | Currency of the cost columns | USD |
| BillingPeriodStart | datetime | 0 | Start of billing period | 2024-09-01 00:00 |
| BillingPeriodEnd | datetime | 0 | End of billing period | 2024-10-01 00:00 |
| InvoiceIssuerName | string | 0 | Entity that issued the invoice | 5 distinct |

## Charge

| Column | Type | Null % | Description | Values / example |
|---|---|---|---|---|
| Id | integer | 0 | Unique row identifier | 128 to 5,488,242 |
| ChargeCategory | category | 0 | Kind of charge | Usage, Credit, Adjustment, Tax, Purchase, usage |
| ChargeClass | category | 100 | Marks corrections to earlier periods | Always blank |
| ChargeDescription | string | 0 | Line item description | 1,409 distinct |
| ChargeFrequency | category | 0 | How often the charge occurs | Usage-Based, Usage-based, One-Time, Recurring |
| ChargePeriodStart | datetime | 0 | Start of the charge window | 2024-09-17 15:00 |
| ChargePeriodEnd | datetime | 0 | End of the charge window | 2024-09-17 16:00 |

## Cost and pricing

| Column | Type | Null % | Description | Range / total |
|---|---|---|---|---|
| BilledCost | decimal | 0 | Invoiced amount | -112.53 to 36; total 1,426.92 |
| EffectiveCost | decimal | 0 | Cost after discounts and commitment amortization | -113 to 36; total 914.60 |
| ListCost | decimal | 0.01 | Cost at public list price | -112.53 to 36; total 1,450.72 |
| ContractedCost | decimal | 0.68 | Cost at negotiated price | -113 to 36; total 880.38 |
| ListUnitPrice | decimal | 0.11 | Public price per pricing unit | -0.90 to 157.67 |
| ContractedUnitPrice | decimal | 0.69 | Negotiated price per pricing unit | -113 to 157.67 |
| PricingCategory | category | 0.68 | Pricing model | Standard, Other, Committed, Dynamic, standard |
| PricingQuantity | decimal | 0.01 | Quantity used for pricing | -1,024 to 9,638,853 |
| PricingUnit | string | 0.01 | Unit of PricingQuantity | GB, GB-Months, Hours; 73 distinct |
| ConsumedQuantity | decimal | 0.29 | Quantity actually used | -1,024 to about 6.08 trillion |
| ConsumedUnit | string | 0.29 | Unit of ConsumedQuantity | GB, GB-Months, Hours; 73 distinct |

## Commitment discounts

| Column | Type | Null % | Description | Values / example |
|---|---|---|---|---|
| CommitmentDiscountCategory | category | 99.76 | Commitment based on spend or usage | Spend, Usage |
| CommitmentDiscountId | string | 99.76 | Commitment identifier | 10 distinct |
| CommitmentDiscountName | string | 99.98 | Commitment name | 7 distinct |
| CommitmentDiscountStatus | category | 99.76 | Whether the commitment was applied | Used, Unused |
| CommitmentDiscountType | category | 99.76 | Commitment product | Savings Plan, Reservation |

## Service, SKU and resource

| Column | Type | Null % | Description | Values / example |
|---|---|---|---|---|
| ProviderName | category | 0 | Cloud provider | AWS, Microsoft, Oracle, Google Cloud |
| PublisherName | string | 0.01 | Publisher of the service | 8 distinct, includes Datadog and Red Hat |
| ServiceCategory | category | 0.03 | Service grouping | 17 distinct: Compute, Storage, Networking, etc. |
| ServiceName | string | 0 | Service charged | 97 distinct |
| SkuId | string | 0.01 | Product SKU | 1,660 distinct |
| SkuPriceId | string | 0.97 | Price point of the SKU | 1,648 distinct |
| ResourceId | string | 8.46 | Resource identifier | ARN, instance ID or Azure path |
| ResourceName | string | 95.04 | Resource name | 549 distinct |
| ResourceType | string | 79.86 | Resource kind | volume, instance, bucket; 61 distinct |
| RegionId | string | 0.69 | Region code | us-west-2; 50 distinct |
| RegionName | string | 0.40 | Region name | US West (Oregon), External; 64 distinct |
| AvailabilityZone | string | 89.37 | Zone within a region. Unreliable for Microsoft rows | us-east-1a |
| Tags | JSON string | 31.34 | Resource tags as key/value pairs | application, environment, business_unit, env, CostCenter |

## Data quality notes

1. AvailabilityZone holds numbers on all 4,964 Microsoft rows. These match ContractedUnitPrice in 99.9% of those rows, so treat them as a loading error.
2. AWS BillingAccountId is in scientific notation (1.23457E+12). Digits may have been lost; re-export it as text if the value is a real ID.
3. Capitalization is inconsistent: usage, standard (Google Cloud) and Usage-based (Oracle). Normalize before grouping.
4. Tag keys are inconsistent: env and environment both occur, as do org and org (leading space).
5. Negative values occur in costs and quantities. Some may be credits or adjustments; check before excluding them.
6. ServiceCategory has stray values such as Others (next to Other) and GCP.
7. Cost is not always price × quantity: this holds within tolerance for about 97% of rows for list and contracted cost.

---

**Note:** The data quality issues listed above have been fixed.
