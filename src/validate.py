"""Đọc CSV, chuẩn hóa trường và kiểm tra tính toàn vẹn của dữ liệu C01."""

import csv
import hashlib
import io
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta

from .generate_data import CATEGORIES, CSV_COLUMNS, REGIONS


@dataclass
class SourceRow:
    table: str
    line: int
    source_data: dict
    values: dict
    extra_values: list
    reasons: list = field(default_factory=list)

    @property
    def key(self):
        return self.source_data.get(CSV_COLUMNS[self.table][0], "").strip()

    def reject(self, code, column):
        self.reasons.append({"code": code, "field": column})

    def location(self):
        return {"table": self.table, "source_file": f"{self.table}.csv",
                "source_line": self.line, "key": self.key}

    def rejection(self):
        return {**self.location(), "source_data": self.source_data,
                "extra_values": self.extra_values, "reasons": self.reasons}


def read_table(input_dir, table):
    path = input_dir / f"{table}.csv"
    columns = CSV_COLUMNS[table]
    report = {"source_file": path.name, "status": "NOT_READ", "sha256": None,
              "rows_read": None, "rows_kept": None, "rows_rejected": None, "errors": []}
    reader = None
    try:
        content = path.read_bytes()
        report["sha256"] = hashlib.sha256(content).hexdigest()
        reader = csv.reader(io.StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
        headers = [column.strip() for column in next(reader, [])]
        missing = [column for column in columns if column not in headers]
        duplicates = [column for column, count in Counter(headers).items() if count > 1]
        if missing:
            report["errors"].append({"code": "MISSING_COLUMNS", "columns": missing})
        if duplicates:
            report["errors"].append({"code": "DUPLICATE_COLUMNS", "columns": duplicates})
        if "" in headers:
            report["errors"].append({"code": "EMPTY_COLUMN_NAME"})
        if report["errors"]:
            report["status"] = "SCHEMA_ERROR"
            return [], report

        rows = []
        source_line = reader.line_num + 1
        for cells in reader:
            source = dict(zip(headers, cells))
            values = {column: source.get(column, "").strip() for column in columns}
            row = SourceRow(table, source_line, source, values, cells[len(headers):])
            if len(cells) != len(headers):
                row.reject("INVALID_FIELD_COUNT", None)
            rows.append(row)
            source_line = reader.line_num + 1
    except FileNotFoundError:
        report["errors"].append({"code": "MISSING_FILE"})
    except (OSError, UnicodeError, csv.Error) as error:
        report["errors"].append({"code": "UNREADABLE_CSV", "detail": str(error),
                                 "source_line": reader.line_num if reader else None})
    else:
        report.update(status="READ", rows_read=len(rows))
        return rows, report
    return [], report


def check_date(row):
    value = row.values["date"]
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError
        date.fromisoformat(value)
    except ValueError:
        if value or row.table != "calendar":
            row.reject("INVALID_DATE", "date")
        row.values["date"] = None


def check_integer(row, column):
    raw = row.values[column]
    row.values[column] = None
    if column == "cost" and not raw:
        return
    try:
        if not re.fullmatch(r"[+-]?[0-9]+", raw):
            raise ValueError
        value = int(raw)
    except ValueError:
        row.reject("INVALID_INTEGER", column)
        return
    if column == "qty" and value <= 0:
        row.reject("NEGATIVE_QTY" if value < 0 else "ZERO_QTY", column)
    elif value < 0:
        row.reject("NEGATIVE_MONEY", column)
    else:
        row.values[column] = value


def check_fields(table, rows):
    key_column = CSV_COLUMNS[table][0]
    counts = Counter(row.key for row in rows if row.key)
    for row in rows:
        if not row.key:
            row.reject("EMPTY_KEY", key_column)
        elif counts[row.key] > 1:
            row.reject("DUPLICATE_KEY", key_column)

        values = row.values
        if "date" in values:
            check_date(row)
        for column in ("qty", "unit_price", "cost", "discount_vnd", "refund_vnd"):
            if column in values:
                check_integer(row, column)

        if table == "orders":
            if values["region"] not in REGIONS:
                row.reject("INVALID_REGION", "region")
            if values["status"] not in ("COMPLETED", "CANCELLED"):
                row.reject("INVALID_STATUS", "status")
        elif table == "products" and values["category"] not in CATEGORIES:
            row.reject("INVALID_CATEGORY", "category")
        elif table == "lines":
            qty, price, discount = (values[column] for column in ("qty", "unit_price", "discount_vnd"))
            if None not in (qty, price, discount) and discount > qty * price:
                row.reject("DISCOUNT_EXCEEDS_SALE", "discount_vnd")


def index_valid(rows):
    return {row.key: row.values for row in rows if not row.reasons}


def check_reference(row, column, valid_keys, missing_code):
    value = row.values[column]
    if not value:
        row.reject("EMPTY_REFERENCE", column)
    elif value not in valid_keys:
        row.reject(missing_code, column)


def check_returns(rows, calendar, orders, lines):
    for row in rows:
        if row.values["date"] and row.values["date"] not in calendar:
            row.reject("UNKNOWN_DATE", "date")
        check_reference(row, "line_id", lines, "UNKNOWN_LINE")
        line = lines.get(row.values["line_id"])
        if line is None:
            continue
        order = orders[line["order_id"]]
        if order["status"] != "COMPLETED":
            row.reject("RETURN_ORDER_NOT_COMPLETED", "line_id")
        if row.values["date"] and row.values["date"] < order["date"]:
            row.reject("RETURN_BEFORE_SALE", "date")

    candidates = (row for row in rows if not row.reasons)
    totals = defaultdict(lambda: (0, 0))
    for row in sorted(candidates, key=lambda item: (item.values["date"], item.key)):
        values = row.values
        line_id = values["line_id"]
        line = lines[line_id]
        qty, refund = totals[line_id]
        next_qty, next_refund = qty + values["qty"], refund + values["refund_vnd"]
        if next_qty > line["qty"]:
            row.reject("RETURN_QTY_EXCEEDS_SALE", "qty")
        if next_refund > line["qty"] * line["unit_price"] - line["discount_vnd"]:
            row.reject("RETURN_REFUND_EXCEEDS_SALE", "refund_vnd")
        if not row.reasons:
            totals[line_id] = next_qty, next_refund


def validate_tables(tables):
    for table, rows in tables.items():
        check_fields(table, rows)

    calendar = index_valid(tables["calendar"])
    products = index_valid(tables["products"])
    for row in tables["orders"]:
        if row.values["date"] and row.values["date"] not in calendar:
            row.reject("UNKNOWN_DATE", "date")
    orders = index_valid(tables["orders"])
    for row in tables["lines"]:
        check_reference(row, "order_id", orders, "UNKNOWN_ORDER")
        check_reference(row, "product_id", products, "UNKNOWN_PRODUCT")
    lines = index_valid(tables["lines"])
    check_returns(tables["returns"], calendar, orders, lines)

    clean = {table: [row for row in rows if not row.reasons] for table, rows in tables.items()}
    rejected = [row for rows in tables.values() for row in rows if row.reasons]
    warnings = [{"code": "MISSING_COST", **row.location()}
                for row in clean["lines"] if row.values["cost"] is None]
    dates = sorted(date.fromisoformat(value) for value in calendar)
    one_day = timedelta(days=1)
    for first, second in zip(dates, dates[1:]):
        if second - first > one_day:
            warnings.append({"code": "CALENDAR_GAP", "from": (first + one_day).isoformat(),
                             "through": (second - one_day).isoformat()})
    return clean, rejected, warnings
