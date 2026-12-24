-- 1. Create analytical schema
CREATE SCHEMA IF NOT EXISTS analytics;

-- 2. Create billing view
CREATE OR REPLACE VIEW analytics.cloud_billing AS
SELECT *
FROM billing_raw;

-- 3. Provider-level spend summary
CREATE OR REPLACE VIEW analytics.provider_spend AS
SELECT
    ProviderName,
    COUNT(*) AS total_records,
    ROUND(SUM(BilledCost), 2) AS total_billed_cost,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost,
    COUNT(DISTINCT SubAccountId) AS total_accounts
FROM analytics.cloud_billing
GROUP BY ProviderName;

-- 4. Service-level spend summary
CREATE OR REPLACE VIEW analytics.service_spend AS
SELECT
    ProviderName,
    ServiceName,
    COUNT(*) AS total_records,
    ROUND(SUM(BilledCost), 2) AS total_billed_cost,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
FROM analytics.cloud_billing
GROUP BY ProviderName, ServiceName;