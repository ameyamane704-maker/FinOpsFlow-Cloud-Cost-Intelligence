import os
import numpy as np
import pandas as pd

# 1. Define input billing Parquet path and output telemetry Parquet path
CLEAN_BILLING_PATH = os.path.join("data", "parquet", "finops_clean.parquet")
TELEMETRY_OUT_PATH = os.path.join("data", "parquet", "daily_telemetry.parquet")


def generate_telemetry_and_unit_economics(billing_parquet_path: str, telemetry_out_path: str) -> None:
    print(f"Loading cleaned FOCUS billing data from: {billing_parquet_path}")
    df = pd.read_parquet(billing_parquet_path)

    # 2. Extract the exact date range from ChargePeriodStart so telemetry aligns 1-to-1 with billing days
    df["UsageDate"] = pd.to_datetime(df["ChargePeriodStart"]).dt.date
    unique_dates = sorted(df["UsageDate"].dropna().unique())
    print(f"Found {len(unique_dates)} distinct billing dates ({unique_dates[0]} to {unique_dates[-1]}).")

    # 3. Generate realistic, reproducible Daily Active Users (DAU) & API request telemetry per day
    rng = np.random.default_rng(seed=42)
    telemetry_rows = []

    for idx, current_date in enumerate(unique_dates):
        # Simulate organic user growth over time plus realistic weekday/weekend variation
        base_dau = 1200 + (idx * 12)
        is_weekend = pd.Timestamp(current_date).weekday() >= 5
        weekend_factor = 0.78 if is_weekend else 1.0

        daily_active_users = int(rng.normal(loc=base_dau * weekend_factor, scale=45))
        daily_active_users = max(daily_active_users, 500)  # Floor to prevent division-by-zero

        api_requests = int(daily_active_users * rng.uniform(38.0, 52.0))

        telemetry_rows.append(
            {
                "UsageDate": current_date,
                "DailyActiveUsers": daily_active_users,
                "ApiRequests": api_requests,
            }
        )

    telemetry_df = pd.DataFrame(telemetry_rows)

    # 4. Save telemetry table to Apache Parquet for Jaya-prakash's DuckDB SQL joins
    os.makedirs(os.path.dirname(telemetry_out_path), exist_ok=True)
    telemetry_df.to_parquet(telemetry_out_path, engine="pyarrow", compression="snappy", index=False)
    print(f"Saved telemetry Parquet to: {telemetry_out_path} ({len(telemetry_df)} daily records).")

    # 5. Preview Unit Economics: Join daily EffectiveCost with DailyActiveUsers to compute CostPerUser
    daily_spend = df.groupby("UsageDate", as_index=False)["EffectiveCost"].sum()
    unit_econ_df = pd.merge(daily_spend, telemetry_df, on="UsageDate", how="inner")
    unit_econ_df["CostPerUser"] = unit_econ_df["EffectiveCost"] / unit_econ_df["DailyActiveUsers"]
    unit_econ_df["CostPer1kRequests"] = (unit_econ_df["EffectiveCost"] / unit_econ_df["ApiRequests"]) * 1000

    print("\n--- Unit Economics Summary ---")
    print(f"Average Daily Active Users (DAU): {unit_econ_df['DailyActiveUsers'].mean():,.0f}")
    print(f"Average Cost per Active User:     ${unit_econ_df['CostPerUser'].mean():.4f}")
    print(f"Average Cost per 1,000 API Calls: ${unit_econ_df['CostPer1kRequests'].mean():.4f}")


if __name__ == "__main__":
    generate_telemetry_and_unit_economics(CLEAN_BILLING_PATH, TELEMETRY_OUT_PATH)