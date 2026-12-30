"""Kiểm tra dashboard bằng Streamlit AppTest trên SQLite giả lập."""

import json
import shutil
from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.database import DATABASE_NAME, open_readonly
from src.pipeline import run_pipeline


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "data" / "fixtures"
LABELS = {
    "Doanh thu thuần (VND)": "net_revenue_vnd",
    "Giá vốn ròng (VND)": "net_cost_vnd",
    "Lợi nhuận gộp (VND)": "gross_profit_vnd",
    "Số đơn hoàn thành": "completed_orders",
}


def launch(monkeypatch, output):
    monkeypatch.setenv("C01_OUTPUT_DIR", str(output))
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()


def load_fixture(fixture, tmp_path, monkeypatch):
    output = tmp_path / "output"
    report = run_pipeline(FIXTURES / fixture, output)
    assert report["status"] == "SUCCESS", report
    return launch(monkeypatch, output), output


def set_filters(app, start, end, *, categories=None, regions=None):
    app.date_input(key="start_date").set_value(date.fromisoformat(start))
    app.date_input(key="end_date").set_value(date.fromisoformat(end))
    if categories is not None:
        app.multiselect(key="categories").set_value(categories)
    if regions is not None:
        app.multiselect(key="regions").set_value(regions)
    app.run()
    assert not app.exception


def kpis(app):
    assert not app.exception
    return {LABELS[metric.label]: None if metric.value == "—" else int(metric.value.replace(".", ""))
            for metric in app.metric}


def amounts(revenue, cost, profit, orders):
    return dict(net_revenue_vnd=revenue, net_cost_vnd=cost, gross_profit_vnd=profit, completed_orders=orders)


def charts(app):
    return [[{key: trace[key] for key in ("name", "x", "y") if key in trace}
             for trace in json.loads(chart.proto.spec)["data"]] for chart in app.get("plotly_chart")]


def detail(app):
    return app.dataframe[-1].value


def record_dashboard(record_property, **data):
    record_property("dashboard", json.dumps(data, ensure_ascii=False))


def test_tc11_january_ui_matches_independent_sql(tmp_path, monkeypatch, record_property):
    app, output = load_fixture("o01_tra_khac_thang", tmp_path, monkeypatch)
    assert kpis(app) == amounts(95000, 60000, 35000, 1)
    set_filters(app, "2026-01-01", "2026-01-31", categories=["Điện gia dụng"], regions=["Miền Bắc"])
    actual = kpis(app)
    params = dict(start_date=app.date_input(key="start_date").value.isoformat(),
                  end_date=app.date_input(key="end_date").value.isoformat(),
                  category=app.multiselect(key="categories").value[0],
                  region=app.multiselect(key="regions").value[0])
    sql = (ROOT / "tests" / "sql" / "tc11.sql").read_text(encoding="utf-8")
    with open_readonly(output / "processed" / DATABASE_NAME) as connection:
        expected = amounts(*connection.execute(sql, params).fetchone())
    assert actual == expected == amounts(190000, 120000, 70000, 1)
    month, category, region = charts(app)
    assert month == [dict(name="Doanh thu thuần", x=["2026-01"], y=[190000]),
                     dict(name="Lợi nhuận gộp", x=["2026-01"], y=[70000])]
    assert category == [dict(x=[190000], y=["Điện gia dụng"])]
    assert region == [dict(x=[190000], y=["Miền Bắc"])]
    assert detail(app)["Mã sự kiện"].tolist() == ["SALE:L01"]
    january_charts = charts(app)
    january_events = detail(app)["Mã sự kiện"].tolist()
    set_filters(app, "2026-02-01", "2026-02-28")
    assert kpis(app) == amounts(-95000, -60000, -35000, 0)
    assert detail(app)["Mã sự kiện"].tolist() == ["RETURN:R01"]
    record_dashboard(record_property, fixture="o01_tra_khac_thang", filters=params, ui=actual, independent_sql=expected,
                     sql_path="tests/sql/tc11.sql", charts=january_charts, event_ids=january_events,
                     february=dict(ui=kpis(app), event_ids=detail(app)["Mã sự kiện"].tolist()))


def test_tc12_empty_march_shows_zero_and_empty_detail(tmp_path, monkeypatch, record_property):
    app, _ = load_fixture("ky_trong", tmp_path, monkeypatch)
    set_filters(app, "2026-03-01", "2026-03-31")
    assert kpis(app) == amounts(0, 0, 0, 0)
    assert any("Không có sự kiện bán hoặc trả" in info.value for info in app.info)
    month, category, region = charts(app)
    assert [(trace["x"], trace["y"]) for trace in month] == [(["2026-03"], [0]), (["2026-03"], [0])]
    assert category == region == [dict(x=[], y=[])]
    assert detail(app).empty
    record_dashboard(record_property, fixture="ky_trong", filters=dict(start_date="2026-03-01", end_date="2026-03-31"),
                     ui=kpis(app), charts=charts(app), detail_rows=len(detail(app)), info=[item.value for item in app.info])


