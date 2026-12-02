from csvcleaner.columns import map_columns, normalize_name
from csvcleaner.config import DEFAULT_CONFIG

ALIASES = DEFAULT_CONFIG["columns"]


def test_maps_english_and_polish_headers():
    result = map_columns(["Data", "Produkt", "Sklep", "Ilość", "Kwota", "Notes"], ALIASES)
    assert result.positions == {"date": 0, "product": 1, "shop": 2, "quantity": 3, "amount": 4}
    assert result.ignored == ["Notes"]
    assert result.missing == []


def test_matching_ignores_case_spacing_and_accents():
    assert normalize_name("  Order_DATE ") == "order date"
    assert normalize_name("Ilość") == "ilosc"
    result = map_columns(["ORDER-DATE", " Total "], ALIASES)
    assert result.positions == {"date": 0, "amount": 1}


def test_first_matching_column_wins():
    result = map_columns(["Date", "Order date", "Total"], ALIASES)
    assert result.positions["date"] == 0
    assert result.ignored == ["Order date"]


def test_reports_missing_required_columns():
    result = map_columns(["Product", "Shop"], ALIASES)
    assert result.missing == ["date", "amount"]


def test_shop_and_quantity_are_optional():
    result = map_columns(["date", "amount"], ALIASES)
    assert result.missing == []
    assert "shop" not in result.positions
    assert "quantity" not in result.positions


def test_custom_alias_from_config():
    aliases = {**ALIASES, "amount": ["brutto"]}
    result = map_columns(["Date", "Brutto"], aliases)
    assert result.positions["amount"] == 1
