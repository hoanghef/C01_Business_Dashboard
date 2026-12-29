# Môi trường phát triển C01

Môi trường được kiểm tra trong Prompt 01 ngày 29/12/2026.

| Thành phần | Phiên bản đã xác minh |
| --- | --- |
| Hệ điều hành | Microsoft Windows x64, phiên bản 26H2, build 26300.10251 |
| Python | 3.13.17 (AMD64) |
| SQLite qua `sqlite3` | 3.50.4 |
| Git | 2.49.0.windows.1 |
| pandas | 3.1.2 |
| Streamlit | 1.69.0 |
| Plotly | 7.3.0 |
| pytest | 9.2.0 |

Interpreter dự án là `D:\StudioProjects\C01_Business_Dashboard\.venv\Scripts\python.exe`. Tệp `.venv\pyvenv.cfg` trỏ về bản Python gốc dưới đây. Môi trường ảo hiện tại phụ thuộc vào bản Python gốc ở vị trí này. Khi đổi máy hoặc di chuyển bản Python gốc, hãy tạo lại `.venv` bằng Python 3.13 tại vị trí mới.

## Tạo lại môi trường trong PowerShell

Chạy từ thư mục gốc dự án. Dùng các lệnh tạo môi trường khi thư mục `.venv` chưa tồn tại.

```powershell
$basePython = 'C:\Users\Admin\Documents\Codex\2026-12-28\h-ng-d-n-t-i\work\c01-tools\python313\tools\python.exe'
& $basePython --version
& $basePython -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import sys, sqlite3, pandas, streamlit, plotly, pytest; print(sys.executable); print(sqlite3.sqlite_version)"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

`requirements.txt` khai báo các gói trực tiếp. `requirements-lock.txt` được tạo bằng `pip freeze` từ môi trường Windows x64 và Python 3.13.17 sau khi cài đặt và kiểm tra thành công. Tệp khóa ghi phiên bản của các gói trực tiếp và các phụ thuộc mà pip đã cài.