def test_combined_filters_keep_only_return_and_reset_all(tmp_path, monkeypatch, record_property):
    source = shutil.copytree(FIXTURES / "o01_tra_khac_thang", tmp_path / "source")
    additions = {
        "orders.csv": "O02,2026-02-05,Miền Nam,COMPLETED,C002\nO03,2026-02-05,Miền Bắc,COMPLETED,C003\n",
        "lines.csv": "L02,O02,P01,1,80000,40000,0\nL03,O03,P02,1,50000,30000,0\n",
        "products.csv": "P02,Đồ bếp\n",
    }
    for filename, extra in additions.items():
        with (source / filename).open("a", encoding="utf-8") as stream:
            stream.write(extra)
    output = tmp_path / "output"
    assert run_pipeline(source, output)["status"] == "SUCCESS"
    app = launch(monkeypatch, output)
    set_filters(app, "2026-02-05", "2026-02-05", categories=["Điện gia dụng"], regions=["Miền Bắc"])
    filtered = kpis(app)
    assert filtered == amounts(-95000, -60000, -35000, 0)
    assert detail(app)["Mã sự kiện"].tolist() == ["RETURN:R01"]
    assert detail(app)["Doanh thu (VND)"].tolist() == [-95000]
    filtered_charts = charts(app)
    assert filtered_charts[0][0]["y"] == [-95000]
    assert filtered_charts[1][0]["x"] == filtered_charts[2][0]["x"] == [-95000]

    app.multiselect(key="categories").set_value([]).run()
    empty_selection = kpis(app)
    assert empty_selection == amounts(0, 0, 0, 0) and detail(app).empty
    app.button(key="reset_filters").click().run()
    assert app.date_input(key="start_date").value == date(2026, 1, 1)
    assert app.date_input(key="end_date").value == date(2026, 3, 31)
    assert set(app.multiselect(key="categories").value) == {"Điện gia dụng", "Đồ bếp"}
    assert set(app.multiselect(key="regions").value) == {"Miền Bắc", "Miền Nam"}
    assert kpis(app) == amounts(225000, 130000, 95000, 3) and len(detail(app)) == 4
    record_dashboard(record_property, fixture="o01_tra_khac_thang + O02 và O03",
                     filters=dict(start_date="2026-02-05", end_date="2026-02-05",
                                  categories=["Điện gia dụng"], regions=["Miền Bắc"]),
                     filtered_kpis=filtered, filtered_charts=filtered_charts, event_ids=["RETURN:R01"],
                     empty_selection_kpis=empty_selection, reset_kpis=kpis(app))


def test_multiple_categories_do_not_add_order_counts(tmp_path, monkeypatch, record_property):
    app, _ = load_fixture("b_o01_hai_dong", tmp_path, monkeypatch)
    assert len(app.multiselect(key="categories").value) == 2
    assert kpis(app) == amounts(120000, 70000, 50000, 1)
    assert len(detail(app)) == 2
    record_dashboard(record_property, fixture="b_o01_hai_dong", ui=kpis(app), detail_rows=len(detail(app)))


def test_missing_cost_shows_warning_and_gaps(tmp_path, monkeypatch, record_property):
    app, _ = load_fixture("thieu_cost", tmp_path, monkeypatch)
    set_filters(app, "2026-01-01", "2026-01-31")
    assert kpis(app) == amounts(95000, None, None, 1)
    assert any("Thiếu dữ liệu giá vốn" in item.value for item in app.warning)
    assert charts(app)[0][1]["y"] == [None]
    record_dashboard(record_property, fixture="thieu_cost", ui=kpis(app), warning=[item.value for item in app.warning],
                     monthly_profit=charts(app)[0][1]["y"])


def test_known_groups_still_show_profit_with_partial_missing_cost(tmp_path, monkeypatch, record_property):
    source = shutil.copytree(FIXTURES / "b_o01_hai_dong", tmp_path / "source")
    path = source / "lines.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("L12,O01,P02,1,50000,30000,0", "L12,O01,P02,1,50000,,0"),
                    encoding="utf-8")
    output = tmp_path / "output"
    assert run_pipeline(source, output)["status"] == "SUCCESS"
    app = launch(monkeypatch, output)
    total = kpis(app)
    assert total == amounts(120000, None, None, 1)
    by_category = app.dataframe[1].value.set_index("Danh mục")["Lợi nhuận gộp (VND)"].to_dict()
    assert by_category == {"Điện gia dụng": "30.000", "Đồ bếp": "—"}
    app.multiselect(key="categories").set_value(["Điện gia dụng"]).run()
    assert kpis(app) == amounts(70000, 40000, 30000, 1)
    assert not app.warning
    record_dashboard(record_property, total=total, profit_by_category=by_category, filtered=kpis(app))


def test_missing_running_failed_and_replaced_output(tmp_path, monkeypatch, record_property):
    output = tmp_path / "output"
    app = launch(monkeypatch, output)
    assert not app.exception and not app.metric
    missing, = [item.value for item in app.warning]
    assert "Chưa có báo cáo chất lượng" in missing
    assert run_pipeline(FIXTURES / "a_o01_cung_thang", output)["status"] == "SUCCESS"
    app.run()
    assert kpis(app) == amounts(95000, 60000, 35000, 1)

    report_path = output / "quality_report.json"
    report_path.write_text('{"status":"IN_PROGRESS"}', encoding="utf-8")
    app.run()
    running, = [item.value for item in app.warning]
    assert "đang xử lý" in running and not app.metric

    assert run_pipeline(FIXTURES / "thieu_order_id", output)["status"] == "FAILED"
    assert (output / "processed" / DATABASE_NAME).is_file()
    app.run()
    failed, = [item.value for item in app.warning]
    assert "FAILED" in failed and "orders.csv" in failed and "order_id" in failed
    assert not app.exception and not app.metric and not app.dataframe and not charts(app)

    assert run_pipeline(FIXTURES / "o01_tra_khac_thang", output)["status"] == "SUCCESS"
    app.run()
    set_filters(app, "2026-01-01", "2026-01-31")
    assert kpis(app) == amounts(190000, 120000, 70000, 1)
    updated = kpis(app)
    (output / "processed" / DATABASE_NAME).unlink()
    app.run()
    missing_sqlite, = [item.value for item in app.warning]
    assert "Chưa có SQLite" in missing_sqlite and not app.metric
    record_dashboard(record_property, missing_report=missing, running=running, failed=failed,
                     updated=updated, missing_sqlite=missing_sqlite)
