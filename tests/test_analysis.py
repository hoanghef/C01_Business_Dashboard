"""Kiểm tra phần phân tích Streamlit và báo cáo Markdown US08."""

import json
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.pipeline import run_pipeline
from src.run_checks import fixture_version


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "data" / "fixtures"
JANUARY = ("--start-date", "2026-01-01", "--end-date", "2026-01-31")


def build(source, output):
    assert run_pipeline(source, output)["status"] == "SUCCESS"
    return output


def launch(output, monkeypatch):
    monkeypatch.setenv("C01_OUTPUT_DIR", str(output))
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()


def january(app):
    app.date_input(key="start_date").set_value(date(2026, 1, 1))
    app.date_input(key="end_date").set_value(date(2026, 1, 31))
    app.run()


def analysis_text(app):
    assert not app.exception
    panel, = [section for section in app.expander if section.label == "Phân tích"]
    block, = panel.markdown
    return block.value


def report_file(out, target, *args):
    result = subprocess.run([sys.executable, "-m", "src.analysis", "--output-dir", str(out), "--report", str(target), *args],
                            cwd=ROOT, capture_output=True, encoding="utf-8", timeout=30)
    assert result.returncode == 0, result.stderr
    return target.read_text(encoding="utf-8")


def regional_excerpt(body):
    return body.split("## 3. ", 1)[1].split("## 4. ", 1)[0].strip()


def record_analysis(record_property, **values):
    record_property("analysis", json.dumps(values, ensure_ascii=False))


def add_southern_order(fixture, directory, price):
    source = shutil.copytree(FIXTURES / fixture, directory)
    with (source / "orders.csv").open("a", encoding="utf-8") as stream:
        stream.write("O02,2026-01-15,Miền Nam,COMPLETED,C002\n")
    with (source / "lines.csv").open("a", encoding="utf-8") as stream:
        stream.write(f"L02,O02,P01,1,{price},40000,0\n")
    return source


def test_tc15_region_ranking_and_conclusion_agree_in_ui_and_report(tmp_path, monkeypatch, record_property):
    source = add_southern_order("a_o01_cung_thang", tmp_path / "source", 80000)
    out = build(source, tmp_path / "output")
    app = launch(out, monkeypatch)
    january(app)
    body = analysis_text(app)
    rendered = report_file(out, tmp_path / "tc15.md", *JANUARY, "--category", "Điện gia dụng",
                           "--region", "Miền Bắc", "--region", "Miền Nam")
    assert rendered.strip() == "# Phân tích hoạt động kinh doanh C01\n\n" + body
    region = regional_excerpt(body)
    assert "| Miền Bắc | 95.000 |\n| Miền Nam | 80.000 |" in region
    assert "Miền Bắc dẫn đầu với **95.000 đồng**, cao hơn Miền Nam (80.000 đồng)." in region
    assert "Doanh thu thuần = tổng tiền bán sau chiết khấu − tổng tiền hoàn" in region
    assert "Từ 2026-01-01 đến 2026-01-31" in body
    record_analysis(record_property, fixture="Bộ A thêm đơn O02 tại Miền Nam, một dòng 80.000 VND",
                    fixture_version=fixture_version(source),
                    filters={"start_date": "2026-01-01", "end_date": "2026-01-31",
                             "categories": app.multiselect(key="categories").value,
                             "regions": app.multiselect(key="regions").value},
                    ranking_ui_and_report=region,
                    ranking=[dict(region="Miền Bắc", net_revenue_vnd=95000), dict(region="Miền Nam", net_revenue_vnd=80000)])


