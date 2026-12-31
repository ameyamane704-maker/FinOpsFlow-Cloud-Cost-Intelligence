-- FinOpsFlow: Monthly Spend and Time Trend Analysis

-- 1. Overall monthly spending
CREATE OR REPLACE VIEW analytics.monthly_overall_spend AS
SELECT
    DATE_TRUNC('month', ChargePeriodStart) AS billing_month,
    COUNT(*) AS total_records,
    ROUND(SUM(BilledCost), 2) AS total_billed_cost,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
FROM analytics.cloud_billing
GROUP BY 1
ORDER BY 1;


-- 2. Monthly provider-wise spending
CREATE OR REPLACE VIEW analytics.monthly_provider_trends AS
SELECT
    DATE_TRUNC('month', ChargePeriodStart) AS billing_month,
    ProviderName,
    COUNT(*) AS total_records,
    ROUND(SUM(BilledCost), 2) AS total_billed_cost,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
FROM analytics.cloud_billing
GROUP BY 1, 2
ORDER BY 1, total_effective_cost DESC;


-- 3. Monthly service-wise spending
CREATE OR REPLACE VIEW analytics.monthly_service_trends AS
SELECT
    DATE_TRUNC('month', ChargePeriodStart) AS billing_month,
    ServiceName,
    COUNT(*) AS total_records,
    ROUND(SUM(BilledCost), 2) AS total_billed_cost,
    ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
FROM analytics.cloud_billing
GROUP BY 1, 2
ORDER BY 1, total_effective_cost DESC;


-- 4. Month-over-month spending comparison
CREATE OR REPLACE VIEW analytics.monthly_spend_changes AS
WITH monthly_totals AS (
    SELECT
        DATE_TRUNC('month', ChargePeriodStart) AS billing_month,
        ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
    FROM analytics.cloud_billing
    GROUP BY 1
),
monthly_comparison AS (
    SELECT
        billing_month,
        total_effective_cost,
        LAG(billing_month) OVER (
            ORDER BY billing_month
        ) AS previous_month,
        LAG(total_effective_cost) OVER (
            ORDER BY billing_month
        ) AS previous_effective_cost
    FROM monthly_totals
)
SELECT
    billing_month,
    total_effective_cost,
    previous_month,
    previous_effective_cost,
    CASE
        WHEN previous_month = billing_month - INTERVAL '1 month'
        THEN ROUND(
            total_effective_cost - previous_effective_cost, 2
        )
        ELSE NULL
    END AS monthly_cost_change
FROM monthly_comparison
ORDER BY billing_month;
