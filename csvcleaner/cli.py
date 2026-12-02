"""Command line entry point: python -m csvcleaner."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import ConfigError, load_config
from .pipeline import CleanerError, collect_files, run
from .report import write_csv, write_excel


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="csvcleaner",
        description="Merge messy CSV exports into one clean dataset and an Excel report.",
    )
    parser.add_argument("inputs", nargs="+", help="folders or CSV files to merge")
    parser.add_argument("-o", "--output", default="report.xlsx", help="Excel report (default: report.xlsx)")
    parser.add_argument("--csv", dest="csv_path", help="clean CSV path (default: next to the report)")
    parser.add_argument(
        "--dayfirst",
        action="store_true",
        help="read ambiguous dates such as 03/01/2026 as day first",
    )
    parser.add_argument("--config", help="JSON file with column aliases and options")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = load_config(args.config)
        files = collect_files(args.inputs)
        dayfirst = args.dayfirst or config["dayfirst"]
        result = run(files, config, dayfirst=dayfirst)
    except (CleanerError, ConfigError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    output = Path(args.output)
    csv_path = Path(args.csv_path) if args.csv_path else output.with_suffix(".csv")
    for target in (output, csv_path):
        target.parent.mkdir(parents=True, exist_ok=True)
    write_csv(result.data, csv_path)
    write_excel(result.data, result.log, output, currency=config["currency"])

    for entry in result.log.entries:
        suffix = f" ({entry.details})" if entry.details else ""
        print(f"{entry.step}: {entry.rows}{suffix}")
    print(f"{len(files)} files merged, {len(result.data)} rows written")
    print(f"report: {output}")
    print(f"csv: {csv_path}")
    return 0
