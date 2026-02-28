# ❄️ snowflake-iot-showcase

### Overview
This project demonstrates an **end-to-end IoT data engineering pipeline** leveraging the **Medallion Architecture**. It features automated ingestion, robust data modeling with dbt, and in-database machine learning using Snowpark to move from raw telemetry to predictive insights.

### Tech Stack
* **Snowflake**: Data Cloud (Storage, RBAC, Snowpark ML).
* **dbt (data build tool)**: Transformation layer, testing, and documentation.
* **Python**: Edge device simulation and custom ingestion scripts.
* **GitHub Actions**: CI/CD for automated data quality and integrity checks.

### Data Flow
* **Bronze**: `RAW_IOT_DATA` – Immutable, raw JSON landing zone (Schema-on-read).
* **Silver**: `INT_IOT_DATA` – Cleaned, deduplicated, and typed records (Late Binding).
* **Gold**: 
    * `AVG_HOURLY_TEMP` – Analytical mart with historical aggregates (Grafana-ready).
    * `TEMP_FORECAST` – Predictive mart featuring ML-driven temperature extrapolation.

## 📈 Development Roadmap
### Milestone 1: Zero Trust Security (RBAC)✅
* Implemented a hierarchical **Role-Based Access Control** (RBAC) model.
* Strict separation between **Functional Roles** (Loader, Transformer, Analyst) and **Service Accounts** (Machine vs. Human users).

### Milestone 2: Automated Ingestion Pipeline✅
* Configuration of **Snowflake Internal Stages** for secure file landing.
* **Snowpipe** implementation for near real-time automated JSON processing.
* Python-based **Edge Simulator** providing realistic, sensor telemetry via Snowflake PUT commands and Pipe Refresh.

### Milestone 3a: Medallion Architecture❌
* **Bronze**: Raw JSON ingestion using `VARIANT` data types to handle semi-structured data.
* **Silver**: Implementation of **Late Binding** transformations, data cleaning, and schema enforcement.
* **Gold**: Curated business aggregates and analytical views prepared for downstream consumption.

### Milestone 3b: Medallion Architecture with dbt❌
* Reimplement the transformations from 3a using dbt

### Milestone 4: Data Quality & Reliability (DataOps)❌
* Introduction of **dbt Unit Tests** to validate critical transformation logic and edge cases.
* Automated integrity constraints (Non-null, Uniqueness, Referential Integrity).
* **CI/CD Pipeline** integrated with GitHub Actions for automated deployment testing on every pull request.

### Milestone 5: Predictive Analytics (Snowpark ML)❌
* Leveraged **Snowpark Python** for in-database machine learning without data egress.
* Trained a **Linear Regression** model on historical telemetry to extrapolate temperature trends for the upcoming 7 days.
* Results materialized in `GOLD.TEMP_FORECAST` for hybrid historical/predictive dashboards.
