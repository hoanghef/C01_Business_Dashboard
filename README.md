# C01 — Xây dựng bảng điều khiển phân tích hoạt động kinh doanh

Dự án thực tập phân tích dữ liệu bán lẻ giả lập. Prompt 01 tạo khung dự án và màn hình Streamlit thông báo chưa có dữ liệu. Pipeline, KPI và các ca kiểm thử TC01–TC16 chưa được triển khai.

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
