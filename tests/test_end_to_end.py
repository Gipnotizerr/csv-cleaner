import zipfile

import openpyxl
import pytest

from csvcleaner.cli import main
from csvcleaner.config import ConfigError, load_config


def write(path, text, encoding="utf-8"):
    path.write_bytes(text.encode(encoding))


@pytest.fixture
def exports(tmp_path):
    folder = tmp_path / "exports"
    folder.mkdir()
    write(
        folder / "warszawa.csv",
        "Order date,Product,Quantity,Total\n"
        '2026-01-03,Coffee,2,"1,249.00"\n'
        '2026-01-03,Coffee,2,"1,249.00"\n'
        "05/01/2026,Milk,3,17.97\n",
    )
    write(
        folder / "krakow.csv",
        "Data;Produkt;Sklep;Ilość;Kwota\n"
        "14.01.2026;Kawa;Kraków Centrum ;2;1 249,00 zł\n"
        "14.01.2026;Mleko;Kraków Centrum;4;23,96 zł\n",
        encoding="cp1250",
    )
    write(
        folder / "online.csv",
        "Order date\tProduct\tShop\tTotal\tqty\n"
        "2026/01/04\tCafé mix\t\t44.90\t2\n",
        encoding="latin-1",
    )
    return folder


def test_end_to_end_report(exports, tmp_path):
    output = tmp_path / "out" / "report.xlsx"
    code = main([str(exports), "-o", str(output), "--dayfirst"])
    assert code == 0

    workbook = openpyxl.load_workbook(output, data_only=True)
    assert workbook.sheetnames == ["Data", "Summary", "Chart", "Log"]

    data = workbook["Data"]
    assert data.freeze_panes == "A2"
    assert data.max_row - 1 == 5  # header row excluded

    summary = {
        row[0]: row[1:3]
        for row in workbook["Summary"].iter_rows(values_only=True)
        if row[0] in {"Warszawa", "Kraków Centrum", "Online", "Total"}
    }
    assert summary["Warszawa"][0] == 2
    assert summary["Warszawa"][1] == pytest.approx(1266.97)
    assert summary["Kraków Centrum"][1] == pytest.approx(1272.96)
    assert summary["Online"][1] == pytest.approx(44.90)
    assert summary["Total"][1] == pytest.approx(2584.83)

    with zipfile.ZipFile(output) as archive:
        assert any(name.startswith("xl/charts/chart") for name in archive.namelist())


def test_clean_csv_is_written_next_to_report(exports, tmp_path):
    output = tmp_path / "report.xlsx"
    assert main([str(exports), "-o", str(output), "--dayfirst"]) == 0
    text = (tmp_path / "report.csv").read_text(encoding="utf-8-sig")
    lines = text.strip().splitlines()
    assert lines[0] == "date,shop,product,quantity,amount,source"
    assert len(lines) == 6


def test_single_file_input(exports, tmp_path):
    output = tmp_path / "single.xlsx"
    code = main([str(exports / "online.csv"), "-o", str(output)])
    assert code == 0
    assert (tmp_path / "single.csv").exists()


def test_empty_folder_returns_error(tmp_path, capsys):
    folder = tmp_path / "empty"
    folder.mkdir()
    code = main([str(folder), "-o", str(tmp_path / "x.xlsx")])
    assert code == 1
    assert "no CSV files" in capsys.readouterr().err


def test_file_missing_required_column_is_skipped(exports, tmp_path):
    write(exports / "notes.csv", "Comment,Rating\nnice,5\n")
    output = tmp_path / "report.xlsx"
    assert main([str(exports), "-o", str(output), "--dayfirst"]) == 0
    log_text = " ".join(
        str(cell)
        for row in openpyxl.load_workbook(output)["Log"].iter_rows(values_only=True)
        for cell in row
    )
    assert "notes.csv: no column for date, amount" in log_text


def test_config_file_adds_aliases(exports, tmp_path):
    config = tmp_path / "config.json"
    config.write_text('{"columns": {"amount": ["brutto"]}}', encoding="utf-8")
    write(exports / "brutto.csv", "Date,Brutto\n2026-02-01,10.50\n")
    output = tmp_path / "cfg.xlsx"
    assert main([str(exports), "-o", str(output), "--dayfirst", "--config", str(config)]) == 0


def test_config_rejects_unknown_options(tmp_path):
    config = tmp_path / "bad.json"
    config.write_text('{"colour": "red"}', encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(config)
