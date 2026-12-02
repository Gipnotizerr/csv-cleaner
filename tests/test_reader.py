import pytest

from csvcleaner.reader import ReadError, detect_delimiter, read_csv_file


def write(path, text, encoding="utf-8"):
    path.write_bytes(text.encode(encoding))
    return path


def test_detects_comma_delimiter(tmp_path):
    path = write(tmp_path / "a.csv", "Date,Product,Total\n2026-01-01,Tea,10\n")
    table = read_csv_file(path)
    assert table.delimiter == ","
    assert table.header == ["Date", "Product", "Total"]


def test_detects_semicolon_delimiter(tmp_path):
    path = write(tmp_path / "a.csv", "Data;Produkt;Kwota\n01.01.2026;Herbata;12,50\n")
    table = read_csv_file(path)
    assert table.delimiter == ";"
    assert table.rows == [["01.01.2026", "Herbata", "12,50"]]


def test_detects_tab_delimiter(tmp_path):
    path = write(tmp_path / "a.csv", "Order date\tProduct\tTotal\n2026/01/01\tTea\t10.00\n")
    table = read_csv_file(path)
    assert table.delimiter == "\t"
    assert table.header == ["Order date", "Product", "Total"]


def test_reads_cp1250_with_polish_characters(tmp_path):
    path = write(
        tmp_path / "krakow.csv",
        "Produkt;Kwota\nMąka żytnia 1 kg;1 249,00 zł\nŁódź;5\n",
        encoding="cp1250",
    )
    table = read_csv_file(path)
    assert table.encoding == "cp1250"
    assert table.rows[0] == ["Mąka żytnia 1 kg", "1 249,00 zł"]
    assert table.rows[1][0] == "Łódź"


def test_utf8_bom_is_removed_from_header(tmp_path):
    path = write(tmp_path / "bom.csv", "﻿Date,Total\n2026-01-01,5\n", encoding="utf-8")
    table = read_csv_file(path)
    assert table.encoding == "utf-8-sig"
    assert table.header[0] == "Date"


def test_counts_empty_and_malformed_rows(tmp_path):
    path = write(
        tmp_path / "messy.csv",
        "Date,Product,Total\n"
        "2026-01-01,Tea,10\n"
        ",,\n"
        "2026-01-02,Tea, green,12\n"
        "2026-01-03,Coffee,8\n",
    )
    table = read_csv_file(path)
    assert len(table.rows) == 2
    assert table.empty_rows == 1
    assert table.malformed_rows == 1


def test_file_without_header_is_rejected(tmp_path):
    path = write(tmp_path / "blank.csv", "\n  \n")
    with pytest.raises(ReadError):
        read_csv_file(path)


@pytest.mark.parametrize(
    "line, expected",
    [("a,b,c", ","), ("a;b;c", ";"), ("a\tb\tc", "\t"), ("single", ",")],
)
def test_detect_delimiter(line, expected):
    assert detect_delimiter(line) == expected
