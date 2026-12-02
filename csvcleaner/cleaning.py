"""Cleans the merged records and logs every change it makes."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from .parsers import clean_text, is_plain_amount, is_standard_date, parse_amount, parse_date

COLUMNS = ["date", "shop", "product", "quantity", "amount", "source"]
TEXT_FIELDS = ("shop", "product", "quantity", "date", "amount")
EXACT_KEY = ["date", "shop", "product", "quantity", "amount"]
DUPLICATE_KEY = ["date", "product", "shop", "amount"]

# counter key, log text; listed in the order the steps run
_COUNTED_STEPS = [
    ("trimmed", "Cells with extra whitespace trimmed"),
    ("date_converted", "Dates converted from another format"),
    ("bad_date", "Rows dropped: unreadable date"),
    ("amount_converted", "Amounts converted (currency signs, separators)"),
    ("bad_amount", "Rows dropped: unreadable amount"),
    ("bad_quantity", "Quantities left empty: unreadable"),
    ("shop_filled", "Shop filled from the file name"),
    ("shop_unknown", "Shop missing, set to Unknown"),
    ("product_filled", "Product missing, set to Unknown"),
]


@dataclass
class LogEntry:
    step: str
    rows: int
    details: str = ""


@dataclass
class CleaningLog:
    entries: list[LogEntry] = field(default_factory=list)

    def add(self, step: str, rows: int, details: str = "") -> None:
        self.entries.append(LogEntry(step, rows, details))


def clean_records(
    records: list[dict[str, Any]], dayfirst: bool, log: CleaningLog
) -> pd.DataFrame:
    """Turn raw text records into one table with typed columns."""
    counts: Counter[str] = Counter()
    kept = []

    for record in records:
        cleaned = {key: clean_text(record[key]) for key in TEXT_FIELDS}
        counts["trimmed"] += sum(
            1 for key in TEXT_FIELDS if cleaned[key] is not None and cleaned[key] != record[key]
        )

        day = parse_date(cleaned["date"], dayfirst)
        if day is None:
            counts["bad_date"] += 1
            continue
        if not is_standard_date(cleaned["date"]):
            counts["date_converted"] += 1

        amount = parse_amount(cleaned["amount"])
        if amount is None:
            counts["bad_amount"] += 1
            continue
        if not is_plain_amount(cleaned["amount"]):
            counts["amount_converted"] += 1

        quantity = parse_amount(cleaned["quantity"])
        if cleaned["quantity"] and quantity is None:
            counts["bad_quantity"] += 1

        shop = cleaned["shop"]
        if shop is None:
            fallback = clean_text(record.get("fallback_shop"))
            if fallback:
                counts["shop_filled"] += 1
                shop = fallback
            else:
                counts["shop_unknown"] += 1
                shop = "Unknown"

        product = cleaned["product"]
        if product is None:
            counts["product_filled"] += 1
            product = "Unknown"

        kept.append(
            {
                "date": pd.Timestamp(day),
                "shop": shop,
                "product": product,
                "quantity": quantity,
                "amount": amount,
                "source": record["source"],
            }
        )

    for key, text in _COUNTED_STEPS:
        if counts[key]:
            log.add(text, counts[key])

    frame = pd.DataFrame(kept, columns=COLUMNS)
    if frame.empty:
        return frame

    frame["date"] = pd.to_datetime(frame["date"])
    frame["amount"] = frame["amount"].astype(float)
    frame["quantity"] = pd.to_numeric(frame["quantity"]).round().astype("Int64")

    exact = int(frame.duplicated(subset=EXACT_KEY).sum())
    frame = frame.drop_duplicates(subset=EXACT_KEY)
    if exact:
        log.add("Exact duplicates removed", exact, "same date, shop, product, quantity and amount")

    loose = int(frame.duplicated(subset=DUPLICATE_KEY).sum())
    frame = frame.drop_duplicates(subset=DUPLICATE_KEY)
    if loose:
        log.add(
            "Duplicates removed by date, product, shop and amount",
            loose,
            "quantity differed; first row kept",
        )

    frame = frame.sort_values(["date", "shop", "product"], kind="stable").reset_index(drop=True)
    return frame
