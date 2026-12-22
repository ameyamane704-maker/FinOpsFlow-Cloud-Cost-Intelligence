from pathlib import Path
import duckdb

PROJECT_DIR = Path(__file__).resolve().parents[1]

DB_PATH = PROJECT_DIR / "database" / "finops_test.duckdb"
TELEMETRY_PATH = PROJECT_DIR / "Data" / "parquet" / "daily_telemetry.parquet"
SQL_PATH = PROJECT_DIR / "sql" / "unit_economics.sql"


def main():
    for path in [DB_PATH, TELEMETRY_PATH, SQL_PATH]:
        if not path.exists():
            raise FileNotFoundError(f"Required file not found: {path}")

    con = duckdb.connect(str(DB_PATH))

    try:
        print("\nLoading daily telemetry data...")

        con.execute("""
            CREATE OR REPLACE TABLE telemetry_raw AS
            SELECT *
            FROM read_parquet(?)
        """, [str(TELEMETRY_PATH)])

        telemetry_count = con.execute(
            "SELECT COUNT(*) FROM telemetry_raw"
        ).fetchone()[0]

        print(f"Telemetry records loaded: {telemetry_count}")

        print("\nExecuting unit economics SQL...")
        sql_code = SQL_PATH.read_text(encoding="utf-8-sig")
        con.execute(sql_code)

        queries = [
            (
                "DAILY UNIT ECONOMICS",
                "SELECT * FROM analytics.daily_unit_economics ORDER BY UsageDate"
            ),
            (
                "TOP 10 SERVICES BY COST",
                "SELECT * FROM analytics.top_services_by_cost ORDER BY TotalEffectiveCost DESC"
            ),
            (
                "PROVIDER COST BREAKDOWN",
                "SELECT * FROM analytics.provider_cost_breakdown ORDER BY TotalEffectiveCost DESC"
            )
        ]

        for title, query in queries:
            print(f"\n{'=' * 60}")
            print(title)
            print('=' * 60)
            print(con.execute(query).fetchdf().to_string(index=False))

        print("\nUnit economics analysis completed successfully.")

    finally:
        con.close()


if __name__ == "__main__":
    main()
