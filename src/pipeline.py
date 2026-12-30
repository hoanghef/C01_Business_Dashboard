"""Chạy US01–US04, xuất dữ liệu sạch và SQLite cho C01."""

import argparse
import csv
import json
import shutil
import sqlite3
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from .database import DATABASE_NAME, build_database
from .validate import CSV_COLUMNS, read_table, validate_tables


REPORT_NAME = "quality_report.json"
REJECTED_NAME = "rejected_rows.jsonl"
TRACE_COLUMNS = ("table", "source_file", "source_line", "key")


def write_csv(path, columns, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_report(path, report):
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def publish_report(report, staging, output_dir):
    path = staging / REPORT_NAME
    write_report(path, report)
    path.replace(output_dir / REPORT_NAME)


def stage_data(clean, rejected, staging):
    for table, rows in clean.items():
        write_csv(staging / f"{table}.csv", CSV_COLUMNS[table], (row.values for row in rows))
    write_csv(staging / "source_rows.csv", TRACE_COLUMNS,
              (row.location() for rows in clean.values() for row in rows))
    with (staging / REJECTED_NAME).open("w", encoding="utf-8", newline="\n") as stream:
        for row in rejected:
            stream.write(json.dumps(row.rejection(), ensure_ascii=False) + "\n")


def publish_outputs(staging, output_dir):
    destinations = [
        output_dir / "processed" / DATABASE_NAME,
        *(output_dir / "clean" / f"{table}.csv" for table in CSV_COLUMNS),
        output_dir / "clean" / "source_rows.csv",
        output_dir / "rejected" / REJECTED_NAME,
        output_dir / REPORT_NAME,
    ]
    backups = staging / "backups"
    backups.mkdir()
    for destination in destinations:
        destination.parent.mkdir(exist_ok=True)
        if destination.is_symlink():
            raise OSError(f"Đầu ra không được là liên kết: {destination}")
        if destination.exists():
            shutil.copy2(destination, backups / destination.name)

    published = []
    try:
        for destination in destinations:
            (staging / destination.name).replace(destination)
            published.append(destination)
    except OSError:
        for destination in reversed(published):
            backup = backups / destination.name
            if backup.exists():
                backup.replace(destination)
            else:
                destination.unlink(missing_ok=True)
        raise


def process(input_dir, output_dir, staging):
    tables, input_reports = {}, {}
    for table in CSV_COLUMNS:
        tables[table], input_reports[table] = read_table(input_dir, table)
    report = {"status": "FAILED", "files": input_reports, "warnings": []}
    if any(entry["errors"] for entry in input_reports.values()):
        publish_report(report, staging, output_dir)
        return report

    # Một bộ đầu ra chỉ có hiệu lực khi báo cáo SUCCESS được công bố cuối cùng.
    publish_report({"status": "IN_PROGRESS", "files": input_reports}, staging, output_dir)
    clean, rejected, warnings = validate_tables(tables)
    rejected_counts = Counter(row.table for row in rejected)
    for table, entry in input_reports.items():
        kept = len(clean[table])
        discarded = rejected_counts[table]
        entry.update(rows_kept=kept, rows_rejected=discarded,
                     balanced=entry["rows_read"] == kept + discarded)
    report.update(warnings=warnings, rejected_rows=len(rejected))
    database_path = f"processed/{DATABASE_NAME}"
    try:
        report["sqlite"] = {"path": database_path, **build_database(staging / DATABASE_NAME, clean)}
    except (sqlite3.Error, OverflowError, OSError) as error:
        report["sqlite"] = {"path": database_path, "error": str(error)}
        report["output_error"] = f"SQLITE_LOAD_FAILED: {error}"
        publish_report(report, staging, output_dir)
        return report

    completed_report = {**report, "status": "SUCCESS"}
    try:
        stage_data(clean, rejected, staging)
        write_report(staging / REPORT_NAME, completed_report)
        publish_outputs(staging, output_dir)
    except OSError as error:
        report["output_error"] = str(error)
        publish_report(report, staging, output_dir)
        return report
    return completed_report


def run_pipeline(input_dir, output_dir):
    input_dir, output_dir = input_dir.resolve(), output_dir.resolve()
    project_data = Path(__file__).resolve().parents[1] / "data"
    protected = (input_dir, (project_data / "raw").resolve(), (project_data / "fixtures").resolve())
    for target in (output_dir, output_dir / "clean", output_dir / "rejected", output_dir / "processed"):
        actual = target.resolve()
        if actual != target or any(actual.is_relative_to(path) for path in protected):
            raise ValueError("Chọn --output-dir bên ngoài thư mục nguồn và không qua liên kết.")
    output_dir.mkdir(parents=True, exist_ok=True)
    lock = output_dir / ".c01-validation.lock"
    try:
        lock.mkdir()
    except FileExistsError as error:
        raise ValueError("Đầu ra đang được xử lý. Hãy chọn --output-dir khác.") from error
    try:
        with TemporaryDirectory(prefix=".c01-validation-", dir=output_dir) as temp:
            return process(input_dir, output_dir, Path(temp))
    finally:
        lock.rmdir()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=Path("data/raw"),
                        help="Thư mục chứa năm tệp CSV. Mặc định là data/raw.")
    parser.add_argument("--output-dir", type=Path, default=Path("data"),
                        help="Thư mục chứa clean, rejected, processed và báo cáo. Mặc định là data.")
    args = parser.parse_args()
    try:
        report = run_pipeline(args.input_dir, args.output_dir)
    except (OSError, ValueError) as error:
        parser.exit(1, f"FAILED: {error}\n")
    if report["status"] != "SUCCESS":
        for entry in report["files"].values():
            for error in entry["errors"]:
                context = error.get("columns") or [error.get("detail", "")]
                print(f"{entry['source_file']}: {error['code']} {' '.join(context)}", file=sys.stderr)
        if "output_error" in report:
            print(report["output_error"], file=sys.stderr)
        parser.exit(2, f"FAILED: xem {args.output_dir / REPORT_NAME}.\n")

    print(f"SUCCESS: {args.output_dir / REPORT_NAME}")
    for table, entry in report["files"].items():
        print(f"{table}: đọc {entry['rows_read']}, giữ {entry['rows_kept']}, "
              f"cách ly {entry['rows_rejected']}.")
    database = report["sqlite"]
    print(f"SQLite: {args.output_dir / database['path']} | "
          f"SALE {database['events']['SALE']}, RETURN {database['events']['RETURN']}.")
    if report["warnings"]:
        print(f"Cảnh báo: {len(report['warnings'])}. Xem chi tiết trong báo cáo.")


if __name__ == "__main__":
    main()
