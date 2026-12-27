-- Week 3: Multi-Cloud Provider & Service Cost Drilldown (FOCUS 1.0 Parquet)
-- Runs directly against Snappy-compressed Parquet via DuckDB

-- 1. Total EffectiveCost, Credits/Refunds, and Record Count by Provider
SELECT
    ProviderName,
    COUNT(*) AS billing_records,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost,
    ROUND(AVG(EffectiveCost), 6) AS avg_record_cost,
    SUM(CASE WHEN EffectiveCost < 0 THEN 1 ELSE 0 END) AS credit_or_refund_rows
FROM read_parquet('data/parquet/finops_clean.parquet')
GROUP BY ProviderName
ORDER BY total_effective_cost DESC;

-- 2. Top 10 Services by EffectiveCost Across All Providers
SELECT
    ProviderName,
    ServiceName,
    ROUND(SUM(EffectiveCost), 2) AS service_cost
FROM read_parquet('data/parquet/finops_clean.parquet')
GROUP BY ProviderName, ServiceName
ORDER BY service_cost DESC
LIMIT 10;