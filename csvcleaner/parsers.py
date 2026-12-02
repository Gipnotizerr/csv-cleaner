"""Reads the dates, amounts and text the way shops write them."""

from __future__ import annotations

import re
from datetime import date

_STANDARD_DATE = re.compile(r"\d{4}-\d{2}-\d{2}$")
_YEAR_FIRST = re.compile(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$")
_DAY_OR_MONTH_FIRST = re.compile(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})$")
_PLAIN_AMOUNT = re.compile(r"-?\d+(\.\d+)?$")
_NOT_NUMERIC = re.compile(r"[^0-9.,]")
_SPACES = re.compile(r"\s+")


def clean_text(value: str | None) -> str | None:
    """Collapse runs of whitespace and return None for a blank cell."""
    if value is None:
        return None
    text = _SPACES.sub(" ", str(value)).strip()
    return text or None


def _date_part(text: str) -> str:
    """Drop any time that follows the date."""
    return re.split(r"[ T]", text.strip(), maxsplit=1)[0]


def is_standard_date(text: str | None) -> bool:
    """True for YYYY-MM-DD, the only format that needs no conversion."""
    return bool(text) and _STANDARD_DATE.match(_date_part(text)) is not None


def parse_date(text: str | None, dayfirst: bool = False) -> date | None:
    """Parse 2026-03-01, 2026/03/01, 01.03.2026 or 03/01/2026.

    Dates where both numbers could be a day or a month follow dayfirst.
    Returns None if the text is not a real calendar date.
    """
    if not text:
        return None
    token = _date_part(text)

    match = _YEAR_FIRST.match(token)
    if match:
        year, month, day = (int(part) for part in match.groups())
    else:
        match = _DAY_OR_MONTH_FIRST.match(token)
        if not match:
            return None
        first, second, year = (int(part) for part in match.groups())
        if year < 100:
            year += 2000
        if first > 12:
            day, month = first, second
        elif second > 12:
            day, month = second, first
        elif dayfirst:
            day, month = first, second
        else:
            month, day = first, second

    try:
        return date(year, month, day)
    except ValueError:
        return None


def is_plain_amount(text: str) -> bool:
    """True for numbers such as 1234.5 that need no cleaning."""
    return _PLAIN_AMOUNT.match(text.strip()) is not None


def _to_decimal_string(digits: str) -> str:
    """Decide which separator is the decimal point and return a plain number."""
    has_dot = "." in digits
    has_comma = "," in digits
    if has_dot and has_comma:
        decimal = "." if digits.rfind(".") > digits.rfind(",") else ","
        thousands = "," if decimal == "." else "."
        return digits.replace(thousands, "").replace(decimal, ".")
    if has_dot or has_comma:
        separator = "." if has_dot else ","
        # several separators, or exactly three digits after one, means thousands
        fraction = digits.rpartition(separator)[2]
        if digits.count(separator) > 1 or len(fraction) == 3:
            return digits.replace(separator, "")
        return digits.replace(separator, ".")
    return digits


def parse_amount(text: str | None) -> float | None:
    """Parse '1 234,50 zł', '$1,234.50', '1234.5' or '(12,00)' into a float."""
    if not text:
        return None
    raw = str(text).strip()
    digits = _NOT_NUMERIC.sub("", raw)
    if not any(char.isdigit() for char in digits):
        return None
    try:
        value = float(_to_decimal_string(digits))
    except ValueError:
        return None
    if "-" in raw or "(" in raw:
        value = -value
    return round(value, 2)
