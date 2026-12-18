
import duckdb
import time
from pathlib import Path
import statistics

# Project directory
PROJECT_DIR = Path(__file__).resolve().parent.parent

# Existing DuckDB database
DATABASE_PATH = PROJECT_DIR / "database" / "finops.duckdb"

if not DATABASE_PATH.exists():
    raise FileNotFoundError(
        f"DuckDB database not found: {DATABASE_PATH}"
    )

# Connect to existing database
con = duckdb.connect(str(DATABASE_PATH), read_only=True)

# Analytical queries
queries = {
    "Total Billing Records": """
        SELECT COUNT(*)
        FROM billing_raw
    """,

    "Provider Spend Analysis": """
        SELECT
            ProviderName,
            SUM(BilledCost) AS total_billed_cost,
            SUM(EffectiveCost) AS total_effective_cost
        FROM analytics.cloud_billing
        GROUP BY ProviderName
    """,

    "Service Spend Analysis": """
    SELECT
        ProviderName,
        ServiceName,
        SUM(BilledCost) AS total_billed_cost
    FROM analytics.cloud_billing
    GROUP BY ProviderName, ServiceName
""",

    "Account Spend Analysis": """
    SELECT
        ProviderName,
        BillingAccountId,
        BillingAccountName,
        SUM(BilledCost) AS total_billed_cost,
        SUM(EffectiveCost) AS total_effective_cost
    FROM analytics.cloud_billing
    GROUP BY
        ProviderName,
        BillingAccountId,
        BillingAccountName
"""
}

# Benchmark settings
WARMUP_RUNS = 1
BENCHMARK_RUNS = 5

print("=" * 60)
print("FINOPSFLOW - DUCKDB QUERY BENCHMARKING")
print("=" * 60)

results = []

for query_name, query in queries.items():

    # Warm-up execution
    for _ in range(WARMUP_RUNS):
        con.execute(query).fetchall()

    # Measure execution time
    execution_times = []

    for _ in range(BENCHMARK_RUNS):
        start_time = time.perf_counter()

        con.execute(query).fetchall()

        end_time = time.perf_counter()
        execution_times.append(end_time - start_time)

    average_time = statistics.mean(execution_times)
    minimum_time = min(execution_times)
    maximum_time = max(execution_times)

    results.append({
        "Query": query_name,
        "Average (seconds)": average_time,
        "Minimum (seconds)": minimum_time,
        "Maximum (seconds)": maximum_time
    })

    print(f"\nQuery: {query_name}")
    print(f"Average time: {average_time:.6f} seconds")
    print(f"Minimum time: {minimum_time:.6f} seconds")
    print(f"Maximum time: {maximum_time:.6f} seconds")

    if average_time < 1:
        print("Status: Sub-second")
    else:
        print("Status: Above one second")

print("\n" + "=" * 60)
print("BENCHMARK SUMMARY")
print("=" * 60)

for result in results:
    print(
        f"{result['Query']}: "
        f"{result['Average (seconds)']:.6f} seconds"
    )

con.close()

print("\nBenchmarking completed!")