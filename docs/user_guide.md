# Hướng dẫn chạy và kiểm chứng C01 trên Windows

## 1. Clone và chuẩn bị Python

Mở PowerShell. Cần Git, Python **3.13** và truy cập kho gói để cài `requirements-lock.txt`. Các lệnh từ bước `Set-Location` trở đi chạy tại gốc bản clone.

```powershell
git --version
git clone https://github.com/hoanghef/C01_Business_Dashboard.git
Set-Location C01_Business_Dashboard
git rev-parse HEAD
$Python313 = 'python'
& $Python313 --version
```

Chỉ tiếp tục khi lệnh cuối in `3.13.x`. Nếu `python` không có trong `PATH` hoặc chọn bản khác, đặt `$Python313` thành đường dẫn đến Python 3.13 của máy, chẳng hạn `'C:\Path\To\Python313\python.exe'`, và kiểm tra lại. Môi trường đã ghi nhận được mô tả trong [tài liệu môi trường](environment.md).

```powershell
& $Python313 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Không tạo được môi trường ảo' }
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
if ($LASTEXITCODE -ne 0) { throw 'Không cài được các gói đã khóa' }
.\.venv\Scripts\python.exe -m pip check
```

Tiếp tục khi `pip check` báo `No broken requirements found`. Dùng trực tiếp `.venv\Scripts\python.exe` cho các lệnh sau.

## 2. Chạy bộ chính và mở dashboard

