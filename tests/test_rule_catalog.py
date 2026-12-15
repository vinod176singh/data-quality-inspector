import copy
import unittest
from pathlib import Path
from pipeline.rule_catalog import load_catalog, validate_catalog


class RuleCatalogTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "config" / "quality_rules.yml"
        self.catalog = {"version": 1, "rules": load_catalog(path)}

    def test_valid_catalog(self):
        self.assertEqual(len(validate_catalog(self.catalog)), 5)

    def test_invalid_fields(self):
        for field, value in [
            ("table", "customers; DROP TABLE customers"),
            ("schema", "main"), ("max_failures", True),
            ("max_failures", -1), ("enabled", "true"),
            ("severity", "fatal"), ("rule_type", "sql"),
            ("dimension", "validity"),
        ]:
            with self.subTest(field=field, value=value):
                data = copy.deepcopy(self.catalog)
                data["rules"][0][field] = value
                with self.assertRaises(ValueError):
                    validate_catalog(data)

    def test_duplicate_id(self):
        self.catalog["rules"].append(copy.deepcopy(self.catalog["rules"][0]))
        with self.assertRaises(ValueError):
            validate_catalog(self.catalog)

    def test_missing_relationship_target(self):
        del self.catalog["rules"][3]["target_column"]
        with self.assertRaises(ValueError):
            validate_catalog(self.catalog)

    def test_disabled_rule_and_threshold(self):
        self.catalog["rules"][0].update(enabled=False, max_failures=10)
        self.assertFalse(validate_catalog(self.catalog)[0]["enabled"])

    def test_unknown_field(self):
        self.catalog["rules"][0]["sql"] = "SELECT 1"
        with self.assertRaises(ValueError):
            validate_catalog(self.catalog)
