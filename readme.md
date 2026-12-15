# Data Quality Inspector

[Engineering portfolio](https://github.com/vinod176singh) · **Active flagship project**

## Business problem

Unreliable source data can lead to incorrect analytics, broken pipelines and operational rework. This project explores repeatable, metadata-driven quality checks using a synthetic e-commerce scenario.

## Implementation status

| Component | Status |
|---|---|
| Python/SQLite validation demo | Implemented |
| DuckDB synthetic e-commerce ingestion | Implemented (10,000 rows) |
| Metadata-driven rule engine v0.3 | Proposed |
| dbt integration | Planned / validation pending |
| Historical metrics, Streamlit dashboard, Databricks integration | Planned |

## Target architecture (proposed)

```mermaid
flowchart TD
    A[Synthetic e-commerce data] --> B[Python ingestion]
    B --> C[DuckDB storage]
    C --> D[dbt transformations and checks]
    D --> E[Quality metrics and rule results]
    E --> F[Streamlit reporting]
    G[GitHub Actions] -.-> D
    C -.-> H[Databricks integration]
```

**Technology stack:** Python, SQLite and DuckDB for existing demonstrations; dbt, Streamlit, Databricks and CI/CD for the planned end-to-end system.

A portfolio project exploring metadata-driven data validation. The standalone demonstration uses synthetic customer records and Python's standard library; the existing dbt feature-store code is separate and has not been validated as part of this demo.

## Project design and learning guide

- [Business problem, target architecture, quality dimensions and e-commerce use case](docs/project-design.md)
- [v0.2 implementation walkthrough, Python packaging and troubleshooting](docs/v0.2-code-walkthrough.md)

- [v0.3 metadata-driven rule engine design (proposed)](docs/v0.3-rule-engine-design.md)

## Current architecture — v0.1 standalone demo

```mermaid
flowchart LR
    A[Synthetic records] --> B[SQLite database]
    C[JSON rule catalog] --> D[Python validation engine]
    B --> D
    D --> E[JSON quality report]
    E --> F[Severity-based exit status]
```

## Run locally

From the repository root, with Python 3 installed:

```bash
python demo/quality_inspector.py
python -m unittest discover -s demo -v
```

The demonstration intentionally includes duplicate IDs, missing emails and a negative balance. Expected rule outcomes are FAIL, FAIL, FAIL, PASS. The demo exits with status 1 because error-severity rules fail; warning-only failures do not trigger a nonzero exit. No external service or credentials are required for this demo.

## Rule catalog

| Rule | Severity | Expected result |
|---|---|---|
| Customer ID uniqueness | Error | 1 duplicate ID group |
| Email completeness | Error | 1 missing email |
| Non-negative balance | Warning | 1 invalid balance |
| Customer ID completeness | Error | Pass |

The rule catalog is trusted repository-controlled SQL, not arbitrary user input.

## v0.2 — Synthetic e-commerce ingestion

A separate DuckDB pipeline generates 10,000 deterministic rows across customers, products, orders and order items, with optional intentional defects. See [design and execution instructions](docs/v0.2-ingestion.md).

```bash
python -m pip install -r requirements-pipeline.txt
python -m pipeline.ingest
python -m unittest discover -s tests -v
```

## Roadmap

- dbt integration with synthetic seeds and generic tests
- Freshness and referential integrity checks
- Historical quality metrics and reporting
- CI validation and documented deployment patterns

## Security

Never commit real credentials or client data. Review the existing dbt configuration separately before running it. Use environment variables or a secret manager for cloud access.
