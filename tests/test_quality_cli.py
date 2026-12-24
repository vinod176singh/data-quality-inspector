"""End-to-end CLI checks using an isolated file-backed DuckDB database."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import duckdb
import yaml

from pipeline.ingest import load

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "config" / "quality_rules.yml"


class QualityCLITests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.database = self.directory / "ecommerce.duckdb"
        self.config = self.directory / "rules.yml"

    def populate(self, defects):
        with duckdb.connect(str(self.database)) as conn:
            load(conn, defects=defects)

    def run_cli(self, config=CATALOG, *extra):
        return subprocess.run(
            [sys.executable, "-m", "pipeline.validate", "--database", str(self.database),
             "--config", str(config), *map(str, extra)],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )

    def write_catalog(self, transform):
        catalog = yaml.safe_load(CATALOG.read_text(encoding="utf-8"))
        transform(catalog)
        self.config.write_text(yaml.safe_dump(catalog), encoding="utf-8")
        return self.config

    def test_clean_data_passes_and_writes_report(self):
        self.populate(False)
        output = self.directory / "report.json"
        result = self.run_cli(CATALOG, "--output", output)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["summary"], {"PASS": 5, "FAIL": 0, "ERROR": 0, "SKIPPED": 0})
        self.assertEqual(report["exit_code"], 0)
        self.assertEqual(json.loads(output.read_text(encoding="utf-8")), report)

    def test_defective_data_blocks_pipeline(self):
        self.populate(True)
        result = self.run_cli()
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["summary"]["FAIL"], 4)
        self.assertEqual(report["exit_code"], 1)

    def test_warning_only_does_not_block(self):
        self.populate(True)
        config = self.write_catalog(lambda c: c.update(
            rules=[r for r in c["rules"] if r["severity"] == "warning"]))
        result = self.run_cli(config)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["summary"]["FAIL"], 1)

    def test_execution_error_is_reported(self):
        self.populate(False)
        config = self.write_catalog(lambda c: c["rules"][0].update(column="missing_column"))
        result = self.run_cli(config)
        self.assertEqual(result.returncode, 2, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["summary"]["ERROR"], 1)
        self.assertEqual(report["exit_code"], 2)

    def test_missing_database_fails_without_creating_file(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn("Database does not exist", result.stderr)
        self.assertFalse(self.database.exists())
        self.assertEqual(result.stdout, "")

    def test_invalid_yaml_fails_before_database_access(self):
        self.config.write_text("rules: [", encoding="utf-8")
        result = self.run_cli(self.config)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Quality validation error", result.stderr)
        self.assertFalse(self.database.exists())

    def test_existing_output_is_not_overwritten(self):
        self.populate(False)
        output = self.directory / "report.json"
        output.write_text("previous report", encoding="utf-8")
        result = self.run_cli(CATALOG, "--output", output)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(output.read_text(encoding="utf-8"), "previous report")

    def test_rejects_output_that_is_database(self):
        self.populate(False)
        result = self.run_cli(CATALOG, "--output", self.database)
        self.assertEqual(result.returncode, 2)
        with duckdb.connect(str(self.database), read_only=True) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM ecommerce.ecommerce.customers").fetchone()[0], 1000)


if __name__ == "__main__":
    unittest.main()