def test_tc16_missing_cost_is_disclosed_in_ui_and_business_report(tmp_path, monkeypatch, record_property):
    out = build(FIXTURES / "thieu_cost", tmp_path / "output")
    app = launch(out, monkeypatch)
    january(app)
    body = analysis_text(app)
    rendered = report_file(out, tmp_path / "tc16.md", *JANUARY, "--category", "Điện gia dụng", "--region", "Miền Bắc")
    assert rendered.strip() == "# Phân tích hoạt động kinh doanh C01\n\n" + body
    metrics = {kpi.label: kpi.value for kpi in app.metric}
    assert metrics == {"Doanh thu thuần (VND)": "95.000", "Giá vốn ròng (VND)": "—",
                       "Lợi nhuận gộp (VND)": "—", "Số đơn hoàn thành": "1"}
    assert any("Thiếu dữ liệu giá vốn" in warning.value for warning in app.warning)
    assert "| 95.000 | — | — | 1 |" in rendered
    assert "**Thiếu dữ liệu giá vốn**. Chưa đủ dữ liệu để công bố giá vốn ròng và lợi nhuận gộp" in rendered
    assert "Chưa đủ dữ liệu để kết luận danh mục dẫn đầu về lợi nhuận." in rendered
    assert "Chưa đủ dữ liệu để so sánh thứ hạng lợi nhuận" in rendered
    assert "dẫn đầu lợi nhuận gộp" not in rendered and "35.000" not in rendered
    record_analysis(record_property, fixture="thieu_cost", ui_metrics=metrics,
                    ui_warnings=[item.value for item in app.warning], report=rendered)


def test_equal_regions_are_all_named_and_empty_selection_has_no_ranking(tmp_path, monkeypatch, record_property):
    source = add_southern_order("a_o01_cung_thang", tmp_path / "source", 95000)
    app = launch(build(source, tmp_path / "output"), monkeypatch)
    january(app)
    region = regional_excerpt(analysis_text(app))
    assert "Miền Bắc, Miền Nam đồng hạng cao nhất với **95.000 đồng**." in region
    app.multiselect(key="regions").set_value([]).run()
    empty = analysis_text(app)
    assert "| 0 | 0 | 0 | 0 |" in empty and "Không có sự kiện" in empty
    assert "Khu vực nào có doanh thu" not in empty
    record_analysis(record_property, tied_regional_excerpt=region, empty_selection=empty)


def test_known_category_gets_profit_explanation_after_filtering(tmp_path, monkeypatch, record_property):
    source = shutil.copytree(FIXTURES / "b_o01_hai_dong", tmp_path / "source")
    path = source / "lines.csv"
    lines = path.read_text(encoding="utf-8")
    path.write_text(lines.replace("L12,O01,P02,1,50000,30000,0", "L12,O01,P02,1,50000,,0"), encoding="utf-8")
    app = launch(build(source, tmp_path / "output"), monkeypatch)
    january(app)
    assert "Thiếu dữ liệu giá vốn" in analysis_text(app)
    app.multiselect(key="categories").set_value(["Điện gia dụng"]).run()
    filtered = analysis_text(app)
    assert "Thiếu dữ liệu giá vốn" not in filtered
    assert "| 70.000 | 40.000 | 30.000 | 1 |" in filtered
    assert "Điện gia dụng dẫn đầu lợi nhuận gộp với **30.000 đồng**." in filtered
    record_analysis(record_property, selected_category="Điện gia dụng", analysis=filtered)


def test_main_analysis_markdown_matches_recreated_pipeline(tmp_path):
    main = build(ROOT / "data" / "raw", tmp_path / "main")
    example = build(FIXTURES / "o01_tra_khac_thang", tmp_path / "o01")
    rendered = report_file(main, tmp_path / "analysis.md", "--o01-output-dir", str(example),
                           "--dataset", "c01-synthetic-v1 (seed 42)",
                           "--start-date", "2026-01-01", "--end-date", "2026-03-31")
    assert rendered == (ROOT / "docs" / "analysis.md").read_text(encoding="utf-8")
    assert rendered.count("**Giới hạn.**") == 5
    assert "| 2026-01-10 | SALE:L01 | 190.000 |" in rendered
    assert "| 2026-02-05 | RETURN:R01 | -95.000 |" in rendered
