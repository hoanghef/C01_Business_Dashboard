"""Kiểm tra KPI US05 trên SQLite do pipeline tạo trong thư mục tạm."""

import csv
import json
import shutil
from datetime import date
from pathlib import Path

import pytest

from src.database import DATABASE_NAME
from src.metrics import calculate_kpis
from src.pipeline import run_pipeline


FIXTURES = Path(__file__).resolve().parents[1] / "data" / "fixtures"
JANUARY = {"start_date": "2026-01-01", "end_date": "2026-01-31"}
FEBRUARY = {"start_date": "2026-02-01", "end_date": "2026-02-28"}


def build_fixture(tmp_path, name, *, set_cost=None):
    source = FIXTURES / name
    if set_cost is not None:
        line_id, cost = set_cost
        source = shutil.copytree(source, tmp_path / "source")
        path = source / "lines.csv"
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            rows, columns = list(reader), reader.fieldnames
        for row in rows:
            if row["line_id"] == line_id:
                row["cost"] = cost
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
    output = tmp_path / "output"
    report = run_pipeline(source, output)
    assert report["status"] == "SUCCESS", report
    return output / "processed" / DATABASE_NAME


def expected_month(fixture, month):
    data = json.loads((FIXTURES / fixture / "expected.json").read_text(encoding="utf-8"))
    return data["metrics_by_period"][month]


def check_metrics(result, expected, status, events, missing=0):
    assert {key: result[key] for key in expected} == expected
    assert (result["status"], result["event_count"], result["missing_cost_events"]) == (status, events, missing)


def amounts(revenue, cost, profit, orders):
    return dict(net_revenue_vnd=revenue, net_cost_vnd=cost, gross_profit_vnd=profit, completed_orders=orders)


def test_tc09_o01_profit_after_return_in_same_month(tmp_path, observed):
    fixture = "a_o01_cung_thang"
    db = build_fixture(tmp_path, fixture)
    result, = calculate_kpis(db, **JANUARY)
    check_metrics(result, expected_month(fixture, "2026-01"), "OK", 2)
    observed(filters=JANUARY, kpis=result)


def test_tc10_count_once_across_two_categories(tmp_path, observed):
    fixture = "b_o01_hai_dong"
    db = build_fixture(tmp_path, fixture)
    filters = {**JANUARY, "categories": ["Điện gia dụng", "Đồ bếp"]}
    total, = calculate_kpis(db, **filters)
    check_metrics(total, expected_month(fixture, "2026-01"), "OK", 2)
    groups = {row["group"]: row for row in calculate_kpis(db, **filters, group_by="category")}
    assert set(groups) == {"Điện gia dụng", "Đồ bếp"}
    check_metrics(groups["Điện gia dụng"], amounts(70000, 40000, 30000, 1), "OK", 1)
    check_metrics(groups["Đồ bếp"], amounts(50000, 30000, 20000, 1), "OK", 1)
    observed(filters=filters, total=total, categories=groups)


def test_return_in_later_month_is_negative_without_a_new_order(tmp_path):
    fixture = "o01_tra_khac_thang"
    db = build_fixture(tmp_path, fixture)
    months = calculate_kpis(db, start_date="2026-01-01", end_date="2026-02-28", group_by="month")
    assert [row["group"] for row in months] == ["2026-01", "2026-02"]
    for row in months:
        check_metrics(row, expected_month(fixture, row["group"]), "OK", 1)
    combined, = calculate_kpis(db, start_date="2026-01-01", end_date="2026-02-28")
    check_metrics(combined, expected_month(fixture, "2026-01/2026-02"), "OK", 2)
    result, = calculate_kpis(db, **FEBRUARY, categories=["Điện gia dụng"], regions=["Miền Bắc"], group_by="region")
    assert result["group"] == "Miền Bắc"
    check_metrics(result, expected_month(fixture, "2026-02"), "OK", 1)


