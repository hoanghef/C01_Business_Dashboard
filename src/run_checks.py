"""Chạy hồi quy C01 và lưu kết quả kiểm thử có thể kiểm chứng."""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp

from .database import DATABASE_NAME, open_readonly


ROOT = Path(__file__).resolve().parents[1]
CODE_PATHS = ("app.py", "src", "sql", "tests", "requirements.txt", "requirements-lock.txt", "docs/analysis.md")
STATUSES = ("PASS", "FAIL", "BLOCKED", "NOT_RUN")
OBSERVATION_PROPERTIES = ("observed", "dashboard", "reconciliation", "analysis")
CASES = (
    ("TC01", "US01", "a_o01_cung_thang", "test_validation.py::test_tc01_complete_schema",
     "Đọc được năm bảng đủ cột và báo cáo kết quả tiếp nhận."),
    ("TC02", "US01", "thieu_order_id", "test_validation.py::test_tc02_missing_order_id",
     "Thiếu orders.order_id phải báo lỗi và dừng trước khi xuất bảng sạch mới."),
    ("TC03", "US02", "trung_line_id", "test_validation.py::test_tc03_duplicate_line_id",
     "Cách ly bản ghi trùng line_id và ghi lý do."),
    ("TC04", "US02", "san_pham_khong_ton_tai", "test_validation.py::test_tc04_unknown_product",
     "Cách ly dòng có sản phẩm không tồn tại."),
    ("TC05", "US03", "b_o01_hai_dong", "test_sqlite_revenue.py::test_tc05_two_lines_one_order",
     "SQLite giữ hai dòng riêng thuộc một đơn O01."),
    ("TC06", "US03", "c_o01_tra_hai_luot", "test_sqlite_revenue.py::test_tc06_one_sale_two_returns",
     "Một sự kiện bán 190000 VND và hai lượt trả -95000 VND, tổng 0 VND."),
    ("TC07", "US04", "a_o01_cung_thang", "test_sqlite_revenue.py::test_tc07_net_revenue_after_same_month_return",
     "O01 sau trả cùng tháng có doanh thu thuần 95000 VND."),
    ("TC08", "US04", "don_huy", "test_sqlite_revenue.py::test_tc08_cancelled_order_has_no_revenue_event",
     "Đơn hủy không sinh sự kiện doanh thu."),
    ("TC09", "US05", "a_o01_cung_thang", "test_metrics.py::test_tc09_o01_profit_after_return_in_same_month",
     "O01 có doanh thu 95000, giá vốn 60000, lợi nhuận 35000 VND và 1 đơn."),
    ("TC10", "US05", "b_o01_hai_dong", "test_metrics.py::test_tc10_count_once_across_two_categories",
     "Hai dòng thuộc hai danh mục vẫn chỉ đếm 1 đơn ở tổng."),
    ("TC11", "US06", "o01_tra_khac_thang", "test_dashboard.py::test_tc11_january_ui_matches_independent_sql",
     "Lọc tháng 1 trên dashboard cho 190000, 120000, 70000 VND và 1 đơn, khớp SQL độc lập."),
    ("TC12", "US06", "ky_trong", "test_dashboard.py::test_tc12_empty_march_shows_zero_and_empty_detail",
     "Kỳ trống hiển thị 0 hoặc thông báo không có dữ liệu, giao diện không lỗi."),
    ("TC13", "US07", "b_o01_hai_dong", "test_reconcile.py::test_tc13_category_revenue_matches_total_and_order_count_is_distinct",
     "Doanh thu danh mục 70000 + 50000 bằng tổng 120000 VND, tổng có 1 đơn."),
    ("TC14", "US07", "a_o01_cung_thang", "test_reconcile.py::test_tc14_copied_kpi_detects_plus_1000_and_original_matches",
     "Bản sao cố ý lệch +1000 VND báo Không khớp. So lại bản gốc báo Khớp."),
    ("TC15", "US08", "a_o01_cung_thang + O02", "test_analysis.py::test_tc15_region_ranking_and_conclusion_agree_in_ui_and_report",
     "Bảng và kết luận tháng 1 ghi Miền Bắc 95000 VND cao hơn Miền Nam 80000 VND, kèm bộ lọc và phép tính."),
    ("TC16", "US08", "thieu_cost", "test_analysis.py::test_tc16_missing_cost_is_disclosed_in_ui_and_business_report",
     "UI và báo cáo giữ 95000 VND, 1 đơn, cảnh báo thiếu giá vốn và không công bố lợi nhuận."),
)


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sha256(content):
    return hashlib.sha256(content).hexdigest()


