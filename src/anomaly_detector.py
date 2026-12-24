from pathlib import Path
import pandas as pd
from sklearn.ensemble import IsolationForest

BILLING_PATH = Path("data/parquet/finops_clean.parquet")
TELEMETRY_PATH = Path("data/parquet/daily_telemetry.parquet")
OUTPUT_PATH = Path("data/parquet/daily_anomalies.parquet")


def detect_spend_anomalies() -> pd.DataFrame:
    if not BILLING_PATH.exists():
        raise FileNotFoundError(f"Missing billing file: {BILLING_PATH}")
    if not TELEMETRY_PATH.exists():
        raise FileNotFoundError(f"Missing telemetry file: {TELEMETRY_PATH}")

    billing = pd.read_parquet(BILLING_PATH)
    telemetry = pd.read_parquet(TELEMETRY_PATH)

    # Aggregate daily EffectiveCost from billing data
    billing["UsageDate"] = pd.to_datetime(billing["ChargePeriodStart"]).dt.date
    daily_cost = (
        billing.groupby("UsageDate", as_index=False)["EffectiveCost"]
        .sum()
        .rename(columns={"EffectiveCost": "DailyEffectiveCost"})
    )

    telemetry["UsageDate"] = pd.to_datetime(telemetry["UsageDate"]).dt.date
    merged = pd.merge(daily_cost, telemetry, on="UsageDate", how="inner").sort_values("UsageDate")

    # Calculate unit economics metrics
    merged["CostPerUser"] = merged["DailyEffectiveCost"] / merged["DailyActiveUsers"].replace(0, pd.NA)
    merged["CostPer1kRequests"] = (merged["DailyEffectiveCost"] / merged["ApiRequests"].replace(0, pd.NA)) * 1000

    # Feature matrix for anomaly detection
    features = merged[["DailyEffectiveCost", "DailyActiveUsers", "ApiRequests", "CostPerUser"]].fillna(0)

    model = IsolationForest(
        n_estimators=100,
        contamination=0.1,  # flag top ~10% most unusual days
        random_state=42,
    )
    merged["AnomalyFlag"] = model.fit_predict(features)  # -1 = anomaly, 1 = normal
    merged["AnomalyScore"] = model.decision_function(features)
    merged["IsAnomaly"] = merged["AnomalyFlag"] == -1

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    merged.to_parquet(OUTPUT_PATH, index=False, compression="snappy")

    anomaly_count = int(merged["IsAnomaly"].sum())
    print(f"Processed {len(merged)} billing dates.")
    print(f"Detected {anomaly_count} anomalous day(s).")
    print(f"Saved anomaly dataset to: {OUTPUT_PATH}")

    if anomaly_count > 0:
        print("\nFlagged dates:")
        print(
            merged.loc[
                merged["IsAnomaly"],
                ["UsageDate", "DailyEffectiveCost", "DailyActiveUsers", "CostPerUser", "AnomalyScore"],
            ].to_string(index=False)
        )

    return merged


if __name__ == "__main__":
    detect_spend_anomalies()