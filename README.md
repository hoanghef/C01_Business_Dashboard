# C01 — Xây dựng bảng điều khiển phân tích hoạt động kinh doanh

Dự án thực tập phân tích dữ liệu bán lẻ giả lập. Pipeline làm sạch CSV và nạp SQLite (US01–US04). Dashboard Streamlit hiển thị KPI, biểu đồ Plotly và chi tiết bán/trả (US05–US06), đối soát KPI bằng SQL độc lập (US07) và trả lời năm câu hỏi nghiệp vụ theo bộ lọc (phần phân tích của US08).

## Bắt đầu trên Windows

Cần Git và Python 3.13. Mở PowerShell tại thư mục muốn đặt bản clone. Sau `Set-Location`, chạy các lệnh còn lại từ gốc dự án.

```powershell
git clone https://github.com/hoanghef/C01_Business_Dashboard.git
Set-Location C01_Business_Dashboard
$Python313 = 'python'
& $Python313 --version
& $Python313 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m src.pipeline
.\.venv\Scripts\python.exe -m src.reconcile
.\.venv\Scripts\python.exe -m src.run_checks
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Xác nhận `--version` in `3.13.x` trước khi tạo `.venv`. Nếu lệnh `python` chọn phiên bản khác, gán `$Python313` thành đường dẫn đến Python 3.13 trên máy, như `'C:\Path\To\Python313\python.exe'` rồi thử lại. Các lệnh gọi interpreter trong `.venv` trực tiếp, nên không cần kích hoạt môi trường. Mở **Local URL** do Streamlit in ra.

Repo đã có CSV giả lập và bộ mẫu. Chạy pipeline ngay sau khi cài gói. SQLite sinh từ pipeline. Xem [hướng dẫn người nhận và bài kiểm chứng O01](docs/user_guide.md), [báo cáo dự án](docs/final_report.md) và [danh mục bàn giao](docs/handover.md).

## Sinh dữ liệu giả lập

Từ thư mục gốc trong PowerShell, chạy công cụ bằng interpreter của dự án:

```powershell
.\.venv\Scripts\python.exe -m src.generate_data --seed 42
```

Lệnh mặc định ghi năm tệp CSV và `manifest.json` vào `data/raw/`. Nếu một tệp đầu ra đã có, công cụ dừng và giữ nguyên tệp hiện hữu. Trong bản clone đã có dữ liệu, chọn thư mục đầu ra mới để sinh lại:

```powershell
$outputDir = Join-Path ([IO.Path]::GetTempPath()) ("c01-data-" + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m src.generate_data --seed 42 --output-dir $outputDir
Get-Content -LiteralPath (Join-Path $outputDir 'manifest.json') -Encoding UTF8
```

Cùng seed, phiên bản công cụ và môi trường Python đã ghi trong dự án cho nội dung CSV giống nhau. Chỉ cần sinh lại khi kiểm tra khả năng tái lập hoặc muốn thử bộ dữ liệu mới. Trong `manifest.json`, `base_rows` đếm các bản ghi cơ sở trước khi chèn lỗi, `injected_error_rows` đếm bản ghi lỗi thêm vào, `csv_rows` đếm bản ghi thực tế sau tiêu đề và `sha256` dùng để kiểm tra nội dung tệp. `injected_errors` chỉ ra mã bản ghi và số dòng CSV, với dòng tiêu đề là dòng 1.

Dữ liệu và mã khách đều là giả lập. Công cụ dùng giá vốn đơn vị và giới hạn hoàn trả lũy kế theo [quy ước đề xuất](docs/business_rules.md) đang chờ người hướng dẫn xác nhận. Lỗi thiếu cột nằm trong bộ mẫu riêng để có thể thử trường hợp dừng nhập độc lập. [Kế hoạch kiểm thử](docs/test_plan.md) chỉ rõ thư mục của từng bộ mẫu.

## Chạy pipeline và tạo SQLite

Chạy từ thư mục gốc bằng PowerShell. Mặc định, lệnh đọc `data/raw/` và ghi các đầu ra dưới `data/`.

```powershell
.\.venv\Scripts\python.exe -m src.pipeline
```

Để chạy một bộ mẫu và giữ kết quả ở thư mục tạm riêng:

```powershell
$outputDir = Join-Path ([IO.Path]::GetTempPath()) ("c01-validation-" + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m src.pipeline --input-dir data/fixtures/a_o01_cung_thang --output-dir $outputDir
Get-Content -LiteralPath (Join-Path $outputDir 'quality_report.json') -Encoding UTF8
```

| Đường dẫn dưới thư mục đầu ra | Nội dung |
| --- | --- |
| `clean/{orders,lines,products,returns,calendar}.csv` | Năm bảng sạch theo tên cột trong từ điển. Mã được xử lý như chuỗi. `cost` chưa biết được ghi thành ô trống. |
| `clean/source_rows.csv` | Ánh xạ khóa từng bản ghi sạch sang tệp và số dòng nguồn. |
| `rejected/rejected_rows.jsonl` | Một bản ghi JSON cho mỗi dòng cách ly, kèm tệp, dòng bắt đầu của bản ghi CSV, khóa, giá trị nguồn và các mã lý do. |
| `processed/c01.sqlite3` | Năm bảng quan hệ sạch và `fact_events`. Tệp mặc định là `data/processed/c01.sqlite3`, được tạo lại bằng lệnh pipeline sau khi clone. |
| `quality_report.json` | Trạng thái, SHA-256 đầu vào, số đọc/giữ/cách ly, lỗi và cảnh báo. Khi thành công, báo cáo còn ghi số dòng SQLite, số sự kiện và kết quả kiểm tra khóa ngoại. |

Chỉ dùng đầu ra của lần chạy khi báo cáo ghi `SUCCESS`. Pipeline tạo SQLite trong thư mục tạm, bật khóa ngoại trên kết nối ghi, chạy `PRAGMA foreign_key_check` và so số dòng với dữ liệu đã làm sạch. Nếu sai lược đồ đầu vào hoặc nạp SQLite thất bại, báo cáo ghi `FAILED` và giữ nguyên CSV cùng SQLite của lần hoàn tất trước đó. Nếu lần chạy bị ngắt trong lúc xuất, báo cáo có thể còn `IN_PROGRESS`. Tệp `returns.csv` chỉ có tiêu đề hợp lệ được đọc như bảng rỗng.

Chạy lại TC01–TC16 và các kiểm tra bổ sung bằng `.\.venv\Scripts\python.exe -m pytest -q`. Xem kết quả thực tế trong [kế hoạch kiểm thử](docs/test_plan.md).

### Xem chi tiết O01 và tổng doanh thu thuần

Ví dụ sau dùng bộ A vì mã `O01` thuộc bộ mẫu riêng. Lệnh in hai sự kiện, bán 190.000 đồng và trả −95.000 đồng, rồi in doanh thu thuần tháng 1 là 95.000 đồng.

```powershell
$outputDir = Join-Path ([IO.Path]::GetTempPath()) ("c01-o01-" + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m src.pipeline --input-dir data/fixtures/a_o01_cung_thang --output-dir $outputDir
if ($LASTEXITCODE -eq 0) {
@'
from contextlib import closing
from pathlib import Path
import sqlite3
import sys

db = Path(sys.argv[1]).resolve() / "processed" / "c01.sqlite3"
params = dict(order_id="O01", start_date="2026-01-01", end_date="2026-01-31",
              category=None, region=None, grain="month")
with closing(sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True)) as connection:
    for file in ("revenue_detail.sql", "revenue_by_period.sql"):
        query = (Path("sql") / file).read_text(encoding="utf-8")
        for row in connection.execute(query, params):
            print(row)
'@ | .\.venv\Scripts\python.exe -X utf8 - $outputDir
}
```

Dùng `grain="day"` để nhóm theo ngày hoặc `grain="month"` để nhóm theo tháng. Truy vấn lọc theo `event_date`, gồm cả ngày đầu và ngày cuối. Điền danh mục, khu vực hoặc mã đơn cụ thể vào tham số, hoặc dùng `None` để bỏ bộ lọc tương ứng. Truy vấn tổng hợp trả các kỳ có sự kiện khớp bộ lọc.

Một dòng bán ghép ngang với hai lượt trả tạo hai bản ghi cùng chứa tiền bán gốc. Cộng cột tiền bán trên kết quả ghép sẽ tính tiền bán hai lần. `SUM(DISTINCT ...)` khử trùng theo số tiền, nên hai dòng bán hợp lệ cùng 50.000 đồng sẽ chỉ được tính một lần. Pipeline dùng `UNION ALL` cho một sự kiện bán trên mỗi `line_id` và một sự kiện trả trên mỗi `return_id`, sau đó cộng số tiền có dấu.

### Gọi hàm KPI

Chạy `.\.venv\Scripts\python.exe -m src.pipeline` để tái tạo SQLite của bộ chính tại `data/processed/c01.sqlite3`. Hàm `calculate_kpis` cũng đọc được SQLite tạo ở Prompt 05. Ví dụ dưới đây dùng bộ A trong thư mục tạm để kiểm tra O01.

```powershell
$kpiOutput = Join-Path ([IO.Path]::GetTempPath()) ("c01-kpi-" + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m src.pipeline --input-dir data/fixtures/a_o01_cung_thang --output-dir $kpiOutput
if ($LASTEXITCODE -ne 0) { throw 'Pipeline O01 thất bại' }
@'
from pathlib import Path
import json
import sys
from src.metrics import calculate_kpis

db = Path(sys.argv[1]) / "processed" / "c01.sqlite3"
rows = calculate_kpis(db, start_date="2026-01-01", end_date="2026-01-31")
print(json.dumps(rows, ensure_ascii=False, indent=2))
'@ | .\.venv\Scripts\python.exe -X utf8 - $kpiOutput
```

- `start_date` và `end_date` lọc theo ngày sự kiện và tính cả hai đầu. Dùng `None` để bỏ qua một mốc. `categories` và `regions` nhận danh sách tên. `None` bỏ qua bộ lọc tương ứng, còn `[]` chọn không giá trị nào.
- `group_by=None` trả một dòng tổng. Dùng `"month"`, `"category"` hoặc `"region"` để nhận một dòng cho mỗi nhóm. Nhóm tháng dựa vào lịch và có thể gồm tháng trống trong phạm vi. Nhóm danh mục và khu vực chỉ trả các nhóm có sự kiện khớp.
- `status` là `OK` khi có sự kiện và biết đủ giá vốn, `MISSING_COST` khi có sự kiện thiếu giá vốn, hoặc `EMPTY` khi không có sự kiện. `MISSING_COST` giữ doanh thu và số đơn, trả `None` cho giá vốn ròng và lợi nhuận gộp. `EMPTY` trả 0 cho bốn KPI.

O01 bán hai sản phẩm có giá vốn 60.000 đồng mỗi chiếc, nên giá vốn bán là 120.000 đồng. Trả một chiếc làm giảm giá vốn 60.000 đồng vào ngày trả, còn lại 60.000 đồng giá vốn ròng nếu xem cùng kỳ. Doanh thu 95.000 đồng trừ giá vốn ròng 60.000 đồng cho lợi nhuận gộp 35.000 đồng. Chỉ sự kiện bán đóng góp `order_id` vào số đơn. Lọc kỳ chỉ có lượt trả của O01 cho 0 đơn mới.

Chạy các kiểm tra KPI bằng `.\.venv\Scripts\python.exe -m pytest -q tests/test_metrics.py`. Kết quả đã ghi trong [minh chứng Prompt 07](evidence/prompt07_kpis.json).

## Mở dashboard

Từ thư mục gốc trong PowerShell:

```powershell
.\.venv\Scripts\python.exe -m src.pipeline
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Mở **Local URL** do Streamlit in ra. Dashboard mặc định đọc `data/quality_report.json` và `data/processed/c01.sqlite3` ở chế độ chỉ đọc. App chỉ hiển thị số liệu khi pipeline đã công bố `SUCCESS`. Bấm **Làm mới dữ liệu** sau khi pipeline chạy lại. App đọc đầu ra mới trên mỗi lần tương tác.

Để mở bộ mẫu mà giữ nguyên dữ liệu chính, dùng `C01_OUTPUT_DIR` trong phiên PowerShell chạy Streamlit:

```powershell
$out = Join-Path ([IO.Path]::GetTempPath()) ("c01-dashboard-" + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m src.pipeline --input-dir data/fixtures/o01_tra_khac_thang --output-dir $out
if ($LASTEXITCODE -ne 0) { throw 'Pipeline bộ mẫu thất bại' }
$env:C01_OUTPUT_DIR = $out
.\.venv\Scripts\python.exe -m streamlit run app.py
# Sau khi dừng Streamlit bằng Ctrl+C
Remove-Item Env:C01_OUTPUT_DIR
```

Trong **Bộ lọc**, chọn `01/01/2026` đến `31/01/2026`, danh mục **Điện gia dụng** và khu vực **Miền Bắc** để xem TC11. Với TC12, đổi thư mục đầu vào thành `data/fixtures/ky_trong` rồi chọn `01/03/2026` đến `31/03/2026`. Dùng **Đặt lại bộ lọc** để chọn toàn bộ ngày, danh mục và khu vực.

Giao diện gửi cùng ngày và danh sách lựa chọn tới `calculate_kpis` để tính tổng và từng nhóm, rồi dùng cùng điều kiện SQL cho bảng sự kiện. Cả hai đầu ngày đều được tính. Khi bỏ hết danh mục hoặc khu vực, app gửi `[]` và không có sự kiện khớp. Hoàn trả lọc theo ngày trả, với danh mục và khu vực của giao dịch gốc. Số đơn của bảng tổng đếm lại trên toàn bộ tập bán đã lọc. Bảng **Xem chỉ số theo nhóm** giữ số liệu của các nhóm có đủ giá vốn ngay cả khi tổng đang thiếu giá vốn.

Chạy `.\.venv\Scripts\python.exe -m pytest -q tests/test_dashboard.py` để kiểm tra bộ lọc và giá trị hiển thị bằng Streamlit AppTest. [Minh chứng dashboard](evidence/prompt08_dashboard.json) có các giá trị thực tế và bộ lọc của TC11–TC12.

## Đối soát KPI

Mở phần **Đối soát** trên dashboard để xem số dòng khớp, không khớp và thiếu giá vốn theo từng phạm vi trong bộ lọc hiện tại. Bảng chi tiết ghi kết quả ứng dụng, kết quả SQL và sai lệch **ứng dụng − SQL**. Với sai lệch, chọn **Chỉ xem dòng không khớp**, sau đó chọn phạm vi và nhập mã đơn, mã dòng hoặc mã lượt trả để xem dòng nguồn của hai phía. Khi cả hai phía thiếu giá vốn, ô giá vốn ròng và lợi nhuận để trống với trạng thái **Thiếu dữ liệu giá vốn**. Một dòng riêng so sánh trạng thái và số sự kiện thiếu giá vốn.

Chạy đối soát từ PowerShell sau khi pipeline hoàn tất:

```powershell
.\.venv\Scripts\python.exe -m src.pipeline
.\.venv\Scripts\python.exe -m src.reconcile
```

Lệnh mặc định so sánh tổng, tháng, danh mục và khu vực. Dùng `--group-by total`, `month`, `category` hoặc `region` để chọn một mức. `--start-date` và `--end-date` nhận ngày `YYYY-MM-DD` và tính cả hai đầu. Lặp `--category` hoặc `--region` để chọn nhiều giá trị. Lệnh in bảng tab, trả `0` khi không có sai lệch, `1` khi có sai lệch và `2` khi đầu ra pipeline thiếu hoặc không hợp lệ.

Tái lập TC13 trên bộ B trong thư mục tạm:

```powershell
$out = Join-Path ([IO.Path]::GetTempPath()) ("c01-reconcile-" + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m src.pipeline --input-dir data/fixtures/b_o01_hai_dong --output-dir $out
if ($LASTEXITCODE -ne 0) { throw 'Pipeline bộ B thất bại' }
.\.venv\Scripts\python.exe -m src.reconcile --output-dir $out --start-date 2026-01-01 --end-date 2026-01-31 --category 'Điện gia dụng' --category 'Đồ bếp'
.\.venv\Scripts\python.exe -m pytest -q tests/test_reconcile.py
```

Cộng lại `fact_events` chỉ kiểm tra phép tổng hợp trên các sự kiện đã tạo. Nếu pipeline tạo sai ngày hoặc ghi trùng một dòng bán, hai phép tính dựa trên cùng `fact_events` có thể cùng cho kết quả sai. [SQL đối soát](sql/reconcile.sql) tính lại tiền bán từ `orders`, `lines`, `products` và tiền hoàn từ `returns` cùng dòng gốc. Nó đếm đơn duy nhất trong nhánh bán trên từng phạm vi, kể cả tổng. [Minh chứng đối soát](evidence/prompt09_reconciliation.json) ghi kết quả bộ chính, TC13 và phép thử sai lệch TC14 trên bản sao KPI trong bộ nhớ.

## Xem và tái lập phân tích nghiệp vụ

Mở phần **Phân tích** trên dashboard. Các bảng và kết luận dùng cùng ngày, danh mục và khu vực đang chọn. Nếu phạm vi thiếu giá vốn, phần này giữ doanh thu và số đơn, để trống giá vốn ròng và lợi nhuận gộp của nhóm bị ảnh hưởng, đồng thời ghi rõ khi chưa thể kết luận về lợi nhuận. Phần phân tích và lệnh tạo báo cáo dùng cùng quy tắc. Khi phát hiện sai lệch, hãy kiểm tra **Đối soát** trước khi dùng kết luận.

[Báo cáo bộ chính](docs/analysis.md) là bản chụp của `c01-synthetic-v1`, seed `42`, từ 01/01 đến 31/03/2026, gồm mọi danh mục và khu vực. Từ thư mục gốc, tạo lại báo cáo ở phạm vi đó và dùng bộ O01 riêng cho minh họa hoàn khác tháng:

```powershell
$analysisRun = Join-Path ([IO.Path]::GetTempPath()) ("c01-analysis-" + [guid]::NewGuid())
$main = Join-Path $analysisRun 'main'
$o01 = Join-Path $analysisRun 'o01'
.\.venv\Scripts\python.exe -m src.pipeline --output-dir $main
if ($LASTEXITCODE -ne 0) { throw 'Pipeline bộ chính thất bại' }
.\.venv\Scripts\python.exe -m src.pipeline --input-dir data/fixtures/o01_tra_khac_thang --output-dir $o01
if ($LASTEXITCODE -ne 0) { throw 'Pipeline bộ mẫu thất bại' }
.\.venv\Scripts\python.exe -m src.analysis --output-dir $main --o01-output-dir $o01 --dataset 'c01-synthetic-v1 (seed 42)' --start-date 2026-01-01 --end-date 2026-03-31 --report docs/analysis.md
```

Khi dùng bộ khác, đổi `--output-dir` sang thư mục có đầu ra pipeline tương ứng và đặt `--dataset` để ghi phiên bản hoặc tên bộ mẫu. Lặp `--category` hoặc `--region` để chọn nhiều giá trị. Có thể bỏ `--o01-output-dir` để xuất báo cáo riêng theo bộ lọc. Dùng `--report` với đường dẫn tệp Markdown cần ghi, hoặc bỏ tham số để in báo cáo.

Ví dụ truy vết TC15. Chọn tháng 1 và tất cả danh mục, khu vực trong bộ mẫu A có thêm O02. O01 thuộc Miền Bắc có 190.000 đồng tiền bán sau chiết khấu và hoàn 95.000 đồng trong tháng 1, còn 95.000 đồng thuần. O02 thuộc Miền Nam có 80.000 đồng tiền bán và 0 đồng hoàn. Bảng xếp hạng và kết luận vì vậy cùng ghi Miền Bắc dẫn trước. Chạy `.\.venv\Scripts\python.exe -m pytest -q tests/test_analysis.py` để tái lập TC15–TC16. [Minh chứng phân tích](evidence/prompt10_analysis.json) ghi bảng, kết luận và báo cáo của các bộ mẫu.

## Tài liệu phân tích và thiết kế

- [Yêu cầu, tiêu chí chấp nhận và kế hoạch 20 ngày](docs/requirements.md)
- [Quy tắc nghiệp vụ và phép tính mẫu O01](docs/business_rules.md)
- [Từ điển dữ liệu](docs/data_dictionary.md)
- [Thiết kế mô hình, luồng xử lý và đối soát](docs/design.md)
- [Kế hoạch kiểm thử và minh chứng](docs/test_plan.md)
- [Phân tích năm câu hỏi từ bộ dữ liệu chính](docs/analysis.md)
- [Truy vết yêu cầu US01–US08 và tình trạng bàn giao](docs/traceability.md)

## Kiểm tra toàn bộ và lưu minh chứng

```powershell
.\.venv\Scripts\python.exe -m src.run_checks
```

Lệnh chạy toàn bộ pytest, thu kết quả từng TC từ JUnit và tái tạo, đối soát, xuất báo cáo bộ chính trong thư mục tạm. Lệnh tạo một thư mục riêng dưới `evidence/runs/` và in đường dẫn của nó. Dùng `--output-dir` để đổi thư mục cha. `test_results.csv` ghi riêng 16 ca bắt buộc. `summary.json` ghi chi tiết quan sát, kết quả pytest, checksum, kiểm tra bộ chính và phiên bản mã. SQLite và JUnit thô chỉ dùng trong thư mục tạm.

Lệnh trả mã khác 0 nếu có ca lỗi, ca bắt buộc thiếu kết quả hoặc thiếu minh chứng, bộ chính không đạt, hay dữ liệu hoặc mã thay đổi trong lúc kiểm tra. Khi có sửa đổi trước commit, báo cáo ghi SHA nền và Git blob của các tệp mã hoặc kiểm thử đã thay đổi. Xem [kết quả Prompt 11](evidence/prompt11/test_results.csv) và [minh chứng JSON](evidence/prompt11/summary.json). [Bảng lịch sử từng chặng](evidence/test_results.csv) vẫn được giữ riêng.

## Chọn interpreter trong VS Code

Mở thư mục dự án và dùng extension **Python** của Microsoft. Bấm `Ctrl+Shift+P`, chọn **Python: Select Interpreter** rồi chọn `.venv\Scripts\python.exe` trong dự án. Nếu chưa thấy, dùng **Enter interpreter path** rồi chọn tệp đó từ thư mục clone. Xác nhận interpreter bằng `.\.venv\Scripts\python.exe -c "import sys; print(sys.executable)"`. Xem thêm [phiên bản môi trường](docs/environment.md).
