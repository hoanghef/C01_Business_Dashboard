# Thiết kế mô hình, xử lý và đối soát

## Mô hình quan hệ

SQLite lưu năm bảng sạch. Hai quan hệ từ lịch ngày có vai trò khác nhau. Đơn dùng ngày bán, lượt trả dùng ngày hoàn trả. Khóa chính và khóa ngoại trong sơ đồ tương ứng với [từ điển dữ liệu](data_dictionary.md).

```mermaid
erDiagram
    CALENDAR ||--o{ ORDERS : "ngày bán"
    CALENDAR ||--o{ RETURNS : "ngày trả"
    ORDERS ||--o{ LINES : "gồm"
    PRODUCTS ||--o{ LINES : "xuất hiện trong"
    LINES ||--o{ RETURNS : "có lượt trả"

    ORDERS {
        text order_id PK
        text date FK
        text region
        text status
        text customer_id
    }
    LINES {
        text line_id PK
        text order_id FK
        text product_id FK
        integer qty
        integer unit_price
        integer cost
        integer discount_vnd
    }
    PRODUCTS {
        text product_id PK
        text category
    }
    RETURNS {
        text return_id PK
        text line_id FK
        text date FK
        integer qty
        integer refund_vnd
    }
    CALENDAR {
        text date PK
    }
```

## Luồng xử lý dự kiến

```mermaid
flowchart TD
    raw["Dữ liệu giả lập gốc và fixture độc lập"] --> intake["Tiếp nhận và kiểm tra lược đồ"]
    intake -->|Thiếu trường bắt buộc| stop["Báo lỗi và dừng tổng hợp"]
    intake -->|Cấu trúc hợp lệ| validate["Chuẩn hóa, kiểm tra khóa, kiểu và tham chiếu"]
    validate --> rejected["Dòng bị cách ly và lý do"]
    validate --> clean["Bảng sạch và báo cáo đầu vào"]
    clean --> sales["Sự kiện bán theo line_id và ngày bán"]
    clean --> returns["Sự kiện trả theo return_id và ngày trả"]
    sales --> events["Ghép dọc các sự kiện"]
    returns --> events
    events --> metrics["Lọc và tổng hợp KPI bằng Python"]
    metrics --> dashboard["Dashboard và bảng chi tiết"]
    clean --> sql["Truy vấn SQL độc lập từ bảng sạch"]
    sql --> compare["Đối soát tổng hợp và chi tiết"]
    metrics --> compare
    dashboard --> report["Báo cáo nghiệp vụ và minh chứng"]
    compare --> report
```

Lưu nguồn bất biến ở `data/raw/` và dữ liệu kiểm thử độc lập ở `data/fixtures/`. Báo cáo đầu vào ghi phiên bản dữ liệu, số dòng đọc, sạch và bị loại theo bảng. Dữ liệu cách ly ở `data/rejected/` giữ định danh nguồn và lý do, kể cả khi một dòng mất tham chiếu do bản ghi cha bị loại. Lưu bảng sạch để có thể kiểm tra ở `data/clean/`. Dự kiến nạp bảng sạch vào SQLite và lưu sản phẩm xử lý ở `data/processed/`. Khi thiếu cột bắt buộc, báo lỗi trước khi xuất kết quả cho lần chạy đó.

## Hai loại sự kiện trước khi tổng hợp

| Nhánh | Định danh và ngày sự kiện | Số tiền đóng góp | Dữ liệu dùng để lọc và đếm |
| --- | --- | --- | --- |
| Bán | Một bản ghi mỗi `line_id`, dùng `orders.date` | Doanh thu `qty × unit_price − discount_vnd`, giá vốn `qty × cost` | Danh mục từ `products`, khu vực từ `orders`, giữ `order_id` để đếm. Chỉ lấy đơn `COMPLETED`. |
| Trả | Một bản ghi mỗi `return_id`, dùng `returns.date` | Doanh thu `−refund_vnd`, giá vốn `−qty_trả × cost_gốc` | Tra dòng gốc, đơn gốc và sản phẩm để lấy danh mục, khu vực và dấu vết. Bản ghi trả không đóng góp vào số đơn. |

Ghép dọc hai tập bán và trả theo các cột chung, tương đương `UNION ALL` nếu làm bằng SQL. Giữ thêm loại sự kiện, khóa gốc và cờ thiếu giá vốn để truy vết. Mỗi sự kiện chỉ mang khoản tiền của chính nó. Khi một dòng bán có hai lượt trả, ghép ngang `lines` với `returns` cho hai bản ghi chứa cùng doanh thu bán. Cộng cột doanh thu bán trên hai bản ghi sẽ cộng doanh thu gốc hai lần. Ví dụ dòng bán 190.000 đồng có hai lượt hoàn 95.000 đồng. Cách ghép ngang rồi cộng cho `2 × 190.000 − 2 × 95.000 = 190.000` đồng, trong khi cách tính theo sự kiện cho `190.000 − 2 × 95.000 = 0` đồng trên toàn kỳ.

## Bộ lọc dashboard

Áp dụng đồng thời khoảng ngày, danh mục và khu vực lên cùng tập sự kiện, sau đó dùng kết quả cho thẻ KPI, xu hướng tháng, biểu đồ danh mục, biểu đồ khu vực và bảng chi tiết. Bán và trả lọc theo ngày của từng sự kiện. Phạm vi lọc ngày được tính gồm cả ngày đầu và ngày cuối. Với lựa chọn tháng, dùng tháng lịch. Sau khi lọc sự kiện, ghép kết quả tổng hợp với `calendar` để bổ sung các tháng trống trong phạm vi.

Đếm lại số đơn duy nhất từ các dòng bán ở mỗi mức tổng hợp. Một kỳ chỉ có trả vẫn hiển thị số tiền và 0 đơn. Một kỳ không có sự kiện hiển thị 0 và thông báo. Với kỳ có sự kiện thiếu giá vốn, giữ cảnh báo ở mức tổng hợp bị ảnh hưởng và để trống giá vốn ròng, lợi nhuận gộp. Dùng cột theo số tiền cho cơ cấu khi có giá trị âm. Xem [quy tắc nghiệp vụ](business_rules.md) để biết mẫu số của tỷ trọng và phép tính O01.

## Đối soát SQL độc lập

1. Truy vấn trực tiếp `orders`, `lines`, `products`, `returns` và `calendar` sạch. Dùng hai truy vấn con độc lập để tính tiền bán và tiền trả, áp dụng cùng tham số lọc sau khi chọn đúng ngày sự kiện. Truy vấn hoàn trả tra giá vốn từ dòng gốc. Đếm `DISTINCT order_id` bằng truy vấn chỉ trên tập bán. Đếm số sự kiện thiếu `cost` để áp dụng cùng quy tắc công bố lợi nhuận.
2. Tính đối chiếu theo kỳ, danh mục, khu vực, các tổ hợp cần kiểm tra và tổng chung bằng cách dùng cùng tham số như dashboard. Các truy vấn SQL không đọc tập sự kiện do Python tạo hoặc số đã tổng hợp trên dashboard. Tổng doanh thu theo danh mục có thể cộng để đối chiếu tổng chung. Số đơn theo danh mục phải đếm lại từ giao dịch gốc khi tính tổng.
3. Ghi KPI, bộ lọc, kết quả ứng dụng, giá trị SQL, sai lệch `ứng dụng − SQL`, trạng thái và các khóa dòng bán hoặc lượt trả để kiểm tra chi tiết. Với VND nguyên và số đơn, sai lệch bằng 0 báo **Khớp**, khác 0 báo **Không khớp**. Giá vốn hoặc lợi nhuận bị ẩn do thiếu chi phí được ghi **Thiếu dữ liệu giá vốn** và đối chiếu cờ thiếu trên hai nhánh xử lý. Trong TC14, báo **Không khớp** là kết quả mong đợi của bảng đối soát khi cố ý làm lệch dữ liệu so sánh.