def fixture_version(folder):
    hashes = {p.name: sha256(p.read_bytes().replace(b"\r\n", b"\n")) for p in sorted(folder.glob("*.csv"))}
    return "sha256:" + sha256(json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode("ascii"))


def input_hashes():
    return {path.relative_to(ROOT).as_posix(): sha256(path.read_bytes())
            for folder in (ROOT / "data/raw", ROOT / "data/fixtures")
            for path in folder.rglob("*") if path.is_file()}


def code_version():
    git = ["git", "-c", f"safe.directory={ROOT.as_posix()}", "-c", "core.safecrlf=false"]

    def get(*args):
        return subprocess.check_output([*git, *args], cwd=ROOT, encoding="utf-8").strip()

    base = get("rev-parse", "HEAD")
    changed = set(get("diff", "--name-only", "HEAD", "--", *CODE_PATHS).splitlines())
    changed.update(get("ls-files", "--others", "--exclude-standard", "--", *CODE_PATHS).splitlines())
    blobs = {name: get("hash-object", f"--path={name}", name) if (ROOT / name).is_file() else None
             for name in sorted(changed)}
    fingerprint = sha256(json.dumps({"base": base, "blobs": blobs}, sort_keys=True).encode("utf-8"))
    return {"base_commit": base, "changed_blobs": blobs, "id": "sha256:" + fingerprint}


