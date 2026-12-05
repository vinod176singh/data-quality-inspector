import unittest
import tempfile
import subprocess
import sys
import json
from pathlib import Path
import duckdb
from pipeline.ingest import COUNTS, load

class IngestionTests(unittest.TestCase):
    def setUp(self):
        self.conn = duckdb.connect(":memory:")
        self.addCleanup(self.conn.close)

    def count(self, sql):
        return self.conn.execute(sql).fetchone()[0]

    def test_row_counts_and_repeatability(self):
        self.assertEqual(load(self.conn), COUNTS)
        self.assertEqual(sum(COUNTS.values()), 10000)
        self.assertEqual(load(self.conn), COUNTS)

    def test_injected_defects(self):
        load(self.conn)
        self.assertEqual(self.count("SELECT COUNT(*) FROM ecommerce.customers WHERE email IS NULL"), 10)
        self.assertEqual(self.count("SELECT COUNT(*) FROM (SELECT customer_id FROM ecommerce.customers GROUP BY customer_id HAVING COUNT(*) > 1)"), 1)
        self.assertEqual(self.count("SELECT COUNT(*) FROM ecommerce.orders WHERE customer_id=999999"), 5)
        self.assertEqual(self.count("SELECT COUNT(*) FROM ecommerce.order_items WHERE quantity < 0"), 7)

    def test_clean_mode(self):
        load(self.conn)
        load(self.conn, defects=False)
        self.assertEqual(self.count("SELECT COUNT(*) FROM ecommerce.customers WHERE email IS NULL"), 0)
        self.assertEqual(self.count("SELECT COUNT(*) FROM ecommerce.orders o WHERE NOT EXISTS (SELECT 1 FROM ecommerce.customers c WHERE c.customer_id=o.customer_id)"), 0)
        self.assertEqual(self.count("SELECT COUNT(*) FROM ecommerce.order_items WHERE quantity < 0"), 0)
        self.assertEqual(self.count("SELECT COUNT(DISTINCT customer_id) FROM ecommerce.customers"), 1000)

class FileIntegrationTests(unittest.TestCase):
    def test_cli_with_matching_catalog_and_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ecommerce.duckdb"
            for clean in (False, True):
                args = [sys.executable, "-m", "pipeline.ingest", "--database", str(path)]
                if clean:
                    args.append("--clean")
                result = subprocess.run(args, check=True, capture_output=True, text=True)
                self.assertEqual(json.loads(result.stdout)["total"], 10000)
                with duckdb.connect(str(path), read_only=True) as conn:
                    count = conn.execute("SELECT COUNT(*) FROM ecommerce.ecommerce.customers WHERE email IS NULL").fetchone()[0]
                    self.assertEqual(count, 0 if clean else 10)
                    orphan_count = conn.execute("SELECT COUNT(*) FROM ecommerce.ecommerce.orders o WHERE NOT EXISTS (SELECT 1 FROM ecommerce.ecommerce.customers c WHERE c.customer_id=o.customer_id)").fetchone()[0]
                    self.assertEqual(orphan_count, 0 if clean else 8)
