import copy
import tempfile
import unittest
from pathlib import Path

import duckdb

from pipeline.ingest import load
from pipeline.quality_engine import execute_rules
from pipeline.rule_catalog import load_catalog


class QualityEngineTests(unittest.TestCase):
    def setUp(self):
        self.rules = load_catalog(Path(__file__).resolve().parents[1] / "config" / "quality_rules.yml")
        self.conn = duckdb.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_defective_fixture(self):
        load(self.conn)
        results = execute_rules(self.conn, self.rules)
        self.assertEqual([r["failure_count"] for r in results], [10, 1, 7, 8, 0])
        self.assertEqual([r["status"] for r in results], ["FAIL", "FAIL", "FAIL", "FAIL", "PASS"])

    def test_clean_fixture(self):
        load(self.conn, defects=False)
        results = execute_rules(self.conn, self.rules)
        self.assertTrue(all(r["status"] == "PASS" and r["failure_count"] == 0 for r in results))

    def test_threshold_and_disabled(self):
        load(self.conn)
        rules = copy.deepcopy(self.rules)
        rules[0]["max_failures"] = 10
        rules[1]["enabled"] = False
        results = execute_rules(self.conn, rules)
        self.assertEqual(results[0]["status"], "PASS")
        self.assertEqual(results[1]["status"], "SKIPPED")
        self.assertIsNone(results[1]["failure_count"])

    def test_missing_column_is_error(self):
        load(self.conn)
        rules = copy.deepcopy(self.rules)
        rules[0]["column"] = "unknown_column"
        results = execute_rules(self.conn, rules)
        self.assertEqual(results[0]["status"], "ERROR")
        self.assertIsNone(results[0]["failure_count"])
        self.assertEqual(results[1]["status"], "FAIL")

    def test_reject_invalid_metadata(self):
        rules = copy.deepcopy(self.rules)
        rules[0]["table"] = "customers; DROP TABLE customers"
        with self.assertRaises(ValueError):
            execute_rules(self.conn, rules)

    def test_file_backed_read_only_catalog_collision(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "ecommerce.duckdb")
            with duckdb.connect(path) as conn:
                load(conn)
            with duckdb.connect(path, read_only=True) as conn:
                results = execute_rules(conn, self.rules)
                self.assertEqual([r["failure_count"] for r in results], [10, 1, 7, 8, 0])

    def test_nulls_excluded_from_unique_positive_and_relationship(self):
        load(self.conn, defects=False)
        self.conn.execute("UPDATE ecommerce.customers SET customer_id=NULL WHERE customer_id IN (1, 2)")
        self.conn.execute("UPDATE ecommerce.orders SET customer_id=NULL WHERE customer_id IN (1, 2)")
        self.conn.execute("UPDATE ecommerce.order_items SET quantity=NULL WHERE item_id=1")
        results = execute_rules(self.conn, self.rules)
        self.assertEqual([r["failure_count"] for r in results], [0, 0, 0, 0, 2])