Repo đã chứa bộ giả lập `c01-synthetic-v1`, seed `42`, tại `data/raw/` và các bộ mẫu tại `data/fixtures/`. Dùng bộ đã commit để đối chiếu báo cáo bàn giao. Chỉ sinh lại để thử seed khác hoặc kiểm tra khả năng tái lập. Công cụ sinh từ chối ghi đè CSV đã có, nên khi cần dùng một thư mục đầu ra mới như ví dụ trong [README](../README.md#sinh-dữ-liệu-giả-lập).

```powershell
.\.venv\Scripts\python.exe -m src.pipeline
if ($LASTEXITCODE -ne 0) { throw 'Pipeline thất bại, xem quality_report.json' }
.\.venv\Scripts\python.exe -m src.reconcile
.\.venv\Scripts\python.exe -m src.run_checks
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Mở **Local URL** trong trình duyệt. Dashboard đọc `data/quality_report.json` và `data/processed/c01.sqlite3`. Dùng **Đặt lại bộ lọc** để xem toàn bộ ngày, danh mục và khu vực. Hai đầu ngày đều được tính. Bỏ hết lựa chọn danh mục hoặc khu vực cho tập rỗng. Các phần **Phân tích** và **Đối soát** dùng cùng bộ lọc. Bấm **Làm mới dữ liệu** sau khi chạy lại pipeline. Dừng Streamlit bằng `Ctrl+C`.

Đối chiếu mốc kiểm thử **16/16 ca bắt buộc**, **53/53 ca pytest** và **55/55 dòng đối soát** của bộ chính. `src.run_checks` in thư mục chứa `test_results.csv` và `summary.json`. Để tái tạo [báo cáo năm câu hỏi](analysis.md), dùng khối lệnh tại mục [Xem và tái lập phân tích nghiệp vụ](../README.md#xem-và-tái-lập-phân-tích-nghiệp-vụ).

## 3. Tự kiểm chứng O01 và các bộ mẫu

Chạy một bộ mẫu vào thư mục kết quả riêng. Sau mỗi lần thử, đổi `$case` theo bảng bên dưới và chạy lại khối lệnh.

```powershell
$case = 'a_o01_cung_thang'
$out = Join-Path ([IO.Path]::GetTempPath()) ("c01-$case-" + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m src.pipeline --input-dir "data/fixtures/$case" --output-dir $out
if ($LASTEXITCODE -ne 0) { throw 'Pipeline bộ mẫu thất bại' }
.\.venv\Scripts\python.exe -m src.reconcile --output-dir $out --group-by total --start-date 2026-01-01 --end-date 2026-01-31
```

Sau đó dùng cùng `$out` để mở đúng SQLite của bộ mẫu:

```powershell
$env:C01_OUTPUT_DIR = $out
.\.venv\Scripts\python.exe -m streamlit run app.py
# Sau khi dừng Streamlit bằng Ctrl+C
Remove-Item Env:C01_OUTPUT_DIR
```

| Bộ mẫu | Bộ lọc trên dashboard | Kết quả cần kiểm tra |
| --- | --- | --- |
| `a_o01_cung_thang` | 01–31/01/2026, giữ tất cả danh mục và khu vực | `SALE:L01` là 190.000 đồng, `RETURN:R01` là −95.000 đồng. Hai phía đối soát cùng có **95.000 đồng doanh thu**, **60.000 đồng giá vốn ròng**, **35.000 đồng lợi nhuận gộp** và **1 đơn**. |
| `o01_tra_khac_thang` | Lần lượt tháng 1 rồi tháng 2/2026 | Tháng 1 có 190.000 đồng doanh thu, 70.000 đồng lợi nhuận, 1 đơn. Tháng 2 có −95.000 đồng doanh thu, −35.000 đồng lợi nhuận, 0 đơn. Xem `RETURN:R01` ngày 05/02. Với CLI, dùng `--group-by month` và đổi ngày cuối thành `2026-02-28` để đọc cả hai tháng. |
| `ky_trong` | 01–31/03/2026 | Bốn KPI bằng 0, bảng sự kiện rỗng và có thông báo. Nếu dùng CLI, đổi hai mốc ngày trong lệnh sang tháng 3. |
| `thieu_cost` | 01–31/01/2026 | Có 95.000 đồng doanh thu và 1 đơn, cảnh báo **Thiếu dữ liệu giá vốn**. Giá vốn ròng và lợi nhuận để trống. Phần **Phân tích** ghi rõ chưa đủ dữ liệu để kết luận về lợi nhuận. |

## 4. Đọc trạng thái và truy vết

`quality_report.json` ghi số dòng đọc, giữ và cách ly, checksum, khóa ngoại và nguyên nhân lỗi. `SUCCESS` cho biết đầu ra mới đã sẵn sàng. `IN_PROGRESS` cho biết pipeline chưa hoàn tất. Nếu thấy `FAILED`, đọc lỗi trong JSON và chạy lại sau khi xử lý. SQLite của lần chạy trước có thể vẫn còn trong thư mục. Dashboard chỉ hiển thị dữ liệu khi trạng thái sẵn sàng.

Sau khi chạy bộ chính ở bước 2, tìm một dòng cách ly:

```powershell
Get-Content -LiteralPath data/rejected/rejected_rows.jsonl -Encoding UTF8 |
    ForEach-Object { $_ | ConvertFrom-Json } |
    Where-Object { $_.key -eq 'L_ERR_PRODUCT' } |
    ConvertTo-Json -Depth 6
```

Mục ghi nhận trỏ tới `data/raw/lines.csv` dòng **302**, sản phẩm `P99`, lý do `UNKNOWN_PRODUCT`. Số dòng nguồn tính cả tiêu đề. Với bản ghi đã giữ, dùng `data/clean/source_rows.csv` để tìm tệp và dòng gốc.

Bảng **Đối soát** ghi giá trị ứng dụng, giá trị SQL từ bảng sạch và chênh lệch ứng dụng trừ SQL. Với dữ liệu đủ, sai lệch `0` là **Khớp**. Khi hai phía cùng thiếu giá vốn, giá vốn và lợi nhuận để trống với trạng thái **Thiếu dữ liệu giá vốn**. Dòng **Không khớp** có thể truy theo mã đơn, dòng hàng hoặc lượt trả trong dashboard. CLI trả mã `0` khi không có sai lệch, `1` khi có sai lệch và `2` khi đầu ra chưa hợp lệ. Xem [ca TC14 có chủ ý làm lệch](traceability.md#us01us08) và [kết quả theo ca](../evidence/prompt11/test_results.csv).
