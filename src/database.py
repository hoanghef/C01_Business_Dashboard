"""Tạo bản SQLite mới từ dữ liệu đã được pipeline làm sạch."""

import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from .validate import CSV_COLUMNS


DATABASE_NAME = "c01.sqlite3"
SQL_DIR = Path(__file__).resolve().parents[1] / "sql"
LOAD_ORDER = ("calendar", "products", "orders", "lines", "returns")


class OutputUnavailable(Exception):
    """Đầu ra pipeline chưa sẵn sàng để đọc."""


def default_output_dir():
    return Path(os.environ.get("C01_OUTPUT_DIR") or SQL_DIR.parent / "data").resolve()


def _file_version(path):
    info = path.stat()
    return info.st_ino, info.st_mtime_ns, info.st_size


def published_output(output_dir):
    if (output_dir / ".c01-validation.lock").exists():
        raise OutputUnavailable("Pipeline đang chạy. Hãy thử lại sau khi pipeline hoàn tất.")
    report = output_dir / "quality_report.json"
    db_path = output_dir / "processed" / DATABASE_NAME
    try:
        report_version = _file_version(report)
        quality = json.loads(report.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise OutputUnavailable("Chưa có báo cáo chất lượng. Hãy chạy pipeline trước.") from error
    except (OSError, UnicodeError, ValueError) as error:
        raise OutputUnavailable("Không đọc được quality_report.json. Hãy chạy lại pipeline.") from error
    if not isinstance(quality, dict):
        raise OutputUnavailable("Báo cáo chất lượng không hợp lệ. Hãy chạy lại pipeline.")
    if quality.get("status") == "IN_PROGRESS":
        raise OutputUnavailable("Pipeline đang xử lý. Hãy thử lại sau khi pipeline hoàn tất.")
    if quality.get("status") == "FAILED":
        errors = [f"{entry['source_file']} · {issue['code']} " + ", ".join(issue.get("columns", []))
                  for entry in quality.get("files", {}).values() for issue in entry.get("errors", [])]
        reason = " | ".join(errors) or "Xem lý do trong quality_report.json."
        raise OutputUnavailable(f"Lần chạy pipeline gần nhất thất bại (FAILED). {reason}")
    if quality.get("status") != "SUCCESS":
        raise OutputUnavailable("Đầu ra chưa được xác nhận thành công. Hãy chạy lại pipeline.")
    try:
        return db_path, (report_version, _file_version(db_path))
    except FileNotFoundError as error:
        raise OutputUnavailable("Chưa có SQLite. Hãy chạy pipeline để tạo processed/c01.sqlite3.") from error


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
