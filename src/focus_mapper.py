
"""
FinOpsFlow - FOCUS Mapper
-------------------------
Validates and standardizes the uploaded FOCUS-shaped billing dataset.

Important:
- Original source columns are preserved.
- Provider names are normalized conservatively.
- Missing values are not automatically fabricated.
- This module does not claim full FOCUS specification compliance.
"""

from pathlib import Path
import argparse
import json

import pandas as pd


# --------------------------------------------------
# Configuration
# --------------------------------------------------

EXPECTED_COLUMNS = [
    "AvailabilityZone",
    "BilledCost",
    "BillingAccountId",
    "BillingAccountName",
    "BillingCurrency",
    "BillingPeriodEnd",
    "BillingPeriodStart",
    "ChargeCategory",
    "ChargeClass",
    "ChargeDescription",
    "ChargeFrequency",
    "ChargePeriodEnd",
    "ChargePeriodStart",
    "CommitmentDiscountCategory",
    "CommitmentDiscountId",
    "CommitmentDiscountName",
    "CommitmentDiscountStatus",
    "CommitmentDiscountType",
    "ConsumedQuantity",
    "ConsumedUnit",
    "ContractedCost",
    "ContractedUnitPrice",
    "EffectiveCost",
    "InvoiceIssuerName",
    "ListCost",
    "ListUnitPrice",
    "PricingCategory",
    "PricingQuantity",
    "PricingUnit",
    "ProviderName",
    "PublisherName",
    "RegionId",
    "RegionName",
    "ResourceId",
    "ResourceName",
    "ResourceType",
    "ServiceCategory",
    "Id",
    "ServiceName",
    "SkuId",
    "SkuPriceId",
    "SubAccountId",
    "SubAccountName",
    "Tags",
]


# Preserve the four provider labels used in this dataset.
PROVIDER_ALIASES = {
    "aws": "AWS",
    "amazon web services": "AWS",
    "microsoft": "Microsoft",
    "azure": "Microsoft",
    "google cloud": "Google Cloud",
    "gcp": "Google Cloud",
    "oracle": "Oracle",
}


DATE_COLUMNS = [
    "BillingPeriodStart",
    "BillingPeriodEnd",
    "ChargePeriodStart",
    "ChargePeriodEnd",
]

NUMERIC_COLUMNS = [
    "BilledCost",
    "ConsumedQuantity",
    "ContractedCost",
    "ContractedUnitPrice",
    "EffectiveCost",
    "ListCost",
    "ListUnitPrice",
    "PricingQuantity",
]
def _is_missing(value):
    """Treat CSV null markers and empty strings as missing."""
    if pd.isna(value):
        return True
    return str(value).strip().casefold() in {"", "null", "none", "nan"}


def calculate_savings_and_flags(df: pd.DataFrame) -> pd.DataFrame:
    """Add row-level savings, discount, tag, and on-demand indicators.

    Savings are ListCost minus EffectiveCost. Discount percentage is only
    calculated when ListCost is positive. On-demand is flagged from explicit
    pricing category values or uncommitted Standard/Usage rows; commitment
    metadata prevents those rows from being labeled on-demand.
    """
    df = df.copy()
    list_cost = (pd.to_numeric(df["ListCost"], errors="coerce")
                 if "ListCost" in df else pd.Series(float("nan"), index=df.index))
    effective_cost = (pd.to_numeric(df["EffectiveCost"], errors="coerce")
                      if "EffectiveCost" in df else pd.Series(float("nan"), index=df.index))
    df["Savings"] = list_cost - effective_cost
    df["DiscountPercent"] = (df["Savings"] / list_cost.where(list_cost > 0)) * 100
    df["IsDiscounted"] = df["Savings"].gt(0).fillna(False)

    if "Tags" in df.columns:
        def has_tags(value):
            if _is_missing(value):
                return False
            if isinstance(value, dict):
                return any(not _is_missing(v) for v in value.values())
            text = str(value).strip()
            if text in {"{}", "[]"}:
                return False
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    return any(not _is_missing(v) for v in parsed.values())
                if isinstance(parsed, (list, str)):
                    return bool(parsed)
            except (TypeError, ValueError):
                pass
            return True
        df["IsUntagged"] = ~df["Tags"].apply(has_tags)
    else:
        df["IsUntagged"] = True

    pricing = df["PricingCategory"].astype("string").str.strip().str.casefold() if "PricingCategory" in df else pd.Series("", index=df.index)
    frequency = df["ChargeFrequency"].astype("string").str.strip().str.casefold() if "ChargeFrequency" in df else pd.Series("", index=df.index)
    category = df["ChargeCategory"].astype("string").str.strip().str.casefold() if "ChargeCategory" in df else pd.Series("", index=df.index)
    explicit_ondemand = pricing.isin({"ondemand", "on-demand", "on demand", "pay-as-you-go", "pay as you go"})
    standard_usage = pricing.eq("standard") & (frequency.isin({"usage-based", "usage based"}) | category.eq("usage"))
    has_commitment = pd.Series(False, index=df.index)
    for column in ("CommitmentDiscountId", "CommitmentDiscountCategory", "CommitmentDiscountType"):
        if column in df.columns:
            has_commitment |= ~df[column].apply(_is_missing)
    df["IsOnDemand"] = explicit_ondemand | (standard_usage & ~has_commitment)
    return df
