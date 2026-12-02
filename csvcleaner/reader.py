"""Reads raw CSV exports when the delimiter and encoding are unknown."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from pathlib import Path

DELIMITERS = (",", ";", "\t")
DELIMITER_NAMES = {",": "comma", ";": "semicolon", "\t": "tab"}
ENCODINGS = ("utf-8-sig", "utf-8", "cp1250", "latin-1")


class ReadError(Exception):
    """The file has no header row."""


@dataclass
class RawTable:
    path: Path
    encoding: str
    delimiter: str
    header: list[str]
    rows: list[list[str]] = field(default_factory=list)
    empty_rows: int = 0
    malformed_rows: int = 0


def decode(raw: bytes) -> tuple[str, str]:
    """Return the decoded text and the name of the encoding that worked."""
    for encoding in ENCODINGS:
        try:
            return raw.decode(encoding), encoding
        except UnicodeDecodeError:
            continue
    # latin-1 accepts every byte, so this is only a safety net
    return raw.decode("latin-1"), "latin-1"


def detect_delimiter(header_line: str) -> str:
    """Pick the candidate that occurs most often in the header line."""
    counts = {delimiter: header_line.count(delimiter) for delimiter in DELIMITERS}
    best = max(DELIMITERS, key=lambda delimiter: counts[delimiter])
    return best if counts[best] else ","


def read_csv_file(path: str | Path) -> RawTable:
    """Read one file into a header and a list of rows of text."""
    path = Path(path)
    text, encoding = decode(path.read_bytes())
    first_line = next((line for line in text.splitlines() if line.strip()), "")
    delimiter = detect_delimiter(first_line)

    header = None
    rows = []
    empty_rows = 0
    malformed_rows = 0
    for row in csv.reader(io.StringIO(text), delimiter=delimiter):
        if not any(cell.strip() for cell in row):
            if header is not None:
                empty_rows += 1
            continue
        if header is None:
            header = [cell.strip() for cell in row]
            continue
        if len(row) != len(header):
            malformed_rows += 1
            continue
        rows.append(row)

    if header is None:
        raise ReadError("no header row found")
    return RawTable(
        path=path,
        encoding=encoding,
        delimiter=delimiter,
        header=header,
        rows=rows,
        empty_rows=empty_rows,
        malformed_rows=malformed_rows,
    )
