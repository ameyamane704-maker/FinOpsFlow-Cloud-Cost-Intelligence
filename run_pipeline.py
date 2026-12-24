import subprocess
import sys
import time
from pathlib import Path

STEPS = [
    ("Data Ingestion (CSV -> Parquet)", "src/ingest_to_parquet.py", "data/parquet/finops_clean.parquet"),
    ("Telemetry Generation", "src/generate_telemetry.py", "data/parquet/daily_telemetry.parquet"),
    ("Anomaly Detection (IsolationForest)", "src/anomaly_detector.py", "data/parquet/daily_anomalies.parquet"),
    ("KPI Summary Export", "src/export_kpis.py", "data/kpis_summary.json"),
]


def run_step(label: str, script_path: str, expected_output: str) -> None:
    script = Path(script_path)
    if not script.exists():
        raise FileNotFoundError(f"Missing script: {script_path}")

    print(f"\n{'=' * 60}")
    print(f"Running: {label} ({script_path})")
    print(f"{'=' * 60}")

    start = time.time()
    result = subprocess.run([sys.executable, str(script)], check=False)
    elapsed = time.time() - start

    if result.returncode != 0:
        raise RuntimeError(f"Step failed: {label} (exit code {result.returncode})")

    out_file = Path(expected_output)
    if not out_file.exists():
        raise FileNotFoundError(f"Expected output not created: {expected_output}")

    print(f"[OK] {label} finished in {elapsed:.2f}s -> {expected_output}")


def main() -> None:
    total_start = time.time()
    print("Starting FinOpsFlow End-to-End Pipeline...")

    for label, script_path, expected_output in STEPS:
        run_step(label, script_path, expected_output)

    total_elapsed = time.time() - total_start
    print(f"\n{'=' * 60}")
    print(f"All {len(STEPS)} pipeline steps completed in {total_elapsed:.2f}s!")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()