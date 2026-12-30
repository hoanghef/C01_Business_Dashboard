"""Kiểm tra đối soát SQL, CLI và truy vết sai lệch trên dashboard."""

import json
import shutil
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src import metrics
from src.database import DATABASE_NAME, open_readonly
from src.pipeline import run_pipeline
from src.reconcile import MATCH, MISMATCH, MISSING_COST, compare_kpis, reconcile_kpis, sql_kpis


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "data" / "fixtures"
JANUARY = dict(start_date="2026-01-01", end_date="2026-01-31")
FEBRUARY = dict(start_date="2026-02-01", end_date="2026-02-28")


def build(source, output):
    assert run_pipeline(source, output)["status"] == "SUCCESS"
    return output / "processed" / DATABASE_NAME


def evidence(record_property, **values):
    record_property("reconciliation", json.dumps(values, ensure_ascii=False))


def selected(rows, kpi, group_by=None):
    return [row for row in rows if row["kpi"] == kpi and row["group_by"] == group_by]


def test_tc13_category_revenue_matches_total_and_order_count_is_distinct(tmp_path, record_property):
    db = build(FIXTURES / "b_o01_hai_dong", tmp_path)
    with open_readonly(db) as con:
        rows = reconcile_kpis(con, groups=(None, "category"), **JANUARY, categories=["Điện gia dụng", "Đồ bếp"])
    total, = selected(rows, "net_revenue_vnd")
    categories = selected(rows, "net_revenue_vnd", "category")
    orders, = selected(rows, "completed_orders")
    assert {row["group"]: row["sql"] for row in categories} == {"Điện gia dụng": 70000, "Đồ bếp": 50000}
    assert total["application"] == total["sql"] == sum(row["sql"] for row in categories) == 120000
    assert orders["application"] == orders["sql"] == 1
    assert all(row["status"] == MATCH for row in rows)
    evidence(record_property, fixture="b_o01_hai_dong", category_revenue=categories, total=total, total_orders=orders)


def test_tc14_copied_kpi_detects_plus_1000_and_original_matches(tmp_path, record_property):
    db = build(FIXTURES / "a_o01_cung_thang", tmp_path)
    original_bytes = db.read_bytes()
    with open_readonly(db) as con:
        actual = metrics.calculate_kpis(con, **JANUARY)
        independent = sql_kpis(con, **JANUARY)
        altered = [{**actual[0], "net_revenue_vnd": 96000}]
        report = compare_kpis(altered, independent)
        exact, = selected(report, "net_revenue_vnd")
        assert (exact["application"], exact["sql"], exact["difference"], exact["status"]) == (96000, 95000, 1000, MISMATCH)
        assert sum(row["status"] == MISMATCH for row in report) == 1
        clean = reconcile_kpis(con, groups=(None,), **JANUARY)
        assert all(row["status"] == MATCH for row in clean)
    assert actual[0]["net_revenue_vnd"] == 95000 and db.read_bytes() == original_bytes
    evidence(record_property, fixture="a_o01_cung_thang", altered=exact, rerun=selected(clean, "net_revenue_vnd")[0],
             sqlite_unchanged=True)


def test_sql_reads_clean_sources_without_accessing_fact_events(tmp_path):
    db = build(FIXTURES / "o01_tra_khac_thang", tmp_path)
    with open_readonly(db) as con:
        con.set_authorizer(lambda action, table, *_: sqlite3.SQLITE_DENY
                           if action == sqlite3.SQLITE_READ and table == "fact_events" else sqlite3.SQLITE_OK)
        january, february = sql_kpis(con, group_by="month", end_date="2026-02-28", include_sources=True)
    assert (january["net_revenue_vnd"], january["net_cost_vnd"], january["gross_profit_vnd"],
            january["completed_orders"]) == (190000, 120000, 70000, 1)
    assert (february["net_revenue_vnd"], february["net_cost_vnd"], february["gross_profit_vnd"],
            february["completed_orders"]) == (-95000, -60000, -35000, 0)
    refund, = february["sources"]
    assert (refund["order_id"], refund["line_id"], refund["return_id"]) == ("O01", "L01", "R01")


def test_empty_and_missing_cost_states_are_compared_separately(tmp_path, record_property):
    db = build(FIXTURES / "thieu_cost", tmp_path / "missing")
    with open_readonly(db) as con:
        incomplete = reconcile_kpis(con, groups=(None,), **JANUARY)
        assert {r["kpi"] for r in incomplete if r["status"] == MISSING_COST} == {"net_cost_vnd", "gross_profit_vnd"}
        assert selected(incomplete, "net_revenue_vnd")[0]["sql"] == 95000
        assert selected(incomplete, "completed_orders")[0]["sql"] == 1
        assert selected(incomplete, "cost_status")[0]["status"] == MATCH
        sql = sql_kpis(con, **JANUARY)
        altered = [{**sql[0], "status": "OK", "net_cost_vnd": 0, "gross_profit_vnd": 95000}]
        different = compare_kpis(altered, sql)
    assert {r["kpi"] for r in different if r["status"] == MISMATCH} == {"net_cost_vnd", "gross_profit_vnd", "cost_status"}
    db = build(FIXTURES / "ky_trong", tmp_path / "empty")
    with open_readonly(db) as con:
        empty = reconcile_kpis(con, **dict(start_date="2026-03-01", end_date="2026-03-31"))
    assert all(r["status"] == MATCH for r in empty)
    assert selected(empty, "cost_status")[0]["sql"] == "Kỳ trống"
    assert all(r["sql"] == 0 for r in empty if r["kpi"] != "cost_status")
    evidence(record_property, missing_both=incomplete, missing_one_side=different, empty=empty)


def test_combined_filters_and_cross_month_refund(tmp_path, record_property):
    source = shutil.copytree(FIXTURES / "o01_tra_khac_thang", tmp_path / "source")
    additions = {
        "orders.csv": "O02,2026-02-05,Miền Nam,COMPLETED,C002\nO03,2026-02-05,Miền Bắc,COMPLETED,C003\n",
        "lines.csv": "L02,O02,P01,1,80000,40000,0\nL03,O03,P02,1,50000,30000,0\n",
        "products.csv": "P02,Đồ bếp\n",
    }
    for filename, added in additions.items():
        with (source / filename).open("a", encoding="utf-8") as stream:
            stream.write(added)
    db = build(source, tmp_path / "output")
    filters = dict(start_date="2026-02-05", end_date="2026-02-05", categories=["Điện gia dụng"], regions=["Miền Bắc"])
    with open_readonly(db) as con:
        combined = reconcile_kpis(con, **filters)
        source_row, = sql_kpis(con, include_sources=True, **filters)[0]["sources"]
        assert sql_kpis(con, **FEBRUARY, categories=[])[0]["status"] == "EMPTY"
        assert sql_kpis(con, categories=["Đồ bếp của O'Neil"])[0]["event_count"] == 0
    assert all(r["status"] == MATCH for r in combined)
    assert source_row["return_id"] == "R01"
    observed = {r["kpi"]: r["sql"] for r in combined if r["group_by"] is None and r["kpi"] != "cost_status"}
    assert observed == dict(net_revenue_vnd=-95000, net_cost_vnd=-60000, gross_profit_vnd=-35000, completed_orders=0)
    evidence(record_property, filters=filters, reconciliation=combined, source_row=source_row)


def test_zero_cost_is_known(tmp_path):
    source = shutil.copytree(FIXTURES / "thieu_cost", tmp_path / "source")
    path = source / "lines.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("100000,,10000", "100000,0,10000"), encoding="utf-8")
    db = build(source, tmp_path / "output")
    with open_readonly(db) as con:
        rows = reconcile_kpis(con, groups=(None,), **JANUARY)
    assert all(row["status"] == MATCH for row in rows)
    assert selected(rows, "net_cost_vnd")[0]["sql"] == 0
    assert selected(rows, "gross_profit_vnd")[0]["sql"] == 95000


def test_dashboard_shows_discrepancy_and_traces_ids(tmp_path, monkeypatch, record_property):
    build(FIXTURES / "a_o01_cung_thang", tmp_path)
    monkeypatch.setenv("C01_OUTPUT_DIR", str(tmp_path))
    calculate = metrics.calculate_kpis

    def changed(connection, **filters):
        result = calculate(connection, **filters)
        return [{**result[0], "net_revenue_vnd": 96000}] if filters.get("group_by") is None else result

    monkeypatch.setattr(metrics, "calculate_kpis", changed)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception and "Có sai lệch" in app.error[0].value
    app.checkbox(key="reconcile_only_mismatches").set_value(True).run()
    table = next(item.value for item in app.dataframe if "Sai lệch (Ứng dụng − SQL)" in item.value.columns)
    row, = table.to_dict(orient="records")
    assert (row["Ứng dụng"], row["SQL"], row["Sai lệch (Ứng dụng − SQL)"], row["Trạng thái"]) == (
        "96.000", "95.000", "+1.000", MISMATCH,
    )
    app.text_input(key="reconcile_trace_key").set_value("R01").run()
    trace = next(item.value for item in app.dataframe if "Nguồn" in item.value.columns)
    assert trace["Mã lượt trả"].tolist() == ["R01", "R01"]
    assert set(trace["Nguồn"]) == {"Ứng dụng", "SQL"}
    evidence(record_property, displayed_difference=row, trace=trace.to_dict(orient="records"))


@pytest.mark.parametrize(("condition", "expected_exit"), [("ok", 0), ("mismatch", 1), ("failed", 2), ("missing", 2)])
def test_cli_published_output_and_exit_codes(tmp_path, condition, expected_exit):
    output = tmp_path / "output"
    if condition != "missing":
        db = build(FIXTURES / "a_o01_cung_thang", output)
        if condition == "mismatch":
            # Chỉ làm sai bản SQLite tạm để kiểm tra mã thoát thật của CLI.
            with closing(sqlite3.connect(db)) as con, con:
                con.execute("UPDATE fact_events SET revenue_vnd = revenue_vnd + 1000 WHERE event_id = 'SALE:L01'")
        elif condition == "failed":
            assert run_pipeline(FIXTURES / "thieu_order_id", output)["status"] == "FAILED"
    result = subprocess.run([sys.executable, "-m", "src.reconcile", "--output-dir", str(output), "--group-by", "total"],
                            cwd=ROOT, capture_output=True, encoding="utf-8", timeout=30)
    assert result.returncode == expected_exit, result.stderr
    if condition == "mismatch":
        assert "96000\t95000\t1000\tKhông khớp" in result.stdout
    elif expected_exit == 2:
        assert not result.stdout and "Không thể đối soát" in result.stderr
