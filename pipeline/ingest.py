"""Deterministic synthetic e-commerce ingestion into DuckDB."""
import argparse
import json
from pathlib import Path
import duckdb

COUNTS = {"customers": 1000, "products": 100, "orders": 3000, "order_items": 5900}

def load(conn, defects=True):
    """Replace only the dedicated synthetic ecommerce schema, atomically."""
    conn.execute("BEGIN TRANSACTION")
    try:
        conn.execute("CREATE SCHEMA IF NOT EXISTS ecommerce")
        conn.execute("""
            CREATE OR REPLACE TABLE ecommerce.customers AS
            SELECT i AS customer_id, 'customer' || i || '@example.test' AS email,
                   'active' AS status FROM range(1, 1001) t(i)
        """)
        conn.execute("""
            CREATE OR REPLACE TABLE ecommerce.products AS
            SELECT i AS product_id, CAST(10 + i AS DECIMAL(12,2)) AS price,
                   'category_' || (i % 5) AS category FROM range(1, 101) t(i)
        """)
        conn.execute("""
            CREATE OR REPLACE TABLE ecommerce.orders AS
            SELECT i AS order_id, 1 + ((i - 1) % 1000) AS customer_id,
                   DATE '2026-01-01' + CAST(i % 30 AS INTEGER) AS order_date
            FROM range(1, 3001) t(i)
        """)
        conn.execute("""
            CREATE OR REPLACE TABLE ecommerce.order_items AS
            SELECT i AS item_id, 1 + ((i - 1) % 3000) AS order_id,
                   1 + ((i - 1) % 100) AS product_id,
                   1 + (i % 4) AS quantity FROM range(1, 5901) t(i)
        """)
        if defects:
            conn.execute("UPDATE ecommerce.customers SET email=NULL WHERE customer_id BETWEEN 1 AND 10")
            conn.execute("UPDATE ecommerce.customers SET customer_id=11 WHERE customer_id=12")
            conn.execute("UPDATE ecommerce.orders SET customer_id=999999 WHERE order_id BETWEEN 21 AND 25")
            conn.execute("UPDATE ecommerce.order_items SET quantity=-1 WHERE item_id BETWEEN 31 AND 37")
        counts = {table: conn.execute(f"SELECT COUNT(*) FROM ecommerce.{table}").fetchone()[0]
                  for table in COUNTS}
        conn.execute("COMMIT")
        return counts
    except Exception:
        conn.execute("ROLLBACK")
        raise

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default="artifacts/ecommerce.duckdb")
    parser.add_argument("--clean", action="store_true", help="Do not inject defects")
    args = parser.parse_args()
    path = Path(args.database)
    path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(path)) as conn:
        counts = load(conn, defects=not args.clean)
    print(json.dumps({"database": str(path), "rows": counts, "total": sum(counts.values()),
                      "defects_injected": not args.clean}, indent=2))

if __name__ == "__main__":
    main()