def test_each_return_uses_its_own_quantity_without_multiplying_sale(tmp_path):
    fixture = "c_o01_tra_hai_luot"
    original = build_fixture(tmp_path / "original", fixture)
    periods = calculate_kpis(original, end_date="2026-02-28", group_by="month")
    assert [row["group"] for row in periods] == ["2026-01", "2026-02"]
    for row, events in zip(periods, (2, 1)):
        check_metrics(row, expected_month(fixture, row["group"]), "OK", events)
    original_total, = calculate_kpis(original, end_date="2026-02-28")
    check_metrics(original_total, expected_month(fixture, "2026-01/2026-02"), "OK", 3)

    source = shutil.copytree(FIXTURES / fixture, tmp_path / "source")
    (source / "lines.csv").write_text(
        "line_id,order_id,product_id,qty,unit_price,cost,discount_vnd\n"
        "L01,O01,P01,3,100000,60000,10000\n", encoding="utf-8",
    )
    (source / "returns.csv").write_text(
        "return_id,line_id,date,qty,refund_vnd\n"
        "R01,L01,2026-01-20,1,95000\nR02,L01,2026-02-05,2,190000\n", encoding="utf-8",
    )
    output = tmp_path / "output"
    assert run_pipeline(source, output)["status"] == "SUCCESS"
    db = output / "processed" / DATABASE_NAME
    january, february = calculate_kpis(db, end_date="2026-02-28", group_by="month")
    check_metrics(january, amounts(195000, 120000, 75000, 1), "OK", 2)
    check_metrics(february, amounts(-190000, -120000, -70000, 0), "OK", 1)
    total, = calculate_kpis(db)
    check_metrics(total, amounts(5000, 0, 5000, 1), "OK", 3)


def test_empty_period_has_zero_absolute_kpis(tmp_path):
    fixture = "ky_trong"
    db = build_fixture(tmp_path, fixture)
    dates = dict(start_date="2026-03-01", end_date="2026-03-31")
    total, = calculate_kpis(db, **dates)
    month, = calculate_kpis(db, **dates, group_by="month")
    assert total["status_label"] == month["status_label"] == "Kỳ trống"
    assert month["group"] == "2026-03"
    for result in (total, month):
        check_metrics(result, expected_month(fixture, "2026-03"), "EMPTY", 0)


def test_zero_unit_cost_is_known_for_sale_and_return(tmp_path):
    db = build_fixture(tmp_path, "a_o01_cung_thang", set_cost=("L01", "0"))
    result, = calculate_kpis(db, **JANUARY)
    check_metrics(result, amounts(95000, 0, 95000, 1), "OK", 2)


def test_missing_cost_only_blocks_profit_in_selected_scope(tmp_path):
    db = build_fixture(tmp_path, "b_o01_hai_dong", set_cost=("L12", ""))
    total, = calculate_kpis(db, **JANUARY)
    assert total["status_label"] == "Thiếu dữ liệu giá vốn"
    check_metrics(total, amounts(120000, None, None, 1), "MISSING_COST", 2, missing=1)
    known, = calculate_kpis(db, **JANUARY, categories=["Điện gia dụng"])
    check_metrics(known, amounts(70000, 40000, 30000, 1), "OK", 1)


def test_unknown_original_cost_is_reported_in_return_only_period(tmp_path):
    db = build_fixture(tmp_path, "o01_tra_khac_thang", set_cost=("L01", ""))
    result, = calculate_kpis(db, **FEBRUARY)
    assert result["status_label"] == "Thiếu dữ liệu giá vốn"
    check_metrics(result, amounts(-95000, None, None, 0), "MISSING_COST", 1, missing=1)


def test_filter_dates_are_inclusive_and_empty_selection_matches_nothing(tmp_path):
    db = build_fixture(tmp_path, "a_o01_cung_thang")
    endpoint = date(2026, 1, 20)
    unfiltered, = calculate_kpis(db, start_date=endpoint, end_date=endpoint, categories=None, regions=None)
    check_metrics(unfiltered, amounts(-95000, -60000, -35000, 0), "OK", 1)
    for dimensions in ({"categories": []}, {"regions": []}, {"categories": ["Đồ bếp của O'Neil"]}):
        empty, = calculate_kpis(db, **dimensions)
        check_metrics(empty, amounts(0, 0, 0, 0), "EMPTY", 0)
    with pytest.raises(ValueError, match="start_date"):
        calculate_kpis(db, start_date="2026-02-01", end_date="2026-01-01")
