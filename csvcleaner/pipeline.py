"""Runs the reading, column mapping and cleaning steps for a set of files."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from .cleaning import CleaningLog, clean_records
from .columns import ColumnMap, map_columns
from .reader import DELIMITER_NAMES, RawTable, ReadError, read_csv_file


class CleanerError(Exception):
    """A problem the user can fix by changing the input or the command."""


@dataclass
class Result:
    data: pd.DataFrame
    log: CleaningLog


def collect_files(inputs: list[str]) -> list[Path]:
    """Expand folders into their CSV files and keep plain files as given."""
    files: list[Path] = []
    for item in inputs:
        path = Path(item)
        if path.is_dir():
            files.extend(
                sorted(
                    child
                    for child in path.iterdir()
                    if child.is_file() and child.suffix.lower() == ".csv"
                )
            )
        elif path.is_file():
            files.append(path)
        else:
            raise CleanerError(f"no such file or folder: {item}")
    unique = list(dict.fromkeys(files))
    if not unique:
        raise CleanerError("no CSV files found")
    return unique


def shop_from_filename(path: Path) -> str:
    """Turn sklep_krakow-centrum.csv into 'Sklep Krakow Centrum'."""
    return re.sub(r"[_\-]+", " ", path.stem).strip().title()


def _records(table: RawTable, columns: ColumnMap, source: str, fallback: str | None):
    def cell(row: list[str], name: str) -> str | None:
        position = columns.positions.get(name)
        return None if position is None else row[position]

    return [
        {
            "date": cell(row, "date"),
            "shop": cell(row, "shop"),
            "product": cell(row, "product"),
            "quantity": cell(row, "quantity"),
            "amount": cell(row, "amount"),
            "source": source,
            "fallback_shop": fallback,
        }
        for row in table.rows
    ]


def run(paths: list[Path], config: dict[str, Any], dayfirst: bool = False) -> Result:
    """Read every file, merge the rows and clean them."""
    log = CleaningLog()
    records: list[dict[str, Any]] = []
    usable = 0

    for path in paths:
        try:
            table = read_csv_file(path)
        except ReadError as exc:
            log.add("File skipped", 0, f"{path.name}: {exc}")
            continue

        columns = map_columns(table.header, config["columns"])
        if columns.missing:
            missing = ", ".join(columns.missing)
            log.add("File skipped", 0, f"{path.name}: no column for {missing}")
            continue

        usable += 1
        delimiter = DELIMITER_NAMES[table.delimiter]
        log.add("File read", len(table.rows), f"{path.name} ({table.encoding}, {delimiter})")
        if table.empty_rows:
            log.add("Empty rows removed", table.empty_rows, path.name)
        if table.malformed_rows:
            log.add("Malformed rows skipped", table.malformed_rows, f"{path.name}: wrong field count")
        if columns.ignored:
            log.add("Columns ignored", len(columns.ignored), f"{path.name}: {', '.join(columns.ignored)}")

        fallback = shop_from_filename(path) if config["shop_from_filename"] else None
        records.extend(_records(table, columns, path.name, fallback))

    if not usable:
        raise CleanerError("none of the files could be used")

    data = clean_records(records, dayfirst, log)
    if data.empty:
        raise CleanerError("no rows left after cleaning")
    return Result(data=data, log=log)
