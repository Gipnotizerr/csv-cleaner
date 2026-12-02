"""Loads the column aliases and options from a JSON file."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .columns import CANONICAL_COLUMNS


class ConfigError(Exception):
    """The configuration file is unreadable or contains unknown settings."""


DEFAULT_CONFIG: dict[str, Any] = {
    "dayfirst": False,
    "shop_from_filename": True,
    "currency": "PLN",
    "columns": {
        "date": ["data", "order date", "sale date", "datum"],
        "shop": ["sklep", "store", "location"],
        "product": ["produkt", "item", "nazwa"],
        "quantity": ["qty", "ilosc", "liczba"],
        "amount": ["kwota", "total", "value", "wartosc", "sum"],
    },
}


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Return the defaults, updated with anything the file overrides."""
    config = copy.deepcopy(DEFAULT_CONFIG)
    if path is None:
        return config

    try:
        user = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(f"cannot read config {path}: {exc}") from exc

    unknown = sorted(set(user) - set(DEFAULT_CONFIG))
    if unknown:
        raise ConfigError(f"unknown options: {', '.join(unknown)}")

    columns = user.pop("columns", {})
    bad = sorted(set(columns) - set(CANONICAL_COLUMNS))
    if bad:
        raise ConfigError(f"unknown columns in config: {', '.join(bad)}")
    for name, aliases in columns.items():
        if not isinstance(aliases, list) or not all(isinstance(a, str) for a in aliases):
            raise ConfigError(f"aliases for {name} must be a list of strings")

    config.update(user)
    config["columns"].update(columns)
    return config
