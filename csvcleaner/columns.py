"""Matches the header names of each file to the standard column names."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

CANONICAL_COLUMNS = ("date", "shop", "product", "quantity", "amount")
REQUIRED_COLUMNS = ("date", "amount")

_SEPARATORS = re.compile(r"[\s_.\-]+")


def normalize_name(name: str) -> str:
    """Lowercase, drop accents, and treat spaces, _, . and - alike."""
    decomposed = unicodedata.normalize("NFKD", name)
    plain = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return _SEPARATORS.sub(" ", plain.lower()).strip()


@dataclass
class ColumnMap:
    positions: dict[str, int] = field(default_factory=dict)
    ignored: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)


def map_columns(header: list[str], aliases: dict[str, list[str]]) -> ColumnMap:
    """Work out which file column holds which standard column.

    The first column that matches an alias wins; any other match is ignored.
    """
    index: dict[str, str] = {}
    for canonical, names in aliases.items():
        for name in (canonical, *names):
            index.setdefault(normalize_name(name), canonical)

    result = ColumnMap()
    for position, name in enumerate(header):
        canonical = index.get(normalize_name(name))
        if canonical is None or canonical in result.positions:
            result.ignored.append(name)
            continue
        result.positions[canonical] = position

    result.missing = [name for name in REQUIRED_COLUMNS if name not in result.positions]
    return result
