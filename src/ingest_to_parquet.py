import os
import pandas as pd

# 1. Define input and output paths
RAW_CSV_PATH = os.path.join("data", "raw", "finops billing data.csv")
PARQUET_OUT_PATH = os.path.join("data", "parquet", "finops_clean.parquet")


def ingest_and_standardize(csv_path: str, parquet_path: str) -> None:
    print(f"Reading raw FOCUS billing data from: {csv_path}")

    # 2. Read CSV while forcing IDs to string so 12-digit IDs don't turn into scientific notation (1.23E+12)
    dtype_overrides = {
        "BillingAccountId": str,
        "SubAccountId": str,
        "ResourceId": str,
        "SkuId": str,
        "SkuPriceId": str,
        "CommitmentDiscountId": str,
        "Id": str,
    }
    df = pd.read_csv(csv_path, dtype=dtype_overrides, low_memory=False)
    print(f"Loaded {len(df):,} rows and {len(df.columns)} columns.")

    # 3. Standardize inconsistent capitalization in categorical columns (e.g., 'usage' -> 'Usage')
    if "ChargeCategory" in df.columns:
        df["ChargeCategory"] = df["ChargeCategory"].astype(str).str.strip().str.title()

    if "ProviderName" in df.columns:
        df["ProviderName"] = df["ProviderName"].astype(str).str.strip()

    # 4. Standardize timestamp columns into proper datetime format
    date_columns = [
        "BillingPeriodStart",
        "BillingPeriodEnd",
        "ChargePeriodStart",
        "ChargePeriodEnd",
    ]
    for col in date_columns:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], format="%d-%m-%Y %H.%M", errors="coerce")
    # 5. Apply FinOps domain defaults for expected NULL columns
    null_fill_rules = {
        "ChargeClass": "Standard",
        "AvailabilityZone": "Regional / Global",
        "ResourceName": "Unassigned",
        "ResourceType": "Unassigned",
        "Tags": "Untagged",
        "RegionId": "Global",
        "RegionName": "Global",
        "ServiceCategory": "Other",
        "CommitmentDiscountCategory": "None / On-Demand",
        "CommitmentDiscountId": "None",
        "CommitmentDiscountName": "None",
        "CommitmentDiscountStatus": "Unused",
        "CommitmentDiscountType": "On-Demand",
    }
    df.fillna(value=null_fill_rules, inplace=True)

    # 6. Ensure output directory exists and export to compressed Apache Parquet
    os.makedirs(os.path.dirname(parquet_path), exist_ok=True)
    df.to_parquet(parquet_path, engine="pyarrow", compression="snappy", index=False)

    csv_size_mb = os.path.getsize(csv_path) / (1024 * 1024)
    parquet_size_mb = os.path.getsize(parquet_path) / (1024 * 1024)
    print(f"Saved Parquet file to: {parquet_path}")
    print(f"Storage optimization: {csv_size_mb:.2f} MB (CSV) -> {parquet_size_mb:.2f} MB (Parquet)")
    print(f"Total EffectiveCost: ${df['EffectiveCost'].sum():,.2f}")


if __name__ == "__main__":
    ingest_and_standardize(RAW_CSV_PATH, PARQUET_OUT_PATH)