# Quy tắc nghiệp vụ

## Cấp độ và thời điểm ghi nhận

- Một bản ghi `orders` đại diện một đơn. Một bản ghi `lines` đại diện một dòng hàng bán, nhận diện bằng `line_id` duy nhất. Một bản ghi `returns` đại diện một lượt trả của một dòng. Một dòng có thể có nhiều lượt trả, mỗi lượt có `return_id` riêng.
- Dòng bán từ đơn `COMPLETED` được ghi vào `orders.date`. Đơn `CANCELLED` bị loại khỏi các KPI, kể cả hoàn trả tham chiếu đến dòng của đơn hủy. Nhóm dự kiến đưa lượt trả của đơn hủy vào danh sách dòng lỗi để kiểm tra nguyên nhân.
- Lượt trả hợp lệ được ghi vào `returns.date` và kế thừa danh mục, khu vực từ giao dịch gốc. Kỳ có hoàn trả vẫn ghi nhận các khoản giảm nếu đơn mua nằm ngoài kỳ lọc.
- `unit_price` là giá bán cho một đơn vị. `discount_vnd` là tổng chiết khấu của cả dòng bán và được trừ một lần. `refund_vnd` là tổng tiền thực hoàn của một lượt trả và được trừ một lần. Quy ước đề xuất cho `cost` là giá vốn trên một đơn vị gốc, đo bằng VND/đơn vị.

## Công thức theo tập dữ liệu đã lọc

| Chỉ số | Công thức | Đơn vị và cách đọc |
| --- | --- | --- |
| Doanh thu thuần | `SUM(qty_bán × unit_price − discount_vnd) − SUM(refund_vnd)` | VND. Tập bán và tập trả dùng ngày sự kiện tương ứng, đã lọc theo cùng danh mục và khu vực. |
| Giá vốn ròng | `SUM(qty_bán × cost) − SUM(qty_trả × cost_gốc)` | VND. Hoàn giá vốn dùng số lượng thực trả và giá vốn đơn vị gốc. |
| Lợi nhuận gộp | `doanh thu thuần − giá vốn ròng` | VND. Nếu chi phí của bất kỳ sự kiện được chọn nào chưa biết, hiển thị **Thiếu dữ liệu giá vốn** cho phạm vi đó. |
| Số đơn hoàn thành | `COUNT(DISTINCT order_id)` trên các dòng **bán** hợp lệ của đơn `COMPLETED` trong bộ lọc | Đơn. Đơn có nhiều dòng cùng danh mục chỉ đếm một lần. Tính lại distinct khi đổi danh mục hoặc mức tổng hợp. |

Một đơn xuất hiện ở nhiều danh mục có thể được đếm một lần trong từng danh mục, nhưng tổng trên nhiều danh mục phải đếm lại trên hợp các dòng bán. Hoàn trả giữ nguyên số đơn của kỳ bán và tạo 0 đơn mới ở kỳ trả. Các KPI chính dùng số tuyệt đối. Nếu trình bày tỷ trọng doanh thu danh mục, mẫu số đề xuất là doanh thu thuần của toàn bộ danh mục đã chọn trong cùng bộ lọc thời gian và khu vực. Khi mẫu số không dương hoặc có danh mục âm do hoàn trả, dùng biểu đồ cột theo số tiền và ẩn tỷ trọng.

Nếu `cost` trống, giữ dòng bán hợp lệ cho doanh thu và số đơn, đánh dấu giá vốn chưa biết trên dòng bán và mọi lượt trả liên quan. Giá vốn ròng và lợi nhuận gộp của phạm vi có sự kiện đó để trống kèm cảnh báo. `cost = 0` là giá vốn bằng 0 khi dữ liệu ghi rõ. Với phạm vi không có sự kiện, các chỉ số bằng 0 và dashboard hiển thị thông báo kỳ trống.

## Tính tay O01 theo mẫu của đề

