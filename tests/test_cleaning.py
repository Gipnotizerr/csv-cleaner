from csvcleaner.cleaning import CleaningLog, clean_records


def record(**overrides):
    base = {
        "date": "2026-03-01",
        "shop": "Warszawa",
        "product": "Coffee",
        "quantity": "1",
        "amount": "10.00",
        "source": "a.csv",
        "fallback_shop": None,
    }
    base.update(overrides)
    return base


def logged(log, step):
    return sum(entry.rows for entry in log.entries if entry.step.startswith(step))


def test_exact_duplicates_are_removed_across_files():
    log = CleaningLog()
    data = clean_records(
        [record(), record(source="b.csv")], dayfirst=False, log=log
    )
    assert len(data) == 1
    assert logged(log, "Exact duplicates") == 1


def test_same_sale_with_different_quantity_is_a_duplicate():
    log = CleaningLog()
    data = clean_records(
        [record(quantity="3"), record(quantity="4")], dayfirst=False, log=log
    )
    assert len(data) == 1
    assert data.iloc[0]["quantity"] == 3
    assert logged(log, "Duplicates removed") == 1


def test_different_products_are_kept():
    log = CleaningLog()
    data = clean_records(
        [record(), record(product="Tea")], dayfirst=False, log=log
    )
    assert len(data) == 2


def test_unreadable_rows_are_dropped_and_logged():
    log = CleaningLog()
    data = clean_records(
        [
            record(),
            record(date="31.02.2026", product="Tea"),
            record(amount="n/a", product="Milk"),
        ],
        dayfirst=True,
        log=log,
    )
    assert len(data) == 1
    assert logged(log, "Rows dropped: unreadable date") == 1
    assert logged(log, "Rows dropped: unreadable amount") == 1


def test_values_are_trimmed_and_parsed():
    log = CleaningLog()
    data = clean_records(
        [record(shop="  Kraków   Centrum ", date="01.03.2026", amount="1 249,00 zł")],
        dayfirst=True,
        log=log,
    )
    row = data.iloc[0]
    assert row["shop"] == "Kraków Centrum"
    assert row["date"].strftime("%Y-%m-%d") == "2026-03-01"
    assert row["amount"] == 1249.0
    assert logged(log, "Cells with extra whitespace") == 1
    assert logged(log, "Dates converted") == 1
    assert logged(log, "Amounts converted") == 1


def test_missing_shop_is_filled_from_file_name():
    log = CleaningLog()
    data = clean_records(
        [record(shop=None, fallback_shop="Krakow")], dayfirst=False, log=log
    )
    assert data.iloc[0]["shop"] == "Krakow"
    assert logged(log, "Shop filled") == 1


def test_missing_shop_without_fallback_becomes_unknown():
    log = CleaningLog()
    data = clean_records([record(shop="")], dayfirst=False, log=log)
    assert data.iloc[0]["shop"] == "Unknown"
    assert logged(log, "Shop missing") == 1


def test_output_is_sorted_by_date_and_shop():
    log = CleaningLog()
    data = clean_records(
        [
            record(date="2026-02-01", product="B"),
            record(date="2026-01-15", product="A"),
        ],
        dayfirst=False,
        log=log,
    )
    assert list(data["date"].dt.strftime("%m-%d")) == ["01-15", "02-01"]
