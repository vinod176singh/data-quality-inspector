"""Validate versioned quality metadata before any database execution."""
import re
from pathlib import Path
import yaml

DIMENSIONS = {"not_null": "completeness", "unique": "uniqueness",
              "positive": "validity", "relationship": "referential_integrity"}
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
BASE = {"rule_id", "dimension", "rule_type", "schema", "table", "column",
        "severity", "max_failures", "enabled"}
TARGET = {"target_table", "target_column"}


def validate_catalog(data):
    if (not isinstance(data, dict) or set(data) != {"version", "rules"}
            or type(data["version"]) is not int or data["version"] != 1
            or not isinstance(data["rules"], list) or not data["rules"]):
        raise ValueError("Expected version 1 and a nonempty rules list")
    seen = set()
    for rule in data["rules"]:
        if not isinstance(rule, dict):
            raise ValueError("Each rule must be a mapping")
        kind = rule.get("rule_type")
        if not isinstance(kind, str) or kind not in DIMENSIONS:
            raise ValueError("Unsupported rule type")
        required = BASE | (TARGET if kind == "relationship" else set())
        if set(rule) != required:
            raise ValueError("Unexpected or missing rule fields")
        for field in {"rule_id", "schema", "table", "column"} | (TARGET if kind == "relationship" else set()):
            value = rule[field]
            if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
                raise ValueError(f"Invalid identifier: {field}")
        if rule["rule_id"] in seen:
            raise ValueError("Duplicate rule ID")
        seen.add(rule["rule_id"])
        if rule["schema"] != "ecommerce":
            raise ValueError("Only the synthetic ecommerce schema is permitted")
        if rule["dimension"] != DIMENSIONS[kind]:
            raise ValueError("Dimension must match rule type")
        if rule["severity"] not in ("error", "warning"):
            raise ValueError("Invalid severity")
        if type(rule["max_failures"]) is not int or rule["max_failures"] < 0:
            raise ValueError("Threshold must be a nonnegative integer")
        if type(rule["enabled"]) is not bool:
            raise ValueError("Enabled must be boolean")
    return data["rules"]


def load_catalog(path):
    return validate_catalog(yaml.safe_load(Path(path).read_text(encoding="utf-8")))
