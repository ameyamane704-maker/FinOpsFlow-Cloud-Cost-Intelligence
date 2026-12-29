-- Week 3: Monthly Multi-Cloud Spend & Credit Trends (FOCUS 1.0 Parquet)
-- Runs directly against Snappy-compressed Parquet via DuckDB

-- 1. Overall Monthly EffectiveCost, Record Count, and Credit/Refund Totals
SELECT
    STRFTIME(TRY_CAST(ChargePeriodStart AS TIMESTAMP), '%Y-%m') AS billing_month,
    COUNT(*) AS billing_records,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost,
    ROUND(SUM(CASE WHEN EffectiveCost < 0 THEN EffectiveCost ELSE 0 END), 2) AS total_credits_refunds,
    SUM(CASE WHEN EffectiveCost < 0 THEN 1 ELSE 0 END) AS credit_rows
FROM read_parquet('data/parquet/finops_clean.parquet')
WHERE ChargePeriodStart IS NOT NULL
GROUP BY billing_month
ORDER BY billing_month;

-- 2. Monthly EffectiveCost Breakdown by Provider
SELECT
    STRFTIME(TRY_CAST(ChargePeriodStart AS TIMESTAMP), '%Y-%m') AS billing_month,
    ProviderName,
    COUNT(*) AS billing_records,
    ROUND(SUM(EffectiveCost), 2) AS provider_monthly_cost
FROM read_parquet('data/parquet/finops_clean.parquet')
WHERE ChargePeriodStart IS NOT NULL
GROUP BY billing_month, ProviderName
ORDER BY billing_month, provider_monthly_cost DESC;