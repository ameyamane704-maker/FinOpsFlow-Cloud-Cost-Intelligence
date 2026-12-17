# FinOpsFlow – Team Work Distribution Document
**Project Title:** "FinOpsFlow": Cloud Cost Intelligence & Unit Economics Engine  
**Batch / Domain:** Batch-24 | Data Analytics  
**Timeline:** 10 Dec 2026 – 10 Jan 2027  

## 1. Team Roster & Dedicated GitHub Branches
* **Ameya Avinash Mane (Team Lead)** – Branch: `Ameya`  
  * **Responsibilities:** Repository & branch management, Pull Request reviews/merges, Work Distribution & Lag documentation, FOCUS 1.0 CSV-to-Parquet ingestion pipeline (`src/ingest_to_parquet.py`), and telemetry unit-economics data integration.
* **Karthik Bommagandi** – Branch: `Karthik-Bommagandi`  
  * **Responsibilities:** Multi-cloud schema normalization (`src/focus_mapper.py`), NULL value imputation (`AvailabilityZone`, `CommitmentDiscount*`, `Tags`), deduplication, and FinOps savings opportunity rules.
* **Jaya-prakash** – Branch: `Jaya-prakash`  
  * **Responsibilities:** Local DuckDB OLAP database setup (`sql/olap_setup.sql`), sub-second query benchmarking (`src/duckdb_benchmark.py`), SQL spend aggregation models, and Cost-per-User SQL joins.
* **Team Member 4** – Branch: `intern-member4`  
  * **Responsibilities:** FOCUS 1.0 data dictionary (`docs/data_dictionary.md`), synthetic scale generation for OLAP testing, Isolation Forest anomaly detection (`src/anomaly_detector.py`), and interactive Streamlit dashboard (`app/dashboard.py`).

## 2. Weekly Implementation Milestones
* **Week 1 (11 Dec – 18 Dec):** Repository setup, raw billing ingestion to Apache Parquet, NULL handling, and local DuckDB OLAP initialization.
* **Week 2 (19 Dec – 25 Dec):** FOCUS 1.0 multi-cloud normalization audit, SQL/dbt spend aggregations, and Mid-Project Review + Viva.
* **Week 3 (26 Dec – 01 Jan):** Daily Active User (DAU) telemetry join, Cost-per-User unit economics calculations, and Sankey/Waterfall chart scaffolding.
* **Week 4 (02 Jan – 10 Jan):** Isolation Forest anomaly detection alerts, final UI polish, Project Report & PPT compilation, and Final Project Review.
