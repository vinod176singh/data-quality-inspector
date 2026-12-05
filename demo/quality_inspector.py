"""Local metadata-driven data quality demonstration using SQLite."""
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).parent
DATA = [(1, "alice@example.test", 25), (2, None, -5),
        (2, "bob@example.test", 40), (3, "carol@example.test", 10)]

def inspect(conn, rules):
    results = []
    for rule in rules:
        # Rule SQL is trusted, repository-controlled configuration.
        failures = conn.execute(rule["sql"]).fetchone()[0]
        results.append({"rule": rule["name"], "severity": rule["severity"],
                        "failures": failures, "status": "FAIL" if failures else "PASS"})
    return results

def demo():
    with sqlite3.connect(":memory:") as conn:
        conn.execute("CREATE TABLE customers (id INTEGER, email TEXT, balance REAL)")
        conn.executemany("INSERT INTO customers VALUES (?, ?, ?)", DATA)
        return inspect(conn, json.loads((ROOT / "rules.json").read_text()))

if __name__ == "__main__":
    results = demo()
    print(json.dumps(results, indent=2))
    raise SystemExit(int(any(r["status"] == "FAIL" and r["severity"] == "error" for r in results)))
