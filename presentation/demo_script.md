# Kịch bản demo C01

Chuẩn bị trước buổi bảo vệ. Chạy các lệnh từ gốc dự án sau khi tạo môi trường theo [hướng dẫn người nhận](../docs/user_guide.md). Dùng ba cửa sổ PowerShell để giữ mỗi phiên Streamlit hoạt động.

```powershell
# Cửa sổ 1
$demo = Join-Path $env:TEMP 'c01-demo-defense'
$main = Join-Path $demo 'main'
$o01 = Join-Path $demo 'o01'
$later = Join-Path $demo 'o01-return'
.\.venv\Scripts\python.exe -m src.pipeline --input-dir data/raw --output-dir $main
.\.venv\Scripts\python.exe -m src.pipeline --input-dir data/fixtures/a_o01_cung_thang --output-dir $o01
.\.venv\Scripts\python.exe -m src.pipeline --input-dir data/fixtures/o01_tra_khac_thang --output-dir $later
$env:C01_OUTPUT_DIR = $main
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501
```

```powershell
# Cửa sổ 2
$env:C01_OUTPUT_DIR = Join-Path $env:TEMP 'c01-demo-defense/o01'
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8502
```

```powershell
# Cửa sổ 3
$env:C01_OUTPUT_DIR = Join-Path $env:TEMP 'c01-demo-defense/o01-return'
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8503
```

| Bước | Thời lượng | Thao tác và kết quả cần đọc |
| --- | --- | --- |
| 1. Bộ chính | 0:55 | Mở `localhost:8501`, bấm **Đặt lại bộ lọc**. Doanh thu toàn kỳ là 444.721.500 đồng. Đặt 01/02/2026–28/02/2026, chỉ giữ **Đồ bếp** và **Miền Trung**. KPI còn 23.799.750 đồng doanh thu, 14.786.050 đồng giá vốn ròng, 9.013.700 đồng lợi nhuận và 9 đơn. Cuộn đến bảng chi tiết và chỉ vào `SALE:L068` của `O023` ngày 03/02. Bộ lọc giữ 12 sự kiện bán từ 9 đơn. |
| 2. O01 cùng tháng | 0:45 | Mở `localhost:8502`, đặt 01/01/2026–31/01/2026 hoặc giữ toàn lịch của mẫu vì hai sự kiện đều ở tháng 1. Đọc 95.000 đồng doanh thu, 60.000 đồng giá vốn ròng, 35.000 đồng lợi nhuận, 1 đơn. Chỉ `SALE:L01` và `RETURN:R01` trong bảng sự kiện. Tiền bán sau chiết khấu là 190.000 đồng, tiền hoàn là 95.000 đồng. |
| 3. O01 trả tháng sau | 0:35 | Mở `localhost:8503`, đặt 01/02/2026–28/02/2026. Chỉ có `RETURN:R01`, doanh thu −95.000 đồng, giá vốn −60.000 đồng, lợi nhuận −35.000 đồng, 0 đơn. Đổi về tháng 1 để chỉ ra 190.000 đồng doanh thu và 1 đơn được ghi ở kỳ bán. |
| 4. Đối soát và TC14 | 0:45 | Trở về `localhost:8502`, mở **Đối soát** và xem dòng doanh thu. Kết quả gốc 95.000 đồng ở cả hai cột, sai lệch 0, **Khớp**. Mở mục `TC14` trong [minh chứng đã lưu](../evidence/prompt11/summary.json), chỉ hai lần so sánh `altered` và `rerun`. Bản sao ứng dụng 96.000 đồng trừ SQL 95.000 đồng bằng **+1.000 đồng**, báo **Không khớp**. Ca TC14 đạt vì phát hiện đúng sai lệch. |

Chạy lại đối soát cho O01 và kiểm thử TC14 từ một cửa sổ PowerShell khác.

```powershell
$o01 = Join-Path $env:TEMP 'c01-demo-defense/o01'
.\.venv\Scripts\python.exe -m src.reconcile --output-dir $o01 --group-by total
.\.venv\Scripts\python.exe -m pytest -q tests/test_reconcile.py::test_tc14_copied_kpi_detects_plus_1000_and_original_matches
```

Xem [minh chứng chạy demo](../evidence/screenshots/README.md) để đối chiếu bộ lọc, phiên bản và kết quả. Dừng mỗi phiên Streamlit bằng Ctrl+C.
