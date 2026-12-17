# FinOpsFlow: Cloud Cost Intelligence & Unit Economics Engine

An end-to-end FinOps analytics pipeline built on the **FOCUS 1.0** open cloud billing specification. FinOpsFlow transforms raw, multi-cloud billing exports into compressed Apache Parquet datasets, enriches them with Daily Active User (DAU) telemetry, and enables sub-second SQL analytics and anomaly detection for cloud unit economics.

## Project Highlights (Week 1 Completed)
- **Dataset:** 100,000 FOCUS 1.0 billing line items across 44 columns (AWS, Microsoft Azure, Oracle, Google Cloud).
- **Storage Optimization:** Reduced raw billing file size from **60.09 MB (CSV)** to **6.12 MB (Snappy-compressed Parquet)** (~89.8% smaller).
- **Financial Reconciliation:** Verified **\$914.60** total `EffectiveCost` preserved from raw CSV to Parquet with zero drift.
- **Unit Economics Baseline:**
  - Distinct Billing Dates: **31** (`2024-03-21` to `2024-09-30`)
  - Average Daily Active Users (DAU): **1,294**
  - Average Cost per Active User: **\$0.0227**
  - Average Cost per 1,000 API Calls: **\$0.4868**

## Architecture & Pipeline
| Stage | Module | Tech Stack | Purpose |
|---|---|---|---|
| **1. Ingestion** | `src/ingest_to_parquet.py` | Python, Pandas, PyArrow | Enforces string IDs, parses `DD-MM-YYYY HH.MM` timestamps, imputes FinOps NULL labels, and exports Snappy Parquet. |
| **2. Telemetry** | `src/generate_telemetry.py` | Python, Pandas, NumPy | Generates reproducible DAU & API call telemetry (`seed=42`) and computes `CostPerUser` unit economics. |
| **3. OLAP & SQL** | `sql/` | DuckDB, SQL | Sub-second columnar queries, spend aggregations, and Cost-per-User joins. |
| **4. Anomaly & BI** | `src/anomaly_detector.py`, `app/dashboard.py` | Scikit-learn, Streamlit | Isolation Forest spend anomaly detection and interactive FinOps dashboard. |

## Repository Structure
```text
FinOpsFlow-Cloud-Cost-Intelligence/
├── data/
│   ├── raw/                  # Raw FOCUS 1.0 CSV (gitignored)
│   └── parquet/              # Cleaned Parquet outputs (gitignored)
├── docs/
│   ├── work_distribution.md  # Team task & branch allocation
│   └── data_dictionary.md    # FOCUS 1.0 schema & data quality notes
├── src/
│   ├── ingest_to_parquet.py  # CSV-to-Parquet standardization pipeline
│   └── generate_telemetry.py # DAU telemetry & unit economics script
├── sql/                      # DuckDB OLAP setup & analytical queries
├── app/                      # Interactive dashboard
├── .gitignore
└── README.md