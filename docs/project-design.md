# Project 1: Data Quality Inspector — Project design

## 1. Business problem
Successful pipeline execution does not guarantee trustworthy data. Missing values, duplicate business keys, invalid amounts, orphan records, late arrivals and schema drift can distort reporting, interrupt fulfillment and undermine AI systems. The proposed framework separates ingestion from quality evaluation, records evidence and supports severity-based decisions.

## 2. Target architecture
```mermaid
flowchart TD
 A[Source systems: CSV, JSON, API, database] --> B[Ingestion: Python or Spark]
 B --> C[Landing: DuckDB, Snowflake or Delta Lake]
 C --> D[Quality engine: Python, SQL, dbt]
 R[Rule metadata] --> D
 D --> E[Audit history and metrics]
 E --> F[Streamlit dashboard]
 E --> G[AI-assisted root cause analysis]
 D --> H[Quality gate]
```
This is the target, not the implemented architecture. v0.1 is a standalone SQLite demo; v0.2 implements local synthetic DuckDB ingestion and tests. Remaining components are planned.

## 3. Design decisions
- Local DuckDB first: no account, credentials or cloud compute costs; SQL executes close to data. Cloud adapters will require dialect and integration tests, not just a connection change.
- Metadata-driven rules: separate rule definitions from execution logic; future rules will include ID, dimension, severity, threshold and SQL or typed parameters.
- Raw landing tables deliberately omit physical key constraints so bad records can be retained and measured. Curated tables can enforce constraints after validation.
- Deterministic data supports repeatable tests. Transactional replacement is appropriate for a disposable fixture, not a production incremental loading strategy.
- CI tests code correctness; intentionally defective data should fail quality rules, not the test suite.

## 4. Data quality dimensions
| Dimension | Example | Status |
|---|---|---|
| Completeness | Email is not null | Seeded defect |
| Uniqueness | Customer ID is unique | Seeded defect |
| Validity | Quantity is positive | Seeded defect |
| Consistency | Customer status agrees across sources | Planned |
| Referential integrity | Order customer exists | Seeded defect |
| Freshness | Arrival within SLA | Planned |
| Accuracy | Order total matches line items | Planned; requires totals and reference evidence |
| Schema validation | Expected columns and types | Planned |
| Volume anomaly | Daily record counts within expected bounds | Planned |

## 5. Business use case: e-commerce
The synthetic retailer has customers (1000), products (100), orders (3000) and order items (5900). Total: 10,000 records. The logical model is:
```mermaid
erDiagram
 CUSTOMERS ||--o{ ORDERS : places
 ORDERS ||--o{ ORDER_ITEMS : contains
 PRODUCTS ||--o{ ORDER_ITEMS : references
 CUSTOMERS {
   bigint customer_id PK
   varchar email
   varchar status
 }
 PRODUCTS {
   bigint product_id PK
   decimal price
   varchar category
 }
 ORDERS {
   bigint order_id PK
   bigint customer_id FK
   date order_date
 }
 ORDER_ITEMS {
   bigint item_id PK
   bigint order_id FK
   bigint product_id FK
   bigint quantity
 }
```
These keys describe intended relationships, not enforced constraints in raw tables. A duplicated customer ID creates three orphan orders, illustrating cascading failures. Five further orphan orders are injected directly.

## 6. Delivery roadmap
v0.1 standalone engine; v0.2 ingestion; v0.3 metadata rules; v0.4 dbt integration; v0.5 audit history; v0.6 dashboard; v0.7 Databricks; v0.8 Snowflake; v0.9 AI analysis; v1.0 documented release. Each milestone needs requirements, design rationale, code walkthrough, tests and limitations.