def invoke(module, *args):
    try:
        return subprocess.run([sys.executable, "-B", "-m", module, *map(str, args)], cwd=ROOT, capture_output=True,
                              encoding="utf-8", errors="replace", timeout=180,
                              env={**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"{module} vượt thời gian chạy trong thư mục tạm.") from error


def diagnostic(message, scratch):
    message = message.replace(str(ROOT), "<project>").replace(str(scratch), "<temp>")
    # Chỉ giữ các dòng chẩn đoán ngắn, loại đường dẫn tuyệt đối khỏi minh chứng công khai.
    message = re.sub(r"(?i)[a-z]:[\\/][^\r\n]*|(?<![\w.])/(?:home|Users|tmp|private|var)/[^\r\n]*",
                     "<đường dẫn>", message)
    return message.strip()[:450]


def read_pytest(xml, exit_code, scratch):
    suites = ET.parse(xml).findall(".//testsuite")
    totals = {field: sum(int(suite.get(field, "0")) for suite in suites)
              for field in ("tests", "failures", "errors", "skipped")}
    index = {}
    outcomes = Counter()
    for suite in suites:
        for test in suite.findall("testcase"):
            name = test.get("name")
            filename = test.get("classname", "").rsplit(".", 1)[-1]
            node = f"tests/{filename}.py::{name}"
            status, reason = "PASS", ""
            for kind, state in (("error", "BLOCKED"), ("failure", "FAIL"), ("skipped", "NOT_RUN")):
                problem = test.find(kind)
                if problem is not None:
                    status = state
                    reason = diagnostic(problem.get("message") or problem.text or kind, scratch)
                    break
            properties = {item.get("name"): item.get("value") for item in test.findall("properties/property")}
            if node in index:
                index[node] = {"status": "BLOCKED", "reason": "Nhiều kết quả JUnit trùng mã ca pytest.", "properties": {}}
            else:
                index[node] = {"status": status, "reason": reason, "properties": properties}
            outcomes[status] += 1
    return {**totals, "passed": outcomes["PASS"], "exit_code": exit_code, "outcomes": dict(sorted(outcomes.items()))}, index


def mandatory_results(pytest, index, version, executed_at):
    rows = []
    for case, requirement, fixture, test, expected in CASES:
        node = "tests/" + test
        outcome = index.get(node)
        actual, reason = None, ""
        if outcome is None:
            status = "BLOCKED" if pytest.get("runner_error") or pytest.get("exit_code") in (2, 3, 4) else "NOT_RUN"
            reason = pytest.get("runner_error") or "Không có kết quả của ca trong JUnit."
        else:
            status, reason = outcome["status"], outcome["reason"]
            if status == "PASS":
                properties = outcome["properties"]
                observation = next((properties[key] for key in OBSERVATION_PROPERTIES if key in properties), None)
                try:
                    actual = json.loads(observation) if observation else None
                except (TypeError, ValueError):
                    actual = None
                if not isinstance(actual, dict) or not actual:
                    status, reason = "BLOCKED", "Pytest đạt nhưng không có số liệu quan sát hợp lệ trong JUnit."
                    actual = None
        if "+" in fixture:
            data_version = actual.get("fixture_version") if actual else None
            if status == "PASS" and not data_version:
                status, reason = "BLOCKED", "Thiếu SHA-256 của bộ mẫu biến thể đã chạy."
        else:
            folder = ROOT / "data/fixtures" / fixture
            data_version = fixture_version(folder) if folder.is_dir() else None
        rows.append(dict(case_id=case, requirement_id=requirement, fixture=fixture, pytest_node=node,
                         expected=expected, actual=actual, status=status, reason=reason, executed_at=executed_at,
                         data_version=data_version, code_version=version["id"], evidence_path="summary.json",
                         evidence_key=f"cases.{case}"))
    return rows


def check_main(scratch, inputs):
    def run(module, *args):
        result = invoke(module, *args)
        if result.returncode != 0:
            raise RuntimeError(f"{module} trả mã {result.returncode}. {diagnostic(result.stderr, scratch)}")
        return result.stdout

    output, example = scratch / "main", scratch / "o01"
    run("src.pipeline", "--output-dir", output)
    quality = json.loads((output / "quality_report.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "data/raw/manifest.json").read_text(encoding="utf-8"))
    tables = {name: {key: entry[key] for key in ("rows_read", "rows_kept", "rows_rejected", "balanced")}
              for name, entry in quality["files"].items()}
    with open_readonly(output / "processed" / DATABASE_NAME) as connection:
        orders, regions = connection.execute("SELECT COUNT(DISTINCT order_id), COUNT(DISTINCT region) FROM orders").fetchone()
        months = [row[0] for row in connection.execute("SELECT DISTINCT substr(date,1,7) FROM orders ORDER BY 1")]
        products, = connection.execute("SELECT COUNT(*) FROM products").fetchone()
        lines, = connection.execute("SELECT COUNT(*) FROM lines").fetchone()
        violations = connection.execute("PRAGMA foreign_key_check").fetchall()
    manifest_match = all(entry["sha256"] == manifest["tables"][entry["source_file"]]["sha256"]
                         == inputs["data/raw/" + entry["source_file"]] for entry in quality["files"].values())
    reconciliation = list(csv.DictReader(io.StringIO(run("src.reconcile", "--output-dir", output)), delimiter="\t"))
    run("src.pipeline", "--input-dir", ROOT / "data/fixtures/o01_tra_khac_thang", "--output-dir", example)
    report_file = scratch / "analysis.md"
    run("src.analysis", "--output-dir", output, "--o01-output-dir", example, "--report", report_file,
        "--dataset", "c01-synthetic-v1 (seed 42)", "--start-date", "2026-01-01", "--end-date", "2026-03-31")
    report = report_file.read_text(encoding="utf-8")
    report_matches = report == (ROOT / "docs/analysis.md").read_text(encoding="utf-8")
    rejected = [json.loads(line) for line in (output / "rejected/rejected_rows.jsonl").read_text(encoding="utf-8").splitlines()]
    checks = {
        "dataset_size": (orders, products, regions) == (100, 10, 3) and lines >= 200
                        and months == ["2026-01", "2026-02", "2026-03"],
        "balanced_rows": all(table["balanced"] for table in tables.values()),
        "manifest_matches_input": manifest_match,
        "foreign_keys": not violations,
        "analysis_matches_committed_report": report_matches,
        "reconciliation_has_no_mismatch": bool(reconciliation) and all(row["Trạng thái"] == "Khớp" for row in reconciliation),
        "injected_errors_traced": {(r["key"], r["source_line"], error["code"]) for r in rejected for error in r["reasons"]}
                                  >= {(r["record_id"], r["csv_line"], r["code"]) for r in manifest["injected_errors"]},
    }
    return {
        "status": "PASS" if all(checks.values()) else "FAIL", "checks": checks,
        "data_version": manifest["dataset_version"], "seed": manifest["seed"],
        "orders": orders, "products": products, "regions": regions, "months": months, "clean_lines": lines,
        "tables": tables, "events": quality["sqlite"]["events"], "foreign_key_violations": violations,
        "rejected": rejected, "reconciliation_rows": len(reconciliation),
        "reconciliation_totals": [row for row in reconciliation if row["Phạm vi"] == "Tổng"],
        "analysis_sha256": sha256(report.encode("utf-8")),
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "evidence/runs",
                        help="Thư mục cha chứa các lần chạy. Mặc định là evidence/runs/.")
    args = parser.parse_args()
    if any(args.output_dir.resolve().is_relative_to((ROOT / folder).resolve())
           for folder in ("data/raw", "data/fixtures")):
        parser.exit(2, "Chọn thư mục minh chứng bên ngoài thư mục dữ liệu nguồn và bộ mẫu.\n")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output = Path(mkdtemp(prefix="c01-", dir=args.output_dir))
    started = now()
    before, version = input_hashes(), code_version()
    with TemporaryDirectory(prefix="c01-checks-") as directory:
        scratch = Path(directory)
        xml = scratch / "pytest.xml"
        exit_code = None
        try:
            result = invoke("pytest", "-q", "-p", "no:cacheprovider", "-o", "junit_family=legacy",
                            "--basetemp", scratch / "tests", "--junitxml", xml)
            exit_code = result.returncode
            pytest, index = read_pytest(xml, exit_code, scratch)
        except (ET.ParseError, OSError, RuntimeError, ValueError) as error:
            pytest, index = {"exit_code": exit_code, "runner_error": diagnostic(str(error), scratch)}, {}
        rows = mandatory_results(pytest, index, version, now())
        try:
            main_data = check_main(scratch, before)
        except (OSError, RuntimeError, ValueError, sqlite3.Error, KeyError) as error:
            main_data = {"status": "BLOCKED", "reason": diagnostic(str(error), scratch)}

    after = input_hashes()
    changed = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
    code_unchanged = version == code_version()
    counts = {status: sum(row["status"] == status for row in rows) for status in STATUSES}
    ok = pytest.get("exit_code") == 0 and counts["PASS"] == len(CASES) and main_data["status"] == "PASS"
    ok = ok and not changed and code_unchanged
    summary = {
        "started_at": started, "finished_at": now(), "code_version": version, "code_unchanged": code_unchanged,
        "status": "PASS" if ok else "FAIL", "required_counts": counts, "pytest": pytest, "main": main_data,
        "source_files_checked": len(before), "source_changes": changed,
        "input_hashes_before": before, "input_hashes_after": after,
        "test_nodes": {node: {key: result[key] for key in ("status", "reason")} for node, result in sorted(index.items())},
        "cases": {row["case_id"]: row for row in rows},
    }
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (output / "test_results.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=tuple(rows[0]))
        writer.writeheader()
        for row in rows:
            actual = row["actual"]
            writer.writerow({**row, "actual": json.dumps(actual, ensure_ascii=False) if actual is not None else ""})
    print(f"TC01–TC16 | " + ", ".join(f"{key}={value}" for key, value in counts.items()))
    print(f"pytest | {pytest.get('passed', 0)} đạt / {pytest.get('tests', 0)} ca | mã thoát {pytest['exit_code']}")
    print(f"Bộ chính | {main_data['status']} | Kết quả: {output}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
