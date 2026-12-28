from pathlib import Path
import duckdb


SQL_FILE = Path("sql/provider_drilldown.sql")
OUTPUT_DIR = Path("data/analytics")


def run_queries() -> None:
    if not SQL_FILE.exists():
        raise FileNotFoundError(f"SQL file not found: {SQL_FILE}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    raw_sql = SQL_FILE.read_text(encoding="utf-8")

    # Split statements and ignore empty/comment-only chunks
    statements = [stmt.strip() for stmt in raw_sql.split(";") if stmt.strip()]

    con = duckdb.connect()

    if len(statements) >= 1:
        print("\n=== Query 1: Provider Cost & Credit Summary ===")
        provider_df = con.execute(statements[0]).df()
        print(provider_df.to_string(index=False))
        provider_out = OUTPUT_DIR / "provider_summary.csv"
        provider_df.to_csv(provider_out, index=False)
        print(f"Saved -> {provider_out}")

    if len(statements) >= 2:
        print("\n=== Query 2: Top 10 Costly Services ===")
        services_df = con.execute(statements[1]).df()
        print(services_df.to_string(index=False))
        services_out = OUTPUT_DIR / "top_services.csv"
        services_df.to_csv(services_out, index=False)
        print(f"Saved -> {services_out}")

    con.close()


if __name__ == "__main__":
    run_queries()