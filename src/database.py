"""Tạo bản SQLite mới từ dữ liệu đã được pipeline làm sạch."""

import sqlite3
from contextlib import closing
from pathlib import Path

from .validate import CSV_COLUMNS


DATABASE_NAME = "c01.sqlite3"
SQL_DIR = Path(__file__).resolve().parents[1] / "sql"
LOAD_ORDER = ("calendar", "products", "orders", "lines", "returns")


def open_readonly(path):
    uri = Path(path).resolve().as_uri()
    return closing(sqlite3.connect(f"{uri}?mode=ro", uri=True))


def build_database(path, clean):
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        with connection:
            for table in LOAD_ORDER:
                columns = CSV_COLUMNS[table]
                placeholders = ", ".join("?" for _ in columns)
                rows = (tuple(None if row.values[column] == "" else row.values[column]
                              for column in columns) for row in clean[table])
                connection.executemany(
                    f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})", rows,
                )
            connection.execute((SQL_DIR / "load_events.sql").read_text(encoding="utf-8"))
            violations = connection.execute("PRAGMA foreign_key_check").fetchall()
            if violations:
                raise sqlite3.IntegrityError(f"foreign_key_check: {violations}")

            counts = {table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                      for table in LOAD_ORDER}
            expected = {table: len(clean[table]) for table in LOAD_ORDER}
            if counts != expected:
                raise sqlite3.IntegrityError(f"Số dòng SQLite {counts} khác bảng sạch {expected}.")

            events = {"SALE": 0, "RETURN": 0}
            events.update(connection.execute("SELECT event_type, COUNT(*) FROM fact_events GROUP BY event_type"))
            completed = {row.key for row in clean["orders"] if row.values["status"] == "COMPLETED"}
            expected_events = {"SALE": sum(row.values["order_id"] in completed for row in clean["lines"]),
                               "RETURN": len(clean["returns"])}
            if events != expected_events:
                raise sqlite3.IntegrityError(f"Số sự kiện SQLite {events} khác số dự kiến {expected_events}.")
    return {"foreign_key_check": "PASS", "rows": counts, "events": events}
