"""Đối soát KPI ứng dụng với SQL tính độc lập từ các bảng sạch."""

import argparse
import csv
import json
import sqlite3
import sys
from datetime import date
from pathlib import Path

from .database import SQL_DIR, OutputUnavailable, default_output_dir, open_readonly, published_output
from .metrics import calculate_kpis


GROUPS = {None: "Tổng", "month": "Tháng", "category": "Danh mục", "region": "Khu vực"}
KPI_LABELS = {
    "net_revenue_vnd": "Doanh thu thuần (VND)", "net_cost_vnd": "Giá vốn ròng (VND)",
    "gross_profit_vnd": "Lợi nhuận gộp (VND)", "completed_orders": "Số đơn hoàn thành",
}
COST_LABELS = {"OK": "Đủ dữ liệu giá vốn", "EMPTY": "Kỳ trống", "MISSING_COST": "Thiếu dữ liệu giá vốn"}
MATCH = "Khớp"
MISMATCH = "Không khớp"
MISSING_COST = "Thiếu dữ liệu giá vốn"
REPORT_COLUMNS = ("Phạm vi", "KPI", "Ứng dụng", "SQL", "Sai lệch (Ứng dụng − SQL)", "Trạng thái")


def sql_kpis(connection, *, group_by=None, start_date=None, end_date=None, categories=None, regions=None,
             include_sources=False):
    """Chạy SQL từ bảng sạch. Phạm vi ngày và lựa chọn giống API KPI."""
    if group_by not in GROUPS:
        raise ValueError("group_by phải là None, 'month', 'category' hoặc 'region'.")
    query = (SQL_DIR / "reconcile.sql").read_text(encoding="utf-8")
    params = {
        "group_by": group_by or "total",
        "start_date": start_date.isoformat() if isinstance(start_date, date) else start_date,
        "end_date": end_date.isoformat() if isinstance(end_date, date) else end_date,
        "categories": json.dumps(categories) if categories is not None else None,
        "regions": json.dumps(regions) if regions is not None else None,
        "include_sources": include_sources,
    }
    cursor = connection.execute(query, params)
    columns = [column[0] for column in cursor.description]
    rows = []
    for values in cursor:
        row = dict(zip(columns, values))
        if any(row[key] is not None and type(row[key]) is not int for key in KPI_LABELS):
            raise sqlite3.DataError("KPI SQL nằm ngoài miền số nguyên SQLite.")
        sources = row.pop("sources_json")
        if include_sources:
            row["sources"] = json.loads(sources) if sources is not None else []
        rows.append(row)
    return rows


def compare_kpis(application_rows, sql_rows, group_by=None):
    """So sánh hai tập kết quả. Thiếu hẳn một nhóm luôn là sai lệch."""
    application = {row["group"]: row for row in application_rows}
    independent = {row["group"]: row for row in sql_rows}
    comparisons = []
    for group in sorted(application.keys() | independent.keys(), key=lambda value: value or ""):
        app, sql = application.get(group, {}), independent.get(group, {})
        app_status, sql_status = app.get("status"), sql.get("status")
        scope = {"group_by": group_by, "group": group}
        for kpi in KPI_LABELS:
            app_value, sql_value = app.get(kpi), sql.get(kpi)
            delta = app_value - sql_value if app_value is not None and sql_value is not None else None
            status = MATCH if delta == 0 else MISMATCH
            if kpi in ("net_cost_vnd", "gross_profit_vnd") and "MISSING_COST" in (app_status, sql_status):
                both_missing = app_status == sql_status and app_value is None and sql_value is None
                status = MISSING_COST if both_missing else MISMATCH
            comparisons.append({**scope, "kpi": kpi, "application": app_value, "sql": sql_value,
                                "difference": delta, "status": status})

        same_status = app_status == sql_status and app.get("missing_cost_events") == sql.get("missing_cost_events")
        comparisons.append({**scope, "kpi": "cost_status", "application": cost_state(app), "sql": cost_state(sql),
                            "difference": None, "status": MATCH if same_status else MISMATCH})
    return comparisons


def cost_state(row):
    status = row.get("status")
    if status == "MISSING_COST":
        return f"{MISSING_COST} ({row['missing_cost_events']} sự kiện)"
    return COST_LABELS.get(status)


def reconcile_kpis(connection, *, groups=tuple(GROUPS), application=None, **filters):
    """So sánh trong cùng kết nối và phạm vi. UI có thể dùng lại KPI đã tính."""
    rows = []
    for group in groups:
        app_rows = calculate_kpis(connection, group_by=group, **filters) if application is None else application[group]
        rows.extend(compare_kpis(app_rows, sql_kpis(connection, group_by=group, **filters), group))
    return rows


def scope_label(group_by, group):
    return GROUPS[group_by] if group_by is None else f"{GROUPS[group_by]} · {group}"


def report_row(row):
    return dict(zip(REPORT_COLUMNS, (
        scope_label(row["group_by"], row["group"]), KPI_LABELS.get(row["kpi"], "Trạng thái giá vốn"),
        row["application"], row["sql"], row["difference"], row["status"],
    )))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=default_output_dir(),
                        help="Thư mục đầu ra pipeline. Mặc định dùng C01_OUTPUT_DIR hoặc data/.")
    parser.add_argument("--start-date", type=date.fromisoformat)
    parser.add_argument("--end-date", type=date.fromisoformat)
    parser.add_argument("--category", dest="categories", action="append", help="Lặp để chọn nhiều danh mục.")
    parser.add_argument("--region", dest="regions", action="append", help="Lặp để chọn nhiều khu vực.")
    parser.add_argument("--group-by", choices=("all", "total", "month", "category", "region"), default="all")
    args = parser.parse_args()
    groups = tuple(GROUPS) if args.group_by == "all" else (None if args.group_by == "total" else args.group_by,)
    try:
        db_path, version = published_output(args.output_dir)
        with open_readonly(db_path) as connection:
            connection.execute("BEGIN")
            rows = reconcile_kpis(connection, groups=groups, start_date=args.start_date, end_date=args.end_date,
                                  categories=args.categories, regions=args.regions)
        if version != published_output(args.output_dir)[1]:
            raise OutputUnavailable("Đầu ra pipeline vừa thay đổi. Hãy chạy lại lệnh đối soát.")
    except (OutputUnavailable, OSError, sqlite3.Error, ValueError) as error:
        parser.exit(2, f"Không thể đối soát: {error}\n")

    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(REPORT_COLUMNS)
    for row in rows:
        writer.writerow(report_row(row).values())
    mismatches = sum(row["status"] == MISMATCH for row in rows)
    print(f"{len(rows)} dòng đối soát, {mismatches} không khớp.", file=sys.stderr)
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