# --------------------------------------------------
# Schema validation
# --------------------------------------------------

def validate_schema(df: pd.DataFrame) -> dict:
    """
    Compare the input dataset with the expected 44-column schema.
    Extra columns are allowed and are preserved.
    """

    actual_columns = set(df.columns)
    expected_columns = set(EXPECTED_COLUMNS)

    missing_columns = sorted(expected_columns - actual_columns)
    extra_columns = sorted(actual_columns - expected_columns)

    return {
        "valid": len(missing_columns) == 0,
        "expected_column_count": len(EXPECTED_COLUMNS),
        "actual_column_count": len(df.columns),
        "missing_columns": missing_columns,
        "extra_columns": extra_columns,
    }


# --------------------------------------------------
# Provider normalization
# --------------------------------------------------

def normalize_provider(value):
    """
    Normalize known provider aliases.

    Unknown provider values are preserved rather than discarded.
    """

    if pd.isna(value):
        return pd.NA

    cleaned = str(value).strip()

    if not cleaned:
        return pd.NA

    key = cleaned.casefold()

    return PROVIDER_ALIASES.get(key, cleaned)


def normalize_providers(df: pd.DataFrame) -> pd.DataFrame:
    """
    Standardize ProviderName while retaining every provider.
    """

    if "ProviderName" not in df.columns:
        raise ValueError("ProviderName column is missing.")

    df = df.copy()

    df["ProviderName"] = df["ProviderName"].apply(
        normalize_provider
    )

    return df

# --------------------------------------------------
# Data type normalization
# --------------------------------------------------

def normalize_dates(df: pd.DataFrame) -> pd.DataFrame:
    """
    Parse date columns.

    The uploaded dataset uses values such as:
    01-09-2024 0.00

    This represents day-month-year and hour.minute.
    Invalid values become NaT and are reported.
    """

    df = df.copy()

    for column in DATE_COLUMNS:
        if column not in df.columns:
            continue

        df[column] = pd.to_datetime(
            df[column],
            format="%d-%m-%Y %H.%M",
            errors="coerce"
        )

    return df


def normalize_numeric_columns(
    df: pd.DataFrame
) -> pd.DataFrame:
    """
    Convert numeric fields safely.

    Invalid numeric values become NaN.
    No missing numeric values are replaced with zero.
    """

    df = df.copy()

    for column in NUMERIC_COLUMNS:
        if column not in df.columns:
            continue

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    return df
# --------------------------------------------------
# Data quality report
# --------------------------------------------------

