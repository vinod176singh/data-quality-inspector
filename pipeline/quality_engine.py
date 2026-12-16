"""Execute reviewed, typed quality rules against the synthetic DuckDB schema."""
from time import perf_counter

from pipeline.rule_catalog import validate_catalog
from pipeline.ingest import quote_identifier as q


def _relation(conn, catalog, schema, table, column):
    row = conn.execute(
        "SELECT COUNT(*) FROM information_schema.columns "
        "WHERE table_catalog = ? AND table_schema = ? AND table_name = ? AND column_name = ?",
        [catalog, schema, table, column],
    ).fetchone()
    if row[0] != 1:
        raise ValueError(f"Unknown relation or column: {schema}.{table}.{column}")
    return ".".join(map(q, (catalog, schema, table)))


def _count(conn, catalog, rule):
    relation = _relation(conn, catalog, rule["schema"], rule["table"], rule["column"])
    col = q(rule["column"])
    kind = rule["rule_type"]
    if kind == "not_null":
        sql = f"SELECT COUNT(*) FROM {relation} WHERE {col} IS NULL"
    elif kind == "unique":
        sql = (f"SELECT COUNT(*) FROM (SELECT {col} FROM {relation} "
               f"WHERE {col} IS NOT NULL GROUP BY {col} HAVING COUNT(*) > 1) AS duplicates")
    elif kind == "positive":
        sql = f"SELECT COUNT(*) FROM {relation} WHERE {col} <= 0"
    elif kind == "relationship":
        target = _relation(conn, catalog, rule["schema"], rule["target_table"], rule["target_column"])
        target_col = q(rule["target_column"])
        sql = (f"SELECT COUNT(*) FROM {relation} AS s WHERE s.{col} IS NOT NULL "
               f"AND NOT EXISTS (SELECT 1 FROM {target} AS t WHERE t.{target_col} = s.{col})")
    else:
        raise ValueError("Unsupported rule type")
    return int(conn.execute(sql).fetchone()[0])


def execute_rules(conn, rules):
    """Return ordered result dictionaries; nulls are checked separately from other rules."""
    validate_catalog({"version": 1, "rules": rules})
    catalog = conn.execute("SELECT current_database()").fetchone()[0]
    results = []
    for rule in rules:
        start = perf_counter()
        result = {key: rule[key] for key in ("rule_id", "dimension", "severity", "max_failures")}
        result.update(failure_count=None, status="SKIPPED", error=None)
        if rule["enabled"]:
            try:
                count = _count(conn, catalog, rule)
                result.update(failure_count=count,
                              status="PASS" if count <= rule["max_failures"] else "FAIL")
            except Exception as exc:
                result.update(status="ERROR", error=str(exc))
        result["duration_ms"] = round((perf_counter() - start) * 1000, 3)
        results.append(result)
    return results
