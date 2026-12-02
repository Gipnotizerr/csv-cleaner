from datetime import date

import pytest

from csvcleaner.parsers import clean_text, is_standard_date, parse_amount, parse_date


@pytest.mark.parametrize(
    "text, expected",
    [
        ("1234.5", 1234.5),
        ("89.99", 89.99),
        ("1 234,50 zł", 1234.5),
        ("1 234,50 zł", 1234.5),
        ("$1,234.50", 1234.5),
        ("1.234,56 EUR", 1234.56),
        ("1,250", 1250.0),
        ("-12,50", -12.5),
        ("(45.00)", -45.0),
        ("0", 0.0),
        ("", None),
        ("   ", None),
        ("n/a", None),
        (None, None),
    ],
)
def test_parse_amount(text, expected):
    assert parse_amount(text) == expected


@pytest.mark.parametrize(
    "text, dayfirst, expected",
    [
        ("2026-03-01", False, date(2026, 3, 1)),
        ("2026-03-01 14:20:00", False, date(2026, 3, 1)),
        ("2026/03/01", False, date(2026, 3, 1)),
        ("01.03.2026", True, date(2026, 3, 1)),
        ("03/01/2026", False, date(2026, 3, 1)),
        ("03/01/2026", True, date(2026, 1, 3)),
        ("13/01/2026", False, date(2026, 1, 13)),
        ("1.3.26", True, date(2026, 3, 1)),
        ("31.02.2026", True, None),
        ("2026-02-30", False, None),
        ("soon", True, None),
        ("", True, None),
        (None, True, None),
    ],
)
def test_parse_date(text, dayfirst, expected):
    assert parse_date(text, dayfirst) == expected


def test_standard_dates_are_recognised():
    assert is_standard_date("2026-03-01")
    assert is_standard_date("2026-03-01 10:00")
    assert not is_standard_date("01.03.2026")
    assert not is_standard_date(None)


def test_clean_text_collapses_whitespace():
    assert clean_text("  Kraków   Centrum  ") == "Kraków Centrum"
    assert clean_text("   ") is None
    assert clean_text(None) is None
