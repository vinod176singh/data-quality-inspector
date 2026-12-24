"""Run configuration-driven quality checks on an existing DuckDB database."""
import argparse
import json
import sys
from pathlib import Path

import duckdb
import yaml

from pipeline.quality_engine import execute_rules
from pipeline.reporting import build_report
from pipeline.rule_catalog import load_catalog


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default="artifacts/ecommerce.duckdb",
                        help="Path to an existing DuckDB database (opened read-only)")
    parser.add_argument("--config", default="config/quality_rules.yml",
                        help="Versioned YAML rule catalog")
    parser.add_argument("--output", type=Path,
                        help="Optional new report file; existing files are never overwritten")
    args = parser.parse_args(argv)
    try:
        rules = load_catalog(args.config)
        database = Path(args.database)
        if not database.is_file():
            raise ValueError(f"Database does not exist or is not a file: {database}")
        if args.output is not None and args.output.exists():
            raise ValueError(f"Report already exists: {args.output}")
        with duckdb.connect(str(database), read_only=True) as conn:
            report = build_report(execute_rules(conn, rules))
        payload = json.dumps(report, indent=2, allow_nan=False)
        if args.output is not None:
            # Exclusive creation also protects inputs and concurrent report writers.
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(payload + "\n")
        print(payload)
        return report["exit_code"]
    except (OSError, ValueError, yaml.YAMLError, duckdb.Error) as exc:
        print(f"Quality validation error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
