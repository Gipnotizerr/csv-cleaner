# csv-cleaner

Merge sales exports from several shops into one clean dataset and an Excel report with a chart.

Every shop or point-of-sale system exports data its own way: different separators, different encodings, column names in English or Polish, dates written three different ways, amounts with spaces and currency signs. Combining them by hand in Excel means fixing the same problems every month. `csv-cleaner` does that work in one command and writes down every change it makes.

## Before and after

The three sample files in `examples/data/` are deliberately messy. Here is what a few of their rows look like before and after the run:

| Raw input (file) | Cleaned output row |
| --- | --- |
| `05/03/2026,Espresso cups,5,74.95` (warszawa.csv) | `2026-03-05,Warszawa,Espresso cups,5,74.95` |
| `14.01.2026;Kawa ziarnista 1 kg;Kraków Centrum ;2;1 249,00 zł` (krakow.csv, cp1250) | `2026-01-14,Kraków Centrum,Kawa ziarnista 1 kg,2,1249.00` |
| `2026/01/04` tab `Café mix 500 g` tab tab `44.90` tab `2` (online.csv) | `2026-01-04,Online,Café mix 500 g,2,44.90` |
| `2026-01-03,Coffee beans 1 kg,2,"1,249.00"` (listed twice in warszawa.csv) | one row, `2026-01-03,Warszawa,Coffee beans 1 kg,2,1249.00` |
| `31/02/2026,Oat milk 1 l,1,5.99` (warszawa.csv) | dropped, logged as an unreadable date |

The full run reads 3 files, drops 1 unreadable date, 2 unreadable amounts and 3 duplicate rows, and writes 32 rows. The complete log is in the `Log` sheet of `examples/sample_report.xlsx`.

## Features

- Reads a folder or a list of CSV files.
- Detects the delimiter (`,`, `;` or tab) and the encoding (`utf-8`, `utf-8-sig`, `cp1250`, `latin-1`).
- Matches column names through aliases, so `Date`, `data` and `Order date` all become `date`. Matching ignores case, spacing, underscores and accents.
- Fills a missing shop column from the file name.
- Trims whitespace and reads dates in several formats, with a switch for day-first dates.
- Reads amounts such as `1 234,50 zł`, `$1,234.50`, `1234.5` and `(12,00)`.
- Skips empty rows and rows with the wrong number of fields, and removes exact duplicates and duplicates by date, product, shop and amount.
- Writes a clean CSV and an Excel report with four sheets:
  - **Data**: a filterable table with a frozen header and date and currency formats.
  - **Summary**: totals per shop and per month.
  - **Chart**: a native Excel column chart of monthly totals per shop.
  - **Log**: every cleaning step with the number of rows it touched.

## Installation

Python 3.10 or newer is required.

```bash
cd csv-cleaner
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

Merge a whole folder:

```bash
python -m csvcleaner examples/data -o report.xlsx --dayfirst --config config.json
```

Merge specific files:

```bash
python -m csvcleaner shop_a.csv shop_b.csv -o report.xlsx
```

The command writes `report.xlsx` and, next to it, `report.csv`. Use `--csv` to choose another path for the CSV.

| Option | Meaning |
| --- | --- |
| `inputs` | One or more folders or CSV files |
| `-o`, `--output` | Excel report path (default `report.xlsx`) |
| `--csv` | Clean CSV path (default: same name as the report, `.csv`) |
| `--dayfirst` | Read ambiguous dates such as `03/01/2026` as day first |
| `--config` | JSON file with aliases and options (built-in defaults are used if omitted) |

## Configuration

`config.json` controls how columns are recognised and a few options:

```json
{
  "dayfirst": false,
  "shop_from_filename": true,
  "currency": "PLN",
  "columns": {
    "date": ["data", "order date", "sale date", "datum"],
    "shop": ["sklep", "store", "location"],
    "product": ["produkt", "item", "nazwa"],
    "quantity": ["qty", "ilosc", "liczba"],
    "amount": ["kwota", "total", "value", "wartosc", "sum"]
  }
}
```

- `columns` maps each standard column (`date`, `shop`, `product`, `quantity`, `amount`) to the header names that mean the same thing. The standard name always counts as an alias. The first matching column in a file is used, and any other match is listed in the log as ignored. Give a list of names in your own language, and the tool will pick them up. A config file only needs the keys you want to change; a list you give for a column replaces the default list for that column.
- `dayfirst` sets the default for ambiguous dates. Dates with a number above 12 in the first or second place are always read correctly, whatever this setting is.
- `shop_from_filename` uses the file name as the shop when the file has no shop column or the cell is empty. `krakow_sklep.csv` gives the shop `Krakow Sklep`.
- `currency` is only used for the label in the Excel number formats. Amounts are not converted between currencies.

## Limits to know about

- Currencies are not converted. If one shop exports dollars and another exports złoty, the totals will mix them.
- Encodings are tried in the order `utf-8-sig`, `utf-8`, `cp1250`, `latin-1`. `cp1250` accepts almost any byte, so a `latin-1` file that contains letters where the two encodings differ will be read as `cp1250`.
- Dropping duplicates by date, product, shop and amount removes two genuine sales of the same product at the same price on the same day. The log counts these, so you can check them.

## Project structure

```
csv-cleaner/
├── csvcleaner/
│   ├── __main__.py     # python -m csvcleaner
│   ├── cli.py          # command line options and output
│   ├── config.py       # defaults and config file loading
│   ├── reader.py       # delimiter and encoding detection
│   ├── columns.py      # column name matching
│   ├── parsers.py      # dates, amounts and text
│   ├── cleaning.py     # cleaning steps, duplicates and the log
│   ├── pipeline.py     # ties the steps together
│   └── report.py       # clean CSV and Excel report
├── examples/
│   ├── data/           # three messy sample exports
│   ├── sample_clean.csv
│   └── sample_report.xlsx
├── tests/              # pytest suite
├── config.json
├── requirements.txt
└── LICENSE
```

## Running the tests

```bash
python -m pytest -q
```

## License

MIT. See [LICENSE](LICENSE).
