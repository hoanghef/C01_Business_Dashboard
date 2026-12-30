"""Kiểm tra tiếp nhận và làm sạch qua lệnh CLI của C01."""

import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "data" / "fixtures"
TABLES = {"orders", "lines", "products", "returns", "calendar"}


def run_pipeline(source, output):
    return subprocess.run(
        [sys.executable, "-m", "src.pipeline", "--input-dir", str(source), "--output-dir", str(output)],
        cwd=ROOT, capture_output=True, encoding="utf-8", timeout=30,
    )


def report(output):
    return json.loads((output / "quality_report.json").read_text(encoding="utf-8"))


def csv_rows(output, name):
    with (output / "clean" / f"{name}.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def rejections(output):
    lines = (output / "rejected" / "rejected_rows.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def check_counts(quality, table, counts):
    stats = quality["files"][table]
    assert (stats["rows_read"], stats["rows_kept"], stats["rows_rejected"]) == counts
    assert stats["balanced"] is True


def test_tc01_complete_schema(tmp_path, observed):
    result = run_pipeline(FIXTURES / "a_o01_cung_thang", tmp_path)
    assert result.returncode == 0, result.stderr
    quality = report(tmp_path)
    assert quality["status"] == "SUCCESS"
    assert set(quality["files"]) == TABLES
    for table in TABLES:
        count = 90 if table == "calendar" else 1
        assert quality["files"][table]["errors"] == []
        check_counts(quality, table, (count, count, 0))
        assert len(csv_rows(tmp_path, table)) == count
    assert rejections(tmp_path) == []
    location = {"table": "orders", "source_file": "orders.csv", "source_line": "2", "key": "O01"}
    assert location in csv_rows(tmp_path, "source_rows")
    observed(exit_code=result.returncode, status=quality["status"], tables=quality["files"], source_row=location)


def test_tc02_missing_order_id(tmp_path, observed):
    output = tmp_path / "output"
    source = FIXTURES / "thieu_order_id"
    result = run_pipeline(source, output)
    assert result.returncode != 0 and "orders.csv" in result.stderr and "order_id" in result.stderr
    first_files = sorted(p.name for p in output.iterdir())
    assert first_files == ["quality_report.json"]
    first_exit = result.returncode
    quality = report(output)
    assert quality["status"] == "FAILED"
    assert quality["files"]["orders"]["status"] == "SCHEMA_ERROR"
    assert quality["files"]["orders"]["rows_read"] is None
    assert quality["files"]["orders"]["errors"] == [{"code": "MISSING_COLUMNS", "columns": ["order_id"]}]

    # Sau một lần thành công, cùng lỗi chỉ đổi báo cáo và giữ các tệp cũ nguyên vẹn.
    result = run_pipeline(FIXTURES / "a_o01_cung_thang", output)
    assert result.returncode == 0, result.stderr
    old_outputs = {p: (p.read_bytes(), p.stat().st_mtime_ns) for folder in ("clean", "rejected")
                   for p in (output / folder).iterdir()}
    result = run_pipeline(source, output)
    assert result.returncode != 0 and report(output)["status"] == "FAILED"
    assert old_outputs == {p: (p.read_bytes(), p.stat().st_mtime_ns) for folder in ("clean", "rejected")
                           for p in (output / folder).iterdir()}
    observed(exit_code=first_exit, files_written=first_files, orders=quality["files"]["orders"],
             retry_exit_code=result.returncode, old_outputs_unchanged=True)


def test_tc03_duplicate_line_id(tmp_path, observed):
    result = run_pipeline(FIXTURES / "trung_line_id", tmp_path)
    assert result.returncode == 0, result.stderr
    check_counts(report(tmp_path), "lines", (3, 1, 2))
    kept = [row["line_id"] for row in csv_rows(tmp_path, "lines")]
    assert kept == ["L11"]
    rejected = rejections(tmp_path)
    assert [(row["source_line"], row["key"]) for row in rejected] == [(3, "L12"), (4, "L12")]
    for row in rejected:
        assert row["table"] == "lines" and row["source_file"] == "lines.csv"
        assert row["source_data"]["line_id"] == "L12"
        assert row["reasons"] == [{"code": "DUPLICATE_KEY", "field": "line_id"}]
    observed(kept=kept, rejected=rejected)


def test_tc04_unknown_product(tmp_path, observed):
    result = run_pipeline(FIXTURES / "san_pham_khong_ton_tai", tmp_path)
    assert result.returncode == 0, result.stderr
    check_counts(report(tmp_path), "lines", (2, 1, 1))
    check_counts(report(tmp_path), "returns", (0, 0, 0))
    assert (tmp_path / "clean" / "returns.csv").read_text(encoding="utf-8") == "return_id,line_id,date,qty,refund_vnd\n"
    kept = [row["line_id"] for row in csv_rows(tmp_path, "lines")]
    assert kept == ["L11"]
    rejected, = rejections(tmp_path)
    assert rejected["source_line"] == 3 and rejected["key"] == "L12"
    assert rejected["source_data"]["product_id"] == "P99"
    assert rejected["reasons"] == [{"code": "UNKNOWN_PRODUCT", "field": "product_id"}]
    observed(kept=kept, rejected=rejected)


@pytest.mark.parametrize(("content", "code"), [
    (None, "MISSING_FILE"),
    (b"\xff", "UNREADABLE_CSV"),
    (b'product_id,category\n"unclosed', "UNREADABLE_CSV"),
    (b"product_id,category,category\n", "DUPLICATE_COLUMNS"),
])
def test_file_errors_prevent_publication(tmp_path, content, code):
    source = shutil.copytree(FIXTURES / "a_o01_cung_thang", tmp_path / "source")
    path = source / "products.csv"
    if content is None:
        path.unlink()
    else:
        path.write_bytes(content)
    output = tmp_path / "output"
    result = run_pipeline(source, output)
    assert result.returncode != 0 and code in result.stderr
    assert report(output)["files"]["products"]["errors"][0]["code"] == code
    assert not (output / "clean").exists()


def test_keeps_cancelled_orders_and_distinguishes_zero_and_missing_cost(tmp_path):
    source = shutil.copytree(FIXTURES / "thieu_cost", tmp_path / "source")
    (source / "orders.csv").write_text(
        "order_id,date,region,status,customer_id\n"
        "O01,2026-01-10,Miền Bắc,COMPLETED,C001\n"
        "0002,2026-01-10,Miền Bắc,CANCELLED,0007\n", encoding="utf-8",
    )
    with (source / "lines.csv").open("a", encoding="utf-8") as stream:
        stream.write("0003,0002,P01,1,50000,0,0\n")
    output = tmp_path / "output"
    result = run_pipeline(source, output)
    assert result.returncode == 0, result.stderr
    assert [(row["order_id"], row["customer_id"], row["status"]) for row in csv_rows(output, "orders")] == [
        ("O01", "C001", "COMPLETED"), ("0002", "0007", "CANCELLED"),
    ]
    assert [(row["line_id"], row["cost"]) for row in csv_rows(output, "lines")] == [("L01", ""), ("0003", "0")]
    assert [(item["code"], item["key"]) for item in report(output)["warnings"]] == [("MISSING_COST", "L01")]


def test_return_limits_use_date_then_id_and_keep_later_valid_rows(tmp_path):
    source = shutil.copytree(FIXTURES / "a_o01_cung_thang", tmp_path / "source")
    (source / "returns.csv").write_text(
        "return_id,line_id,date,qty,refund_vnd\n"
        "R03,L01,2026-02-01,1,95000\n"
        "R02,L01,2026-01-20,2,120000\n"
        "R01,L01,2026-01-20,1,95000\n", encoding="utf-8",
    )
    output = tmp_path / "output"
    result = run_pipeline(source, output)
    assert result.returncode == 0, result.stderr
    assert {row["return_id"] for row in csv_rows(output, "returns")} == {"R01", "R03"}
    rejected, = rejections(output)
    assert rejected["key"] == "R02" and rejected["source_line"] == 3
    assert [reason["code"] for reason in rejected["reasons"]] == [
        "RETURN_QTY_EXCEEDS_SALE", "RETURN_REFUND_EXCEEDS_SALE",
    ]
    check_counts(report(output), "returns", (3, 2, 1))


def test_removed_parent_keys_cascade_to_lines_and_returns(tmp_path):
    source = shutil.copytree(FIXTURES / "a_o01_cung_thang", tmp_path / "source")
    with (source / "orders.csv").open("a", encoding="utf-8") as stream:
        stream.write(" O01 ,2026-01-10,Miền Bắc,COMPLETED,C002\n")
    output = tmp_path / "output"
    result = run_pipeline(source, output)
    assert result.returncode == 0, result.stderr
    assert [(row["key"], row["reasons"][0]["code"]) for row in rejections(output)] == [
        ("O01", "DUPLICATE_KEY"), ("O01", "DUPLICATE_KEY"),
        ("L01", "UNKNOWN_ORDER"), ("R01", "UNKNOWN_LINE"),
    ]