def generate_quality_report(
    df: pd.DataFrame,
    schema_report: dict
) -> dict:
    """
    Generate a report describing the mapped dataset.
    """

    provider_counts = (
        df["ProviderName"]
        .value_counts(dropna=False)
        .to_dict()
        if "ProviderName" in df.columns
        else {}
    )

    missing_values = (
        df.isna()
        .sum()
        .to_dict()
    )

    duplicate_rows = int(df.duplicated().sum())

    duplicate_ids = None

    if "Id" in df.columns:
        duplicate_ids = int(
            df["Id"].duplicated().sum()
        )

    savings_summary = {}
    if {"BillingCurrency", "ListCost", "EffectiveCost", "Savings"}.issubset(df.columns):
        for currency, group in df.groupby("BillingCurrency", dropna=False):
            savings_summary[str(currency)] = {
                "list_cost": float(group["ListCost"].sum(min_count=1)) if group["ListCost"].notna().any() else None,
                "effective_cost": float(group["EffectiveCost"].sum(min_count=1)) if group["EffectiveCost"].notna().any() else None,
                "savings": float(group["Savings"].sum(min_count=1)) if group["Savings"].notna().any() else None,
                "discounted_rows": int(group["IsDiscounted"].sum()),
            }

    return {
        "row_count": int(len(df)),
        "spend_flags": {
            "untagged_rows": int(df["IsUntagged"].sum()) if "IsUntagged" in df else None,
            "on_demand_rows": int(df["IsOnDemand"].sum()) if "IsOnDemand" in df else None,
            "untagged_effective_cost_by_currency": (
                {str(k): float(v) for k, v in df[df["IsUntagged"]].groupby("BillingCurrency")["EffectiveCost"].sum().items()}
                if {"IsUntagged", "BillingCurrency", "EffectiveCost"}.issubset(df.columns) else {}
            ),
            "on_demand_effective_cost_by_currency": (
                {str(k): float(v) for k, v in df[df["IsOnDemand"]].groupby("BillingCurrency")["EffectiveCost"].sum().items()}
                if {"IsOnDemand", "BillingCurrency", "EffectiveCost"}.issubset(df.columns) else {}
            ),
        },
        "savings_by_currency": savings_summary,
        "column_count": int(len(df.columns)),
        "schema": schema_report,
        "provider_counts": {
            str(key): int(value)
            for key, value in provider_counts.items()
        },
        "missing_values": {
            key: int(value)
            for key, value in missing_values.items()
        },
        "duplicate_rows": duplicate_rows,
        "duplicate_ids": duplicate_ids,
        "currency_counts": (
            df["BillingCurrency"]
            .value_counts(dropna=False)
            .to_dict()
            if "BillingCurrency" in df.columns
            else {}
        ),
    }


# --------------------------------------------------
# Main mapping function
# --------------------------------------------------

def map_focus_dataframe(
    df: pd.DataFrame,
    strict: bool = True
):
    """
    Validate and standardize a FOCUS-shaped DataFrame.

    Returns:
        mapped_df: standardized DataFrame
        report: data quality report
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    df = df.copy()

    schema_report = validate_schema(df)

    if strict and not schema_report["valid"]:
        raise ValueError(
            "Dataset is missing expected columns: "
            + ", ".join(schema_report["missing_columns"])
        )

    # Standardize known provider names.
    df = normalize_providers(df)

    # Normalize date and numeric data types.
    df = normalize_dates(df)
    df = normalize_numeric_columns(df)
    df = calculate_savings_and_flags(df)

    # Preserve all original columns and append derived analysis columns.
    report = generate_quality_report(
        df,
        schema_report
    )

    return df, report


# --------------------------------------------------
# CSV processing
# --------------------------------------------------

def process_csv(
    input_path: str,
    output_path: str,
    report_path: str,
    strict: bool = True
):
    """
    Read CSV, map data, save processed CSV and JSON report.
    """

    input_file = Path(input_path)
    output_file = Path(output_path)
    report_file = Path(report_path)

    if not input_file.exists():
        raise FileNotFoundError(
            f"Input file not found: {input_file}"
        )

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    report_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    raw_df = pd.read_csv(
        input_file,
        low_memory=False
    )

    mapped_df, report = map_focus_dataframe(
        raw_df,
        strict=strict
    )

    mapped_df.to_csv(
        output_file,
        index=False
    )

    with open(
        report_file,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            report,
            file,
            indent=4,
            default=str
        )

    print("\nFOCUS mapping completed.")
    print(f"Input rows: {len(raw_df)}")
    print(f"Output rows: {len(mapped_df)}")
    print(f"Output columns: {len(mapped_df.columns)}")
    print(f"Processed CSV: {output_file}")
    print(f"Quality report: {report_file}")

    print("\nProvider distribution:")

    print(
        mapped_df["ProviderName"]
        .value_counts(dropna=False)
    )

    return mapped_df, report


# --------------------------------------------------
# Command-line execution
# --------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="FinOpsFlow FOCUS mapper"
    )

    parser.add_argument(
        "--input",
        default="data/raw/finops billing data (1).csv"
    )

    parser.add_argument(
        "--output",
        default="data/focus/finops_focus.csv"
    )

    parser.add_argument(
        "--report",
        default="reports/focus_quality_report.json"
    )

    parser.add_argument(
        "--allow-missing-columns",
        action="store_true"
    )

    args = parser.parse_args()

    process_csv(
        input_path=args.input,
        output_path=args.output,
        report_path=args.report,
        strict=not args.allow_missing_columns
    )
