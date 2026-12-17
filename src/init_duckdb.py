import duckdb
from pathlib import Path

# Find the project directory
PROJECT_DIR = Path(__file__).resolve().parent.parent

# Dataset location
DATASET_PATH = PROJECT_DIR / "Data" / "raw" / "focus_sample_100000.csv"

# Check whether the dataset exists
if not DATASET_PATH.exists():
    raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

# Connect to DuckDB
DATABASE_DIR = PROJECT_DIR / "database"
DATABASE_DIR.mkdir(exist_ok=True)

con = duckdb.connect(str(DATABASE_DIR / "finops.duckdb"))

# Load the actual billing dataset
con.execute("""
    CREATE OR REPLACE TABLE billing_raw AS
    SELECT *
    FROM read_csv_auto(?, header = true,sample_size = -1,
    nullstr = 'NULL')
""", [str(DATASET_PATH)])

# Display dataset information
print("Dataset loaded successfully!")

print("\nTotal records:")
print(con.execute("SELECT COUNT(*) FROM billing_raw").fetchone()[0])

print("\nTotal columns:")
print(len(con.execute("DESCRIBE billing_raw").fetchall()))

print("\nProvider-wise records:")
print(con.execute("""
    SELECT ProviderName, COUNT(*) AS total_records
    FROM billing_raw
    GROUP BY ProviderName
    ORDER BY total_records DESC
""").fetchdf())

# Execute OLAP setup SQL file
SQL_FILE = PROJECT_DIR / "sql" / "olap_setup.sql"

sql_script = SQL_FILE.read_text(encoding="utf-8")
con.execute(sql_script)

print("\nProvider Spend Summary:")
print(con.execute("""
    SELECT * FROM analytics.provider_spend
    ORDER BY total_billed_cost DESC
""").fetchdf())

print("\nService Spend Summary:")
print(con.execute("""
    SELECT * FROM analytics.service_spend
    LIMIT 10
""").fetchdf())

con.close()