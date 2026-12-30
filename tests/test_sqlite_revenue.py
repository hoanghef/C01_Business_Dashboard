"""Kiểm tra mô hình SQLite và doanh thu qua đầu ra của pipeline C01."""

import json
import shutil
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

from src import database
from src.pipeline import run_pipeline


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "data" / "fixtures"
TABLES = ("orders", "lines", "products", "returns", "calendar", "fact_events")


def build(fixture, output):
    source = FIXTURES / fixture
    result = subprocess.run(
        [sys.executable, "-m", "src.pipeline", "--input-dir", str(source), "--output-dir", str(output)],
        cwd=ROOT, capture_output=True, encoding="utf-8", timeout=30,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads((output / "quality_report.json").read_text(encoding="utf-8"))
    assert report["status"] == "SUCCESS"
    assert report["sqlite"]["foreign_key_check"] == "PASS"
    path = output / report["sqlite"]["path"]
    return closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True))


def query(connection, file, **filters):
    params = dict(grain="month", start_date=None, end_date=None, category=None, region=None, order_id=None)
    params.update(filters)
    return connection.execute((ROOT / "sql" / file).read_text(encoding="utf-8"), params).fetchall()


def test_tc05_two_lines_one_order(tmp_path, observed):
    with build("b_o01_hai_dong", tmp_path) as connection:
        lines = connection.execute("SELECT line_id, order_id FROM lines ORDER BY line_id").fetchall()
        orders, = connection.execute("SELECT COUNT(*) FROM orders").fetchone()
        violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        assert lines == [("L11", "O01"), ("L12", "O01")]
        assert orders == 1 and violations == []
    observed(lines=lines, orders=orders, foreign_key_violations=violations)


def test_tc06_one_sale_two_returns(tmp_path, observed):
    with build("c_o01_tra_hai_luot", tmp_path) as connection:
        details = query(connection, "revenue_detail.sql", order_id="O01")
        contributions = [(row[0], row[4], row[5], row[-1]) for row in details]
        assert contributions == [
            ("SALE:L01", "L01", None, 190000),
            ("RETURN:R01", "L01", "R01", -95000),
            ("RETURN:R02", "L01", "R02", -95000),
        ]
        total, = connection.execute("SELECT SUM(revenue_vnd) FROM fact_events").fetchone()
        returned_qty, = connection.execute("SELECT SUM(qty) FROM returns WHERE line_id='L01'").fetchone()
        assert total == 0
        assert returned_qty == 2
    observed(event_columns=["event_id", "line_id", "return_id", "revenue_vnd"], events=contributions,
             net_revenue_vnd=total, returned_qty=returned_qty)


def test_tc07_net_revenue_after_same_month_return(tmp_path, observed):
    with build("a_o01_cung_thang", tmp_path) as connection:
        monthly = query(connection, "revenue_by_period.sql")
        daily = query(connection, "revenue_by_period.sql", grain="day")
        assert monthly == [("2026-01", 95000)]
        assert daily == [("2026-01-10", 190000), ("2026-01-20", -95000)]
    observed(monthly_vnd=monthly, daily_vnd=daily)


def test_tc08_cancelled_order_has_no_revenue_event(tmp_path, observed):
    with build("don_huy", tmp_path) as connection:
        status, = connection.execute("SELECT status FROM orders WHERE order_id = 'O01'").fetchone()
        lines, = connection.execute("SELECT COUNT(*) FROM lines").fetchone()
        events, amount = connection.execute("SELECT COUNT(*), COALESCE(SUM(revenue_vnd), 0) FROM fact_events").fetchone()
        assert (status, lines, events, amount) == ("CANCELLED", 1, 0, 0)
    observed(order="O01", status=status, lines=lines, events=events, net_revenue_vnd=amount)


def test_return_in_later_month_and_repeat_on_same_output(tmp_path):
    snapshots = []
    for _ in range(2):
        with build("o01_tra_khac_thang", tmp_path) as connection:
            snapshots.append({table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                              for table in TABLES})
            assert query(connection, "revenue_by_period.sql") == [("2026-01", 190000), ("2026-02", -95000)]
            filters = dict(start_date="2026-02-01", end_date="2026-02-28", category="Điện gia dụng",
                           region="Miền Bắc", order_id="O01")
            assert query(connection, "revenue_by_period.sql", **filters) == [("2026-02", -95000)]
            assert [(row[0], row[-1]) for row in query(connection, "revenue_detail.sql", **filters)] == [
                ("RETURN:R01", -95000),
            ]
            assert query(connection, "revenue_by_period.sql", **(filters | {"region": "Miền Nam"})) == []
            assert query(connection, "revenue_by_period.sql", **(filters | {"category": "Đồ bếp"})) == []
    assert snapshots[0] == snapshots[1] == dict(orders=1, lines=1, products=1, returns=1, calendar=90, fact_events=2)


def test_sqlite_keeps_text_keys_null_cost_and_equal_price_events(tmp_path):
    source = shutil.copytree(FIXTURES / "thieu_cost", tmp_path / "source")
    (source / "orders.csv").write_text(
        "order_id,date,region,status,customer_id\n0001,2026-01-10,Miền Bắc,COMPLETED,0007\n", encoding="utf-8",
    )
    (source / "lines.csv").write_text(
        "line_id,order_id,product_id,qty,unit_price,cost,discount_vnd\n"
        "0001,0001,P01,1,50000,,0\n0002,0001,P01,1,50000,0,0\n", encoding="utf-8",
    )
    (source / "returns.csv").write_text("return_id,line_id,date,qty,refund_vnd\n", encoding="utf-8")
    output = tmp_path / "output"
    assert run_pipeline(source, output)["status"] == "SUCCESS"
    with closing(sqlite3.connect(output / "processed" / database.DATABASE_NAME)) as connection:
        assert connection.execute("SELECT order_id, customer_id, typeof(order_id) FROM orders").fetchone() == (
            "0001", "0007", "text",
        )
        assert connection.execute("SELECT line_id, cost, typeof(unit_price) FROM lines ORDER BY line_id").fetchall() == [
            ("0001", None, "integer"), ("0002", 0, "integer"),
        ]
        assert query(connection, "revenue_by_period.sql") == [("2026-01", 100000)]
        assert connection.execute("SELECT SUM(DISTINCT revenue_vnd) FROM fact_events").fetchone() == (50000,)


@pytest.mark.parametrize("failure", ["input_schema", "missing_sql_schema", "invalid_event_sql"])
def test_failed_run_keeps_previous_clean_and_sqlite(tmp_path, monkeypatch, failure):
    output = tmp_path / "output"
    assert run_pipeline(FIXTURES / "a_o01_cung_thang", output)["status"] == "SUCCESS"
    prior = {path: (path.read_bytes(), path.stat().st_mtime_ns)
             for folder in ("clean", "rejected", "processed") for path in (output / folder).iterdir()}
    source = FIXTURES / "b_o01_hai_dong"
    if failure == "input_schema":
        source = FIXTURES / "thieu_order_id"
    elif failure == "missing_sql_schema":
        monkeypatch.setattr(database, "SQL_DIR", tmp_path / "missing-sql")
    else:
        broken = shutil.copytree(database.SQL_DIR, tmp_path / "broken-sql")
        (broken / "load_events.sql").write_text("INSERT INTO missing_table VALUES (1)", encoding="utf-8")
        monkeypatch.setattr(database, "SQL_DIR", broken)
    failed = run_pipeline(source, output)
    assert failed["status"] == "FAILED"
    assert json.loads((output / "quality_report.json").read_text(encoding="utf-8")) == failed
    if failure == "input_schema":
        assert failed["files"]["orders"]["errors"][0]["code"] == "MISSING_COLUMNS"
    else:
        assert failed["output_error"].startswith("SQLITE_LOAD_FAILED:")
    assert prior == {path: (path.read_bytes(), path.stat().st_mtime_ns)
                     for folder in ("clean", "rejected", "processed") for path in (output / folder).iterdir()}


def test_publication_failure_restores_files_already_replaced(tmp_path, monkeypatch):
    assert run_pipeline(FIXTURES / "a_o01_cung_thang", tmp_path)["status"] == "SUCCESS"
    prior = {path: (path.read_bytes(), path.stat().st_mtime_ns)
             for folder in ("clean", "rejected", "processed") for path in (tmp_path / folder).iterdir()}
    original_replace = Path.replace

    def fail_on_lines(source, target):
        if target == tmp_path / "clean" / "lines.csv":
            raise PermissionError("simulated publication failure")
        return original_replace(source, target)

    monkeypatch.setattr(Path, "replace", fail_on_lines)
    failed = run_pipeline(FIXTURES / "b_o01_hai_dong", tmp_path)
    assert failed["status"] == "FAILED"
    assert "simulated publication failure" in failed["output_error"]
    assert prior == {path: (path.read_bytes(), path.stat().st_mtime_ns)
                     for folder in ("clean", "rejected", "processed") for path in (tmp_path / folder).iterdir()}
