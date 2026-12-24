# FinOpsFlow: Cloud Cost Intelligence & Unit Economics Engine

An end-to-end FinOps analytics pipeline built on the **FOCUS 1.0** open cloud billing specification. FinOpsFlow transforms raw, multi-cloud billing exports into compressed Apache Parquet datasets, enriches them with Daily Active User (DAU) telemetry, detects spend anomalies using **IsolationForest**, and visualizes unit economics in an interactive **Streamlit** dashboard.

![FinOpsFlow Dashboard](docs/dashboard_preview.png)

## Project Highlights (Week 1 & Week 2 Completed)
- **Dataset:** 100,000 FOCUS 1.0 billing line items across 44 columns (AWS, Microsoft Azure, Oracle, Google Cloud).
- **Storage Optimization:** Reduced raw billing file size from **60.09 MB (CSV)** to **6.12 MB (Snappy-compressed Parquet)** (~89.8% smaller).
- **Financial Reconciliation:** Verified **\$914.60** total `EffectiveCost` preserved from raw CSV to Parquet with zero drift.
- **Unit Economics Baseline:**
  - Distinct Billing Dates: **31** (`2024-03-21` to `2024-09-30`)
  - Average Daily Active Users (DAU): **1,294**
  - Average Cost per Active User: **\$0.0227**
  - Average Cost per 1,000 API Calls: **\$0.4868**
- **Anomaly Detection (Week 2):** Flagged **3 anomalous billing dates** (`2024-09-12`, `2024-09-21`, `2024-09-30`) using `IsolationForest` (`contamination=0.1`).
- **FinOps Insight:** Negative net `DailyEffectiveCost` on flagged days typically reflects cloud billing credits, refunds, or committed-use discounts applied on those dates—separating scheduled adjustments from unexpected spend spikes.

## Architecture & Pipeline
| Stage | Module | Tech Stack | Purpose |
|---|---|---|---|
| **1. Ingestion** | `src/ingest_to_parquet.py` | Python, Pandas, PyArrow | Enforces string IDs, parses `DD-MM-YYYY HH.MM` timestamps, imputes FinOps NULL labels, and exports Snappy Parquet. |
| **2. Telemetry** | `src/generate_telemetry.py` | Python, Pandas, NumPy | Generates reproducible DAU & API call telemetry (`seed=42`) and computes `CostPerUser` unit economics. |
| **3. OLAP & SQL** | `sql/` | DuckDB, SQL | Sub-second columnar queries, spend aggregations, and Cost-per-User joins. |
| **4. Anomaly Detection** | `src/anomaly_detector.py` | Scikit-learn, Pandas | Joins billing & telemetry and runs `IsolationForest` to flag unusual daily spend. |
| **5. KPI Export** | `src/export_kpis.py` | Python, JSON | Exports top-level metrics and provider breakdown to `data/kpis_summary.json`. |
| **6. Orchestration** | `run_pipeline.py` | Python | One-click runner executing all pipeline stages with validation and timing logs. |
| **7. BI Dashboard** | `app/dashboard.py` | Streamlit, Plotly | Interactive dashboard with KPI cards, anomaly highlights, Top 5 Services chart, and CSV export. |

## Quickstart (3 Steps)
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the full end-to-end pipeline
python run_pipeline.py

# 3. Launch the interactive dashboard
streamlit run app/dashboard.py
```

## Repository Structure
```text
FinOpsFlow-Cloud-Cost-Intelligence/
├── app/
│   └── dashboard.py           # Interactive Streamlit FinOps dashboard
├── data/
│   ├── raw/                   # Raw FOCUS 1.0 CSV (gitignored)
│   ├── parquet/               # Cleaned Parquet outputs (gitignored)
│   └── kpis_summary.json      # Exported KPI summary for dashboard
├── docs/
│   ├── dashboard_preview.png  # Screenshot of live Streamlit dashboard
│   ├── work_distribution.md   # Team task & branch allocation
│   └── data_dictionary.md     # FOCUS 1.0 schema & data quality notes
├── sql/                       # DuckDB OLAP setup & analytical queries
├── src/
│   ├── ingest_to_parquet.py   # CSV-to-Parquet standardization pipeline
│   ├── generate_telemetry.py  # DAU telemetry & unit economics script
│   ├── anomaly_detector.py    # IsolationForest daily spend anomaly detector
│   ├── export_kpis.py         # JSON KPI summary exporter
│   ├── focus_mapper.py        # Multi-cloud FOCUS column mapper
│   ├── init_duckdb.py         # DuckDB initialization script
│   └── scale_test_data.py     # Performance scaling script
├── run_pipeline.py            # One-click end-to-end pipeline runner
├── requirements.txt           # Project dependencies
├── .gitignore
└── README.md
```