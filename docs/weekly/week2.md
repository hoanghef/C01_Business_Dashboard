# Báo cáo tuần 2 — Kiểm tra dữ liệu và doanh thu thuần

## Mục tiêu

Xác nhận luồng US01–US04 từ CSV giả lập qua kiểm tra lược đồ, cách ly dòng lỗi và nạp SQLite đến tổng doanh thu thuần. Dùng các bộ mẫu độc lập để tái lập TC01–TC08.

## Công việc và kết quả đã xác nhận

- Đã chạy pipeline với bộ chính `c01-synthetic-v1`, seed `42`, và 10 bộ mẫu vào các thư mục tạm. SHA-256 của 69 tệp nguồn và bộ mẫu không đổi. Bộ chính có 100 đơn trong tháng 1–3/2026, 10 sản phẩm, 3 khu vực và 300 dòng hàng sạch, vượt mức tối thiểu 200.
- Đã đối chiếu số dòng CSV đầu vào, số dòng sạch, số cách ly và số dòng SQLite. `PRAGMA foreign_key_check` trả danh sách rỗng. SQLite có 270 sự kiện bán và 22 sự kiện trả. Tổng doanh thu thuần ba tháng là **444.721.500 đồng**.
- TC01–TC08 đều `PASS` trên mã `b38fe013d3e2ddc76a1cc6e3e52153ede3c68980`. TC02 trả mã 2, nêu rõ `orders.csv` thiếu `order_id` và chỉ xuất báo cáo lỗi. TC03 cách ly cả hai dòng `L12` trùng khóa. TC04 cách ly dòng `L12` tham chiếu `P99`. Toàn bộ pytest có **21 ca đạt**. Kết quả từng ca và tên kiểm tra nằm trong [test_results.csv](../../evidence/test_results.csv).
- Truy vấn SQLite xác nhận mẫu O01 trả cùng kỳ có doanh thu thuần **95.000 đồng**. Với mẫu trả khác tháng, doanh thu tháng 1 là **190.000 đồng**, tháng 2 là **−95.000 đồng**. Kết quả truy vấn, mã lỗi và số dòng nguồn nằm trong [week2_run.json](../../evidence/week2_run.json).

| Bảng | Đọc | Giữ | Cách ly |
| --- | ---: | ---: | ---: |
| `orders` | 100 | 100 | 0 |
| `lines` | 302 | 300 | 2 |
| `products` | 10 | 10 | 0 |
| `returns` | 23 | 22 | 1 |
| `calendar` | 90 | 90 | 0 |

## Việc còn thiếu và kế hoạch tuần 3

KPI giá vốn ròng, lợi nhuận gộp, số đơn hoàn thành, dashboard và đối soát độc lập thuộc US05–US08. TC09–TC16 vẫn ở `NOT_RUN`. Tuần 3 dự kiến hoàn thiện KPI và kiểm tra quy tắc thiếu giá vốn, xây bộ lọc dashboard, đối soát bằng SQL rồi tích hợp báo cáo nghiệp vụ. Các quy ước đang đề xuất vẫn cần trao đổi với người hướng dẫn theo [quy tắc nghiệp vụ](../business_rules.md).

- Đóng góp của từng thành viên — nhóm bổ sung.
- Phản hồi của người hướng dẫn — nhóm bổ sung khi có.

## Demo từ thư mục gốc trong PowerShell

**1. Chạy bộ A và truy vấn O01.** Kết quả cần đọc là `95000`, bằng tiền bán `190000` trừ tiền hoàn `95000` trong tháng 1.

```powershell
$demo = Join-Path ([IO.Path]::GetTempPath()) ("c01-week2-" + [guid]::NewGuid())
$o01 = Join-Path $demo 'o01'
.\.venv\Scripts\python.exe -m src.pipeline --input-dir data/fixtures/a_o01_cung_thang --output-dir $o01
if ($LASTEXITCODE -ne 0) { throw 'Pipeline O01 thất bại' }

@'
from contextlib import closing
from pathlib import Path
import sqlite3
import sys

db = Path(sys.argv[1]).resolve() / "processed" / "c01.sqlite3"
params = {"order_id": "O01", "start": "2026-01-01", "end": "2026-01-31"}
with closing(sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True)) as connection:
    rows = connection.execute("""
        SELECT event_id, event_date, revenue_vnd
        FROM fact_events
        WHERE order_id = :order_id AND event_date BETWEEN :start AND :end
        ORDER BY event_date, event_id
    """, params).fetchall()
    for row in rows:
        print(row)
    print("Doanh thu thuan (VND):", sum(row[2] for row in rows))
'@ | .\.venv\Scripts\python.exe -X utf8 - $o01
```

**2. Truy vết dòng bị cách ly ở bộ chính.** Kết quả cho `L_ERR_PRODUCT` chỉ tới `lines.csv`, dòng nguồn **302**, với mã `UNKNOWN_PRODUCT` và giá trị `P99`. Số dòng nguồn tính cả tiêu đề.

```powershell
$main = Join-Path $demo 'main'
.\.venv\Scripts\python.exe -m src.pipeline --input-dir data/raw --output-dir $main
if ($LASTEXITCODE -ne 0) { throw 'Pipeline bo chinh that bai' }

Get-Content -LiteralPath (Join-Path $main 'rejected/rejected_rows.jsonl') -Encoding UTF8 |
    ForEach-Object { $_ | ConvertFrom-Json } |
    Where-Object { $_.key -eq 'L_ERR_PRODUCT' } |
    ConvertTo-Json -Depth 6
```

Chạy lại toàn bộ kiểm tra bằng `.\.venv\Scripts\python.exe -m pytest -q`. Để chạy riêng một ca, sao chép lệnh pytest tương ứng trong bảng kết quả.