Đơn O01 `COMPLETED`, bán ngày 10/01/2026. Dòng `L01` bán 2 sản phẩm với giá 100.000 đồng/đơn vị, chiết khấu cả dòng 10.000 đồng và giá vốn 60.000 đồng/đơn vị. Lượt trả `R01` trả 1 đơn vị, hoàn 95.000 đồng và giảm giá vốn 60.000 đồng. Ngày trả ban đầu là 20/01/2026. Các ngày là dữ liệu minh họa do nhóm chọn.

| Tháng 1 | Doanh thu thuần | Giá vốn ròng | Lợi nhuận gộp | Số đơn hoàn thành |
| --- | ---: | ---: | ---: | ---: |
| Trước khi ghi nhận R01 | `2 × 100.000 − 10.000 = 190.000` | `2 × 60.000 = 120.000` | `190.000 − 120.000 = 70.000` | 1 |
| Sau khi ghi nhận R01 cùng tháng | `190.000 − 95.000 = 95.000` | `120.000 − 60.000 = 60.000` | `95.000 − 60.000 = 35.000` | 1 |

Nếu chỉ đổi ngày trả sang 05/02/2026, mỗi tháng ghi nhận phần sự kiện của tháng đó theo bảng dưới đây.

| Kỳ | Doanh thu thuần (VND) | Giá vốn ròng (VND) | Lợi nhuận gộp (VND) | Số đơn hoàn thành |
| --- | ---: | ---: | ---: | ---: |
| Tháng 1 chỉ có bán | 190.000 | 120.000 | 70.000 | 1 |
| Tháng 2 chỉ có trả | −95.000 | −60.000 | −35.000 | 0 |
| Gộp tháng 1 và tháng 2 | 95.000 | 60.000 | 35.000 | 1 |

Lợi nhuận tháng 2 là `−95.000 − (−60.000) = −35.000` đồng. TC05 và TC10 dùng **bộ O01 hai dòng riêng** trong [kế hoạch kiểm thử](test_plan.md).

## Quy ước cần thống nhất với người hướng dẫn

| Nội dung đề chưa quy định chi tiết | Đề xuất của nhóm |
| --- | --- |
| Ý nghĩa `cost`, phân bổ giảm giá và số tiền hoàn | Lưu giá vốn theo đơn vị gốc, chiết khấu theo dòng và tiền hoàn theo lượt. Dùng `refund_vnd` thực tế, kể cả khi một lượt hoàn khác mức chia đều theo số lượng. |
| Giới hạn và thứ tự kiểm tra hoàn trả | Chỉ nhận trả của dòng thuộc đơn hoàn thành, ngày trả từ ngày bán trở đi, tổng số lượng trả không vượt số lượng bán và tổng tiền hoàn không vượt doanh thu gốc của dòng. Xét theo ngày trả rồi `return_id`. Cách ly lượt vượt giới hạn, giữ các lượt hợp lệ trước đó. |
| Trạng thái và trường tùy chọn | Tập trạng thái ban đầu gồm `COMPLETED` và `CANCELLED`. Cho phép bỏ trống `customer_id` giả lập và `cost`. Giữ dòng thiếu `cost` để tính doanh thu và số đơn, đồng thời cảnh báo và ẩn lợi nhuận trong phạm vi bị ảnh hưởng. |
| Phân loại và phạm vi kỳ | Khu vực lấy từ đơn gốc, danh mục lấy từ danh mục sản phẩm cố định của bộ dữ liệu. Dùng ngày ISO và nhóm tháng theo lịch. Thời gian dùng bộ lọc ngày sự kiện. |
| Đếm đơn, kỳ trống và cách trình bày số âm | Đếm theo dòng bán đã lọc. Kỳ chỉ có trả có 0 đơn, vẫn hiển thị tiền âm. Kỳ không có sự kiện có số 0 và thông báo. Tỷ trọng danh mục chỉ hiển thị khi có mẫu số dương và các phần đều không âm. |
| Dòng trùng và đối soát | Cách ly toàn bộ bản ghi dùng chung khóa bị lặp và các bản ghi mất tham chiếu theo dây chuyền. Đối soát số tiền nguyên VND theo mức sai lệch cho phép bằng 0. |
