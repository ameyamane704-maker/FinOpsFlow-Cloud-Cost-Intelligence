from pathlib import Path
import duckdb

PROJECT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_DIR / "database" / "finops_test.duckdb"


def validate_overall_spend(con):
    print("\n1. VALIDATING OVERALL MONTHLY SPEND")

    result = con.execute("""
        SELECT
            (SELECT COUNT(*) FROM analytics.cloud_billing),
            (SELECT SUM(total_records)
             FROM analytics.monthly_overall_spend),
            (SELECT ROUND(SUM(EffectiveCost), 2)
             FROM analytics.cloud_billing),
            (SELECT ROUND(SUM(total_effective_cost), 2)
             FROM analytics.monthly_overall_spend)
    """).fetchone()

    billing_records, monthly_records, billing_cost, monthly_cost = result

    print(f"Billing records: {billing_records}")
    print(f"Monthly records: {monthly_records}")
    print(f"Billing EffectiveCost: {billing_cost}")
    print(f"Monthly EffectiveCost: {monthly_cost}")

    if billing_records != monthly_records or billing_cost != monthly_cost:
        raise ValueError("Overall monthly validation failed.")

    print("Overall monthly validation passed.")


def validate_provider_spend(con):
    print("\n2. VALIDATING PROVIDER-WISE MONTHLY SPEND")

    mismatches = con.execute("""
        WITH billing AS (
            SELECT
                ProviderName,
                COUNT(*) AS record_count,
                ROUND(SUM(EffectiveCost), 2) AS total_cost
            FROM analytics.cloud_billing
            GROUP BY ProviderName
        ),
        monthly AS (
            SELECT
                ProviderName,
                SUM(total_records) AS record_count,
                ROUND(SUM(total_effective_cost), 2) AS total_cost
            FROM analytics.monthly_provider_trends
            GROUP BY ProviderName
        )
        SELECT *
        FROM billing b
        FULL OUTER JOIN monthly m
            ON b.ProviderName = m.ProviderName
        WHERE b.record_count IS DISTINCT FROM m.record_count
           OR b.total_cost IS DISTINCT FROM m.total_cost
           OR b.ProviderName IS NULL
           OR m.ProviderName IS NULL
    """).fetchdf()

    if not mismatches.empty:
        print(mismatches.to_string(index=False))
        raise ValueError("Provider-wise monthly validation failed.")

    print("All provider-wise monthly totals match.")
    print("Provider-wise monthly validation passed.")


def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    con = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        validate_overall_spend(con)
        validate_provider_spend(con)

        print("\nAll monthly spend validations passed successfully.")

    finally:
        con.close()


if __name__ == "__main__":
    main()