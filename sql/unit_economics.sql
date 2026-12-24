-- FinOpsFlow: Daily Unit Economics
-- Joins cloud billing data with daily telemetry.

CREATE OR REPLACE VIEW analytics.daily_unit_economics AS
SELECT
    CAST(b.ChargePeriodStart AS DATE) AS UsageDate,
    ROUND(SUM(b.EffectiveCost), 2) AS TotalEffectiveCost,
    t.DailyActiveUsers,
    t.ApiRequests,
    ROUND(
        SUM(b.EffectiveCost) / NULLIF(t.DailyActiveUsers, 0),
        4
    ) AS CostPerActiveUser,
    ROUND(
        SUM(b.EffectiveCost) * 1000 / NULLIF(t.ApiRequests, 0),
        4
    ) AS CostPer1kRequests
FROM billing_raw b
INNER JOIN telemetry_raw t
    ON CAST(b.ChargePeriodStart AS DATE) = t.UsageDate
GROUP BY
    CAST(b.ChargePeriodStart AS DATE),
    t.DailyActiveUsers,
    t.ApiRequests;

CREATE OR REPLACE VIEW analytics.top_services_by_cost AS
SELECT
    ServiceName,
    ROUND(SUM(EffectiveCost), 2) AS TotalEffectiveCost
FROM billing_raw
GROUP BY ServiceName
ORDER BY TotalEffectiveCost DESC
LIMIT 10;

CREATE OR REPLACE VIEW analytics.provider_cost_breakdown AS
SELECT
    ProviderName,
    COUNT(*) AS TotalRecords,
    ROUND(SUM(BilledCost), 2) AS TotalBilledCost,
    ROUND(SUM(EffectiveCost), 2) AS TotalEffectiveCost
FROM billing_raw
GROUP BY ProviderName
ORDER BY TotalEffectiveCost DESC;
