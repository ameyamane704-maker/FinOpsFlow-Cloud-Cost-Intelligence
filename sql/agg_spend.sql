-- 1. Provider-wise total spend
CREATE OR REPLACE VIEW analytics.provider_spend_summary AS
SELECT
    ProviderName,
    COUNT(*) AS total_records,
    ROUND(SUM(BilledCost), 2) AS total_billed_cost,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
FROM analytics.cloud_billing
GROUP BY ProviderName
ORDER BY total_billed_cost DESC;

-- 2. Service-wise total spend
CREATE OR REPLACE VIEW analytics.service_spend_summary AS
SELECT
    ServiceName,
    COUNT(*) AS total_records,
    ROUND(SUM(BilledCost), 2) AS total_billed_cost,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
FROM analytics.cloud_billing
GROUP BY ServiceName
ORDER BY total_billed_cost DESC;

-- 3. Monthly cloud spend analysis
CREATE OR REPLACE VIEW analytics.monthly_spend_summary AS
SELECT
    DATE_TRUNC('month', ChargePeriodStart) AS billing_month,
    ProviderName,
    COUNT(*) AS total_records,
    ROUND(SUM(BilledCost), 2) AS total_billed_cost,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
FROM analytics.cloud_billing
GROUP BY
    DATE_TRUNC('month', ChargePeriodStart),
    ProviderName
ORDER BY
    billing_month,
    total_billed_cost DESC;

    
    -- 4. Account-wise cloud spend analysis
CREATE OR REPLACE VIEW analytics.account_spend_summary AS
SELECT
    ProviderName,
    BillingAccountId,
    BillingAccountName,
    COUNT(*) AS total_records,
    ROUND(SUM(BilledCost), 2) AS total_billed_cost,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
FROM analytics.cloud_billing
GROUP BY
    ProviderName,
    BillingAccountId,
    BillingAccountName
ORDER BY total_billed_cost DESC;