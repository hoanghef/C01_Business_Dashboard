# Từ điển dữ liệu

Mỗi bảng dưới đây giữ các trường tối thiểu theo đề. Kiểu, miền giá trị và chính sách trống là lựa chọn thiết kế cho SQLite, áp dụng cho **bảng sạch**. Dữ liệu thô có thể vi phạm quy tắc để phục vụ kiểm thử. `PK` là khóa chính, `FK` là khóa ngoại. Dấu `—` ở cột khóa hoặc đơn vị nghĩa là trường không giữ vai trò khóa hoặc không có đơn vị đo.

Ngày lưu bằng `TEXT` theo `YYYY-MM-DD` và phải là ngày lịch hợp lệ. Tiền lưu bằng `INTEGER` theo đồng Việt Nam, số lượng lưu bằng `INTEGER` theo đơn vị sản phẩm. Mã lưu bằng `TEXT`, giữ số 0 đầu và loại khoảng trắng ở hai đầu trước khi kiểm tra rỗng, duy nhất hoặc tham chiếu. Trường tùy chọn bị bỏ trống được biểu diễn bằng `NULL` sau chuẩn hóa.

## `orders` — Một bản ghi cho mỗi đơn hàng

| Trường | Kiểu | Đơn vị | Khóa | Cho trống | Điều kiện hợp lệ và ví dụ |
| --- | --- | --- | --- | --- | --- |
| `order_id` | `TEXT` | — | PK | Không | Mã duy nhất, khác chuỗi rỗng. Ví dụ `O01`. |
| `date` | `TEXT` | Ngày | FK → `calendar.date` | Không | Ngày bán hợp lệ và có trong lịch. Ví dụ `2026-01-10`. |
| `region` | `TEXT` | — | — | Không | Thuộc danh mục vùng giả lập thống nhất. Ví dụ `Miền Bắc`, `Miền Trung`, `Miền Nam`. |
| `status` | `TEXT` | — | — | Không | `COMPLETED` hoặc `CANCELLED` theo miền đề xuất. |
| `customer_id` | `TEXT` | — | — | Có | Mã khách giả lập nếu được cung cấp. Ví dụ `C001`. Có thể lặp giữa các đơn. Mô hình này chưa có bảng khách hàng. |

## `lines` — Một bản ghi cho mỗi dòng hàng bán

| Trường | Kiểu | Đơn vị | Khóa | Cho trống | Điều kiện hợp lệ và ví dụ |
| --- | --- | --- | --- | --- | --- |
| `line_id` | `TEXT` | — | PK | Không | Mã duy nhất. Ví dụ `L01`. |
| `order_id` | `TEXT` | — | FK → `orders.order_id` | Không | Phải tham chiếu đến một đơn hợp lệ. Ví dụ `O01`. |
| `product_id` | `TEXT` | — | FK → `products.product_id` | Không | Phải tham chiếu đến một sản phẩm hợp lệ. Ví dụ `P01`. |
| `qty` | `INTEGER` | Đơn vị sản phẩm | — | Không | Số nguyên dương. Ví dụ `2`. |
| `unit_price` | `INTEGER` | VND/đơn vị | — | Không | Giá bán đơn vị trước chiết khấu, từ 0 trở lên. Ví dụ `100000`. |
| `cost` | `INTEGER` | VND/đơn vị | — | Có | Giá vốn đơn vị gốc từ 0 trở lên nếu biết. Ví dụ `60000`. `NULL` biểu thị chưa biết. |
| `discount_vnd` | `INTEGER` | VND/dòng bán | — | Không | Tổng chiết khấu dòng, từ 0 đến `qty × unit_price`. Dùng `0` khi không có chiết khấu. Ví dụ `10000`. |

## `products` — Một bản ghi cho mỗi sản phẩm

| Trường | Kiểu | Đơn vị | Khóa | Cho trống | Điều kiện hợp lệ và ví dụ |
| --- | --- | --- | --- | --- | --- |
| `product_id` | `TEXT` | — | PK | Không | Mã duy nhất. Ví dụ `P01`. |
| `category` | `TEXT` | — | — | Không | Tên thuộc danh mục sản phẩm giả lập, thống nhất chính tả. Ví dụ `Điện gia dụng`. |

## `returns` — Một bản ghi cho mỗi lượt trả của một dòng hàng

| Trường | Kiểu | Đơn vị | Khóa | Cho trống | Điều kiện hợp lệ và ví dụ |
| --- | --- | --- | --- | --- | --- |
| `return_id` | `TEXT` | — | PK | Không | Mã duy nhất cho từng lượt trả. Ví dụ `R01`. |
| `line_id` | `TEXT` | — | FK → `lines.line_id` | Không | Phải tham chiếu đến dòng hợp lệ thuộc đơn `COMPLETED`. Một `line_id` có thể lặp trong `returns`. Ví dụ `L01`. |
| `date` | `TEXT` | Ngày | FK → `calendar.date` | Không | Ngày ghi nhận hoàn trả, từ ngày bán trở đi và có trong lịch. Ví dụ `2026-02-05`. |
| `qty` | `INTEGER` | Đơn vị sản phẩm | — | Không | Số nguyên dương. Cộng dồn các lượt hợp lệ của dòng không vượt `lines.qty`. Ví dụ `1`. |
| `refund_vnd` | `INTEGER` | VND/lượt trả | — | Không | Số tiền thực hoàn từ 0 trở lên. Cộng dồn các lượt hợp lệ của dòng không vượt doanh thu gốc sau chiết khấu. Ví dụ `95000`. |

## `calendar` — Một bản ghi cho mỗi ngày

| Trường | Kiểu | Đơn vị | Khóa | Cho trống | Điều kiện hợp lệ và ví dụ |
| --- | --- | --- | --- | --- | --- |
| `date` | `TEXT` | Ngày | PK | Không | Ngày hợp lệ, duy nhất. Lịch liên tục trong kỳ mô phỏng, bao phủ ngày bán, ngày trả và ngày trống cần trình bày. Ví dụ `2026-03-01`. |

Kỳ tháng `YYYY-MM` được suy ra từ `calendar.date`. Quy tắc liên bảng, thứ tự xử lý lượt trả và cách tính khi `cost` trống được mô tả trong [quy tắc nghiệp vụ](business_rules.md).
