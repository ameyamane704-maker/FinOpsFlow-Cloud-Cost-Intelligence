
"""
FinOpsFlow - Null Handler
-------------------------
Audits and safely handles missing values in the
FOCUS-shaped multi-cloud billing dataset.

Design principles:
1. Never replace missing costs with zero automatically.
2. Preserve missing commitment information.
3. Preserve missing AvailabilityZone and ResourceName.
4. Validate Tags without inventing tag values.
5. Produce a missing-value quality report.
"""

import json
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# Columns requiring special attention

COMMITMENT_COLUMNS = [
    "CommitmentDiscountCategory",
    "CommitmentDiscountId",
    "CommitmentDiscountName",
    "CommitmentDiscountStatus",
    "CommitmentDiscountType",
]

RESOURCE_COLUMNS = [
    "AvailabilityZone",
    "ResourceName",
    "ResourceType",
]

IMPORTANT_COLUMNS = [
    "BilledCost",
    "EffectiveCost",
    "ListCost",
    "ProviderName",
    "BillingCurrency",
    "Tags",
]


# --------------------------------------------------
# Missing value audit


def audit_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate missing count and percentage for each column.
    """

    total_rows = len(df)

    report = pd.DataFrame({
        "column": df.columns,
        "missing_count": df.isna().sum().values,
    })

    if total_rows:
        report["missing_percentage"] = (
            report["missing_count"] / total_rows
        ) * 100
    else:
        report["missing_percentage"] = 0.0

    report["present_count"] = (
        total_rows - report["missing_count"]
    )

    report["treatment"] = report["column"].apply(
        get_treatment
    )

    return report.sort_values(
        by="missing_percentage",
        ascending=False
    ).reset_index(drop=True)


# --------------------------------------------------
# Treatment policy

def get_treatment(column: str) -> str:
    """
    Explain how each column should be treated.
    """

    if column in COMMITMENT_COLUMNS:
        return "Preserve null - commitment information unavailable"

    if column == "AvailabilityZone":
        return "Preserve null - zone may not apply"

    if column in RESOURCE_COLUMNS:
        return "Preserve null - resource metadata unavailable"

    if column == "Tags":
        return "Validate JSON - preserve missing tags"

    if column in IMPORTANT_COLUMNS:
        return "Preserve null - important billing information"

    return "Preserve original value - no automatic imputation"


# --------------------------------------------------
# Tags validation

def validate_tags(value):
    """
    Validate a Tags value.

    Returns:
        normalized_value
        status

    Missing values remain missing.
    Valid JSON is compactly serialized.
    Invalid JSON is preserved as text.
    """

    if pd.isna(value):
        return pd.NA, "missing"

    if isinstance(value, dict):
        return (
            json.dumps(value, separators=(",", ":")),
            "valid"
        )

    if isinstance(value, list):
        return (
            json.dumps(value, separators=(",", ":")),
            "valid"
        )

    raw_value = str(value).strip()

    if not raw_value:
        return pd.NA, "empty"

    try:
        parsed = json.loads(raw_value)

        return (
            json.dumps(parsed, separators=(",", ":")),
            "valid"
        )

    except (json.JSONDecodeError, TypeError):
        return raw_value, "invalid"


def process_tags(df: pd.DataFrame) -> pd.DataFrame:
    """
    Validate Tags and create a TagsStatus column.

    The original missingness is preserved.
    """

    df = df.copy()

    if "Tags" not in df.columns:
        return df

    results = df["Tags"].apply(validate_tags)

    df["Tags"] = results.apply(lambda x: x[0])
    df["TagsStatus"] = results.apply(lambda x: x[1])

    return df


# --------------------------------------------------
# Commitment information status


def add_commitment_status(
    df: pd.DataFrame
) -> pd.DataFrame:
    """
    Classify commitment information availability.

    This does not infer that a missing commitment
    field means zero commitment usage or zero savings.
    """

    df = df.copy()

    available_columns = [
        col for col in COMMITMENT_COLUMNS
        if col in df.columns
    ]

    if not available_columns:
        return df

    has_commitment_data = (
        df[available_columns]
        .notna()
        .any(axis=1)
    )

    df["CommitmentDataStatus"] = (
        has_commitment_data.map({
            True: "Available",
            False: "Unavailable"
        })
    )

    return df


# --------------------------------------------------
# Resource metadata status


def add_resource_metadata_status(
    df: pd.DataFrame
) -> pd.DataFrame:
    """
    Classify resource metadata completeness.
    """

    df = df.copy()

    available_columns = [
        col for col in RESOURCE_COLUMNS
        if col in df.columns
    ]

    if not available_columns:
        return df

    has_resource_data = (
        df[available_columns]
        .notna()
        .any(axis=1)
    )

    df["ResourceMetadataStatus"] = (
        has_resource_data.map({
            True: "Partially or fully available",
            False: "Unavailable"
        })
    )

    return df


# --------------------------------------------------
# Main null handling function
# --------------------------------------------------

def handle_nulls(
    df: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Apply safe null-handling rules.

    Returns:
        cleaned_df
        missing_report
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    cleaned_df = df.copy()

    # Audit before processing.
    missing_report = audit_missing_values(cleaned_df)

    # Validate tags without filling missing values.
    cleaned_df = process_tags(cleaned_df)

    # Add explicit metadata availability indicators.
    cleaned_df = add_commitment_status(cleaned_df)
    cleaned_df = add_resource_metadata_status(cleaned_df)

    return cleaned_df, missing_report


# --------------------------------------------------
# CSV processing
# --------------------------------------------------

def process_csv(
    input_path: str,
    output_path: str,
    report_path: str
):
    """
    Read mapped CSV, handle nulls, and save outputs.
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

    df = pd.read_csv(
        input_file,
        low_memory=False
    )

    cleaned_df, missing_report = handle_nulls(df)

    cleaned_df.to_csv(
        output_file,
        index=False
    )

    missing_report.to_csv(
        report_file,
        index=False
    )

    print("\nNull handling completed.")
    print(f"Rows processed: {len(cleaned_df)}")
    print(f"Columns after processing: {len(cleaned_df.columns)}")

    print("\nTop missing columns:")
    print(missing_report.head(10).to_string(index=False))

    print(f"\nCleaned data: {output_file}")
    print(f"Missing report: {report_file}")

    return cleaned_df, missing_report


# --------------------------------------------------
# Direct execution
# --------------------------------------------------

if __name__ == "__main__":

    process_csv(
        input_path="data/focus/finops_focus.csv",
        output_path="data/processed/finops_cleaned.csv",
        report_path="reports/missing_values_report.csv"
    )
