# C01 — Xây dựng bảng điều khiển phân tích hoạt động kinh doanh

Dự án thực tập phân tích dữ liệu bán lẻ giả lập. Prompt 01 tạo khung dự án và màn hình Streamlit thông báo chưa có dữ liệu. Pipeline, KPI và các ca kiểm thử TC01–TC16 chưa được triển khai.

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

Cùng seed, phiên bản công cụ và môi trường Python đã ghi trong dự án cho nội dung CSV giống nhau. Trong `manifest.json`, `base_rows` đếm các bản ghi cơ sở trước khi chèn lỗi, `injected_error_rows` đếm bản ghi lỗi thêm vào, `csv_rows` đếm bản ghi thực tế sau tiêu đề và `sha256` dùng để kiểm tra nội dung tệp. `injected_errors` chỉ ra mã bản ghi và số dòng CSV, với dòng tiêu đề là dòng 1. Số dòng sạch sẽ được xác nhận ở chặng làm sạch.

Dữ liệu và mã khách đều là giả lập. Công cụ dùng giá vốn đơn vị và giới hạn hoàn trả lũy kế theo [quy ước đề xuất](docs/business_rules.md) đang chờ người hướng dẫn xác nhận. Lỗi thiếu cột nằm trong bộ mẫu riêng để có thể thử trường hợp dừng nhập độc lập. [Kế hoạch kiểm thử](docs/test_plan.md) chỉ rõ thư mục của từng bộ mẫu. TC01–TC16 vẫn ở trạng thái `NOT_RUN`.

## Tài liệu phân tích và thiết kế

- [Yêu cầu, tiêu chí chấp nhận và kế hoạch 20 ngày](docs/requirements.md)
- [Quy tắc nghiệp vụ và phép tính mẫu O01](docs/business_rules.md)
- [Từ điển dữ liệu](docs/data_dictionary.md)
- [Thiết kế mô hình, luồng xử lý và đối soát](docs/design.md)
- [Kế hoạch kiểm thử và minh chứng](docs/test_plan.md)

## Cài đặt và chạy trên Windows

Mở PowerShell ở thư mục gốc dự án. Dùng Python 3.13 để tạo môi trường lần đầu. Nếu Python đã được thêm vào `PATH`, xác nhận `python --version` trả về `3.13.x` trước khi chạy. Nếu dùng đường dẫn tuyệt đối, xem [hướng dẫn môi trường](docs/environment.md).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Mở địa chỉ **Local URL** mà Streamlit in ra, thường là `http://localhost:8501`. Dùng `Ctrl+C` để dừng ứng dụng. Khi chủ động cài theo danh sách thư viện trực tiếp, dùng `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.

## Chọn interpreter trong VS Code

Mở thư mục dự án và dùng extension **Python** của Microsoft. Bấm `Ctrl+Shift+P`, chọn **Python: Select Interpreter** rồi chọn `.venv\Scripts\python.exe` trong dự án. Nếu chưa thấy, dùng **Enter interpreter path** và chọn `D:\StudioProjects\C01_Business_Dashboard\.venv\Scripts\python.exe`. Có thể xác nhận trong terminal PowerShell bằng `.\.venv\Scripts\python.exe -c "import sys; print(sys.executable)"`.
