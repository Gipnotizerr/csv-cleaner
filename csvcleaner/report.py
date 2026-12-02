"""Writes the clean CSV and the Excel report."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell

from .cleaning import COLUMNS, CleaningLog

DATA_HEADERS = {
    "date": "Date",
    "shop": "Shop",
    "product": "Product",
    "quantity": "Quantity",
    "amount": "Amount",
    "source": "Source",
}


def write_csv(data: pd.DataFrame, path: str | Path) -> None:
    data.to_csv(
        path,
        columns=COLUMNS,
        index=False,
        date_format="%Y-%m-%d",
        float_format="%.2f",
        encoding="utf-8-sig",
    )


def _formats(workbook: xlsxwriter.Workbook, currency: str) -> dict[str, Any]:
    money = f'#,##0.00 "{currency}"'
    return {
        "header": workbook.add_format(
            {"bold": True, "bg_color": "#DDE7F0", "border": 1, "valign": "vcenter"}
        ),
        "title": workbook.add_format({"bold": True, "font_size": 12}),
        "date": workbook.add_format({"num_format": "yyyy-mm-dd"}),
        "money": workbook.add_format({"num_format": money}),
        "count": workbook.add_format({"num_format": "0"}),
        "total_label": workbook.add_format({"bold": True, "top": 1}),
        "total_money": workbook.add_format({"bold": True, "top": 1, "num_format": money}),
        "total_count": workbook.add_format({"bold": True, "top": 1, "num_format": "0"}),
    }


def _write_data(workbook: xlsxwriter.Workbook, data: pd.DataFrame, formats: dict) -> None:
    sheet = workbook.add_worksheet("Data")
    column_formats = {"date": formats["date"], "amount": formats["money"], "quantity": formats["count"]}
    columns = []
    for key in COLUMNS:
        spec: dict[str, Any] = {"header": DATA_HEADERS[key]}
        if key in column_formats:
            spec["format"] = column_formats[key]
        columns.append(spec)

    rows = [
        [
            item.date.to_pydatetime(),
            item.shop,
            item.product,
            None if pd.isna(item.quantity) else int(item.quantity),
            float(item.amount),
            item.source,
        ]
        for item in data.itertuples(index=False)
    ]
    sheet.add_table(
        0,
        0,
        len(rows),
        len(COLUMNS) - 1,
        {"name": "Sales", "columns": columns, "data": rows, "style": "Table Style Medium 2"},
    )
    sheet.freeze_panes(1, 0)
    for col, width in enumerate([12, 22, 34, 11, 16, 24]):
        sheet.set_column(col, col, width)


def _write_shop_totals(sheet, data: pd.DataFrame, formats: dict, start: int) -> int:
    by_shop = (
        data.groupby("shop")
        .agg(orders=("amount", "size"), total=("amount", "sum"))
        .sort_values("total", ascending=False)
    )
    sheet.write(start, 0, "Totals by shop", formats["title"])
    sheet.write_row(start + 1, 0, ["Shop", "Orders", "Total"], formats["header"])

    first = start + 2
    row = first
    for shop, item in by_shop.iterrows():
        sheet.write(row, 0, shop)
        sheet.write_number(row, 1, int(item["orders"]), formats["count"])
        sheet.write_number(row, 2, round(float(item["total"]), 2), formats["money"])
        row += 1

    last = row - 1
    sheet.write(row, 0, "Total", formats["total_label"])
    sheet.write_formula(
        row, 1, f"=SUM({xl_rowcol_to_cell(first, 1)}:{xl_rowcol_to_cell(last, 1)})",
        formats["total_count"], int(by_shop["orders"].sum()),
    )
    sheet.write_formula(
        row, 2, f"=SUM({xl_rowcol_to_cell(first, 2)}:{xl_rowcol_to_cell(last, 2)})",
        formats["total_money"], round(float(by_shop["total"].sum()), 2),
    )
    return row + 2


def _write_monthly(sheet, data: pd.DataFrame, formats: dict, start: int) -> dict[str, Any]:
    months = data.assign(month=data["date"].dt.strftime("%Y-%m")).pivot_table(
        index="month", columns="shop", values="amount", aggfunc="sum", fill_value=0
    )
    shops = list(months.columns)
    total_col = len(shops) + 1

    sheet.write(start, 0, "Monthly totals", formats["title"])
    header = start + 1
    sheet.write(header, 0, "Month", formats["header"])
    for col, shop in enumerate(shops, start=1):
        sheet.write(header, col, shop, formats["header"])
    sheet.write(header, total_col, "Total", formats["header"])

    first = header + 1
    for offset, (month, values) in enumerate(months.iterrows()):
        row = first + offset
        sheet.write(row, 0, month)
        for col, shop in enumerate(shops, start=1):
            sheet.write_number(row, col, round(float(values[shop]), 2), formats["money"])
        sheet.write_formula(
            row, total_col,
            f"=SUM({xl_rowcol_to_cell(row, 1)}:{xl_rowcol_to_cell(row, total_col - 1)})",
            formats["money"], round(float(values.sum()), 2),
        )

    last = first + len(months) - 1
    totals = last + 1
    sheet.write(totals, 0, "All months", formats["total_label"])
    for col in range(1, total_col + 1):
        if col == total_col:
            column_sum = float(months.values.sum())
        else:
            column_sum = float(months.iloc[:, col - 1].sum())
        sheet.write_formula(
            totals, col,
            f"=SUM({xl_rowcol_to_cell(first, col)}:{xl_rowcol_to_cell(last, col)})",
            formats["total_money"], round(column_sum, 2),
        )
    return {"header": header, "first": first, "last": last, "shops": shops}


def _write_summary(workbook: xlsxwriter.Workbook, data: pd.DataFrame, formats: dict) -> dict:
    sheet = workbook.add_worksheet("Summary")
    sheet.set_column(0, 0, 18)
    sheet.set_column(1, 6, 16)
    next_row = _write_shop_totals(sheet, data, formats, start=0)
    return _write_monthly(sheet, data, formats, start=next_row)


def _write_chart(workbook: xlsxwriter.Workbook, layout: dict, currency: str) -> None:
    chart = workbook.add_chart({"type": "column"})
    for offset, shop in enumerate(layout["shops"], start=1):
        chart.add_series(
            {
                "name": ["Summary", layout["header"], offset],
                "categories": ["Summary", layout["first"], 0, layout["last"], 0],
                "values": ["Summary", layout["first"], offset, layout["last"], offset],
            }
        )
    chart.set_title({"name": "Monthly sales by shop"})
    chart.set_x_axis({"name": "Month"})
    chart.set_y_axis({"name": f"Amount ({currency})", "num_format": "#,##0"})
    chart.set_legend({"position": "bottom"})
    chart.set_size({"width": 900, "height": 460})

    sheet = workbook.add_worksheet("Chart")
    sheet.insert_chart("B2", chart)


def _write_log(workbook: xlsxwriter.Workbook, log: CleaningLog, formats: dict) -> None:
    sheet = workbook.add_worksheet("Log")
    sheet.write_row(0, 0, ["Step", "Rows", "Details"], formats["header"])
    for row, entry in enumerate(log.entries, start=1):
        sheet.write(row, 0, entry.step)
        sheet.write_number(row, 1, entry.rows, formats["count"])
        sheet.write(row, 2, entry.details)
    sheet.set_column(0, 0, 52)
    sheet.set_column(1, 1, 10)
    sheet.set_column(2, 2, 70)
    sheet.freeze_panes(1, 0)


def write_excel(data: pd.DataFrame, log: CleaningLog, path: str | Path, currency: str = "PLN") -> None:
    workbook = xlsxwriter.Workbook(str(path))
    try:
        formats = _formats(workbook, currency)
        _write_data(workbook, data, formats)
        layout = _write_summary(workbook, data, formats)
        _write_chart(workbook, layout, currency)
        _write_log(workbook, log, formats)
    finally:
        workbook.close()
