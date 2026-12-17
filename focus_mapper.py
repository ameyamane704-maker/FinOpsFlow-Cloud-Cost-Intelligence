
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
