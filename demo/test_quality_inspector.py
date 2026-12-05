import sqlite3
import unittest
from quality_inspector import demo, inspect

class QualityTests(unittest.TestCase):
    def test_demo(self):
        results = demo()
        self.assertEqual([r["failures"] for r in results], [1, 1, 1, 0])
        self.assertEqual([r["status"] for r in results], ["FAIL", "FAIL", "FAIL", "PASS"])

    def test_clean_data(self):
        with sqlite3.connect(":memory:") as conn:
            conn.execute("CREATE TABLE sample (id INTEGER)")
            conn.execute("INSERT INTO sample VALUES (1)")
            result = inspect(conn, [{"name": "not_null", "severity": "error",
                "sql": "SELECT COUNT(*) FROM sample WHERE id IS NULL"}])
            self.assertEqual(result[0]["status"], "PASS")

if __name__ == "__main__":
    unittest.main()
