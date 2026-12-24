import json
from pathlib import Path
import pandas as pd

BILLING_PATH = Path("data/parquet/finops_clean.parquet")
ANOMALY_PATH = Path("data/parquet/daily_anomalies.parquet")
OUTPUT_JSON = Path("data/kpis_summary.json")


def export_kpis() -> dict:
    if not BILLING_PATH.exists():
        raise FileNotFoundError(f"Missing billing file: {BILLING_PATH}")
    if not ANOMALY_PATH.exists():
        raise FileNotFoundError(f"Missing anomaly file: {ANOMALY_PATH}")

    billing = pd.read_parquet(BILLING_PATH)
    daily = pd.read_parquet(ANOMALY_PATH)

    total_effective_cost = float(billing["EffectiveCost"].sum())
    avg_dau = float(daily["DailyActiveUsers"].mean())
    total_api_requests = int(daily["ApiRequests"].sum())
    avg_cost_per_user = float(daily["CostPerUser"].mean())
    avg_cost_per_1k_requests = float(daily["CostPer1kRequests"].mean())
    anomaly_count = int(daily["IsAnomaly"].sum())

    # Provider breakdown (top-level cost share)
    provider_col = "ProviderName" if "ProviderName" in billing.columns else None
    provider_breakdown = {}
    if provider_col:
        provider_breakdown = (
            billing.groupby(provider_col)["EffectiveCost"]
            .sum()
            .round(2)
            .sort_values(ascending=False)
            .to_dict()
        )

    flagged_dates = (
        daily.loc[daily["IsAnomaly"], "UsageDate"]
        .astype(str)
        .tolist()
    )

    summary = {
        "total_rows": int(len(billing)),
        "billing_days": int(len(daily)),
        "total_effective_cost": round(total_effective_cost, 2),
        "avg_dau": round(avg_dau, 1),
        "total_api_requests": total_api_requests,
        "avg_cost_per_user": round(avg_cost_per_user, 4),
        "avg_cost_per_1k_requests": round(avg_cost_per_1k_requests, 4),
        "anomaly_count": anomaly_count,
        "flagged_dates": flagged_dates,
        "provider_breakdown": provider_breakdown,
    }

    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"Saved KPI summary to: {OUTPUT_JSON}")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    export_kpis()