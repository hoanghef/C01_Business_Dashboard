# Kế hoạch kiểm thử C01

TC01–TC16 giữ mã, tình huống và kết quả mong đợi của mục 9 trong đề. Prompt 11 chạy lại cả 16 ca trên cùng phiên bản mã và lưu kết quả riêng. Những lần chạy theo chặng được giữ bên dưới để tra cứu lịch sử.

## Bộ dữ liệu dùng lại

Mỗi ca nạp lại bộ dữ liệu sạch ban đầu hoặc bản sao dữ liệu nguồn dành riêng cho ca đó. Bổ sung lịch ngày bao phủ tháng 1–3/2026, khóa sản phẩm hợp lệ và `customer_id` giả lập nếu cần. Chỉ thêm dữ liệu khác khi ca nêu rõ. Tiền trong các bảng tính bằng VND.

| Bộ | Dữ liệu và kết quả tính tay |
| --- | --- |
| **A — O01 một dòng, tính tiền** | O01 `COMPLETED`, ngày `2026-01-10`, `Miền Bắc`. `L01` thuộc sản phẩm `P01`, danh mục `Điện gia dụng`, số lượng 2, giá bán 100.000, giá vốn đơn vị 60.000, chiết khấu cả dòng 10.000. `R01` trả 1 đơn vị ngày `2026-01-20`, hoàn 95.000. Sau trả cùng kỳ, doanh thu 95.000, giá vốn ròng 60.000, lãi 35.000 và 1 đơn. |
| **B — O01 hai dòng, kiểm tra cấp độ và đếm đơn** | Bộ độc lập, chỉ có một đơn O01 `COMPLETED` ngày `2026-01-10`, `Miền Bắc`, không có lượt trả. `L11`: `P01` thuộc `Điện gia dụng`, số lượng 1, giá bán 70.000, giá vốn 40.000, chiết khấu 0. `L12`: `P02` thuộc `Đồ bếp`, số lượng 1, giá bán 50.000, giá vốn 30.000, chiết khấu 0. Tổng 2 dòng, 1 đơn, doanh thu 120.000. |
| **C — Một dòng trả hai lượt** | Bản sao bộ A, thêm `R02` cho `L01`, trả 1 đơn vị ngày `2026-02-05`, hoàn 95.000. Hai lượt trả dùng đủ 2 đơn vị đã bán. Doanh thu gốc 190.000 xuất hiện một lần. Tổng qua hai tháng có doanh thu thuần, giá vốn ròng và lợi nhuận đều bằng 0, số đơn bằng 1. |

Các thư mục dưới `data/fixtures/` chứa bộ CSV độc lập và `expected.json` với kết quả mong đợi. Kỳ dạng `YYYY-MM/YYYY-MM` bao gồm cả hai tháng đầu và cuối.

| Thư mục | Bộ hoặc ca liên quan |
| --- | --- |
| `a_o01_cung_thang` | Bộ A, TC01, TC07, TC09 |
| `b_o01_hai_dong` | Bộ B, TC05, TC10, TC13 |
| `c_o01_tra_hai_luot` | Bộ C, TC06, BS03 |
| `o01_tra_khac_thang` | Biến thể bộ A, TC11, BS01, BS02 |
| `don_huy` | TC08 |
| `thieu_order_id` | Biến thể bộ A, TC02 |
| `trung_line_id` | Biến thể bộ B, TC03 |
| `san_pham_khong_ton_tai` | Biến thể bộ B, TC04 |
| `thieu_cost` | Biến thể bộ A, TC16 |
| `ky_trong` | Bộ A với phạm vi kiểm tra tháng 3, TC12 |

## Ca bắt buộc

| Mã | Yêu cầu | Tình huống theo đề | Dữ liệu đầu vào và thao tác | Kết quả mong đợi | Minh chứng cần thu | Trạng thái |
| --- | --- | --- | --- | --- | --- | --- |
| TC01 | US01 | Tệp đủ cột | Nạp bộ A với đủ trường của năm bảng, chạy bước tiếp nhận. | Đọc được. Báo cáo thể hiện đã kiểm tra lược đồ và khóa. | Danh sách cột, số dòng đã đọc và báo cáo tiếp nhận. | `PASS` |
| TC02 | US01 | Thiếu `order_id` | Xóa cột `order_id` khỏi tệp `orders` của bộ A, chạy từ bước tiếp nhận. | Báo lỗi, không tổng hợp. | Thông báo nêu rõ cột thiếu và nhật ký dừng trước tổng hợp. | `PASS` |
| TC03 | US02 | `line_id` lặp | Thêm một bản sao `L12` trong bộ B rồi chạy kiểm tra dữ liệu. | Cách ly/khử trùng có ghi nhận. Theo lựa chọn hiện tại, cách ly cả hai bản ghi `L12` và ghi lý do. | Trích dòng bị cách ly, lý do và số lần xuất hiện của khóa trong bảng sạch. | `PASS` |
| TC04 | US02 | Sản phẩm không tồn tại | Đổi `product_id` của `L12` trong bộ B thành `P99` chưa có trong `products` rồi kiểm tra. | Cách ly. | Bảng dòng lỗi có `L12`, `P99` và lý do thiếu tham chiếu. | `PASS` |
| TC05 | US03 | O01 hai dòng | Nạp bộ B riêng. Truy vấn quan hệ đơn–dòng theo `order_id = O01`. | Hai dòng hàng, một đơn. | Danh sách `L11`, `L12`, số dòng và số `order_id` duy nhất. | `PASS` |
| TC06 | US03 | Join `returns` nhiều dòng | Nạp bộ C. Xem các bản ghi theo `line_id = L01` trước tổng hợp. | Không nhân đôi doanh thu gốc. Có một sự kiện bán 190.000 và hai sự kiện trả 95.000 mỗi lượt. | Chi tiết ba sự kiện và tổng doanh thu bán gốc. | `PASS` |
| TC07 | US04 | Ví dụ O01 sau trả | Nạp bộ A, tổng hợp doanh thu thuần tháng 1 sau khi có `R01`. | 95.000 đồng. | Chi tiết thu 190.000, hoàn 95.000 và kết quả tháng. | `PASS` |
| TC08 | US04 | Đơn hủy | Dùng một đơn `CANCELLED` có dòng bán hợp lệ `qty = 1`, `unit_price = 50.000`, `discount_vnd = 0`. Tổng hợp kỳ của đơn. | Không tính doanh thu. | Dòng đơn hủy trong bảng sạch, truy vết tập bán và tổng doanh thu bằng 0. | `PASS` |
| TC09 | US05 | O01 sau trả | Nạp bộ A và tính chỉ số tháng 1. | 35.000 đồng lợi nhuận gộp, 1 đơn. | Giá vốn ròng 60.000, phép tính lợi nhuận và danh sách đơn được đếm. | `PASS` |
| TC10 | US05 | Hai dòng cùng O01 | Nạp bộ B riêng. Chọn cả hai danh mục trong tháng 1 rồi đọc số đơn hoàn thành. | Không đếm 2 đơn. Kết quả là 1. | Giá trị KPI, bộ lọc và danh sách `order_id` duy nhất. | `PASS` |
| TC11 | US06 | Lọc tháng 1 | Nạp `o01_tra_khac_thang`, chọn tháng 1 trên dashboard và chạy SQL độc lập với cùng bộ lọc. | Chỉ số khớp SQL tháng 1. Doanh thu 190.000, giá vốn 120.000, lợi nhuận 70.000 đồng và 1 đơn. | Bộ lọc, thẻ KPI và kết quả SQL được ghi qua AppTest. | `PASS` |
| TC12 | US06 | Kỳ không có dữ liệu | Nạp `ky_trong`, giữ lịch tháng 3 và chọn tháng 3. | 0 hoặc không có dữ liệu, không lỗi. Giao diện hiển thị 0 kèm thông báo kỳ trống. | Kết quả AppTest của KPI, biểu đồ, bảng sự kiện và thông báo. | `PASS` |
| TC13 | US07 | Tổng theo danh mục | Nạp bộ B và đối soát doanh thu tháng 1 theo danh mục, sau đó tính tổng trực tiếp trong cùng phạm vi. | Khớp tổng chung. `70.000 + 50.000 = 120.000`. | Bảng theo danh mục, tổng chung và sai lệch bằng 0. | `PASS` |
| TC14 | US07 | Sai lệch 1.000 | Dùng doanh thu tháng 1 của bộ A. Giữ kết quả SQL ở 95.000 và chỉ sửa bản sao kết quả ứng dụng dùng để đối soát thành 96.000. Chạy đối soát. | Báo sai lệch, không đánh dấu đạt. Kết quả đối soát hiển thị `+1.000` đồng và **Không khớp**. | Bản ghi hai đầu vào so sánh, dấu sai lệch, trạng thái đối soát và kết quả ca. | `PASS` |
| TC15 | US08 | Câu hỏi khu vực doanh thu cao | Nạp bộ A và thêm O02 hoàn thành trong tháng 1 ở `Miền Nam`, có một dòng mang về 80.000. Chọn tháng 1, tất cả khu vực và danh mục rồi xếp doanh thu thuần. | Có phép tính và bộ lọc. `Miền Bắc` dẫn đầu với 95.000 so với 80.000 của `Miền Nam`. | Bảng xếp hạng và kết luận thực tế từ AppTest và báo cáo. | `PASS` |
| TC16 | US08 | Không có dữ liệu chi phí | Nạp `thieu_cost` với `cost` trống trên `L01`. Xem dashboard và báo cáo tháng 1. | Không tuyên bố lợi nhuận. Doanh thu và số đơn vẫn có thể công bố, kèm cảnh báo thiếu giá vốn. | Giá trị KPI trên UI và văn bản báo cáo sinh từ bộ mẫu. | `PASS` |

TC14 kiểm tra khả năng phát hiện sai lệch. Ca kiểm thử được ghi `PASS` khi ứng dụng báo đúng **Không khớp** và sai lệch **+1.000 đồng**. Bản ghi đối soát bị làm lệch vẫn phải mang trạng thái **Không khớp**. Sau ca này, bỏ bản sao có số liệu sửa và kiểm tra lại trên kết quả gốc.

### Kết quả thực thi Prompt 04

Chạy bằng Python 3.13 trong `.venv` với các bộ mẫu giả lập đã đưa vào Git ở Prompt 03. Có thể chạy lại từng ca từ thư mục gốc bằng `pytest` và tên hàm tương ứng trong [tests/test_validation.py](../tests/test_validation.py).

| Ca | Kết quả thực tế | Hàm kiểm tra |
| --- | --- | --- |
| TC01 | Mã thoát 0. Năm bảng được đọc. Lịch có 90 dòng, các bảng còn lại mỗi bảng có 1 dòng. Không có dòng cách ly. | `test_tc01_complete_schema` |
| TC02 | Mã thoát 2. Báo `orders.csv`, `MISSING_COLUMNS` và `order_id`. Đầu ra mới chỉ có báo cáo `FAILED`. Nếu đã có bảng sạch cũ, nội dung và thời gian sửa của chúng giữ nguyên. | `test_tc02_missing_order_id` |
| TC03 | Giữ `L11`. Cả hai dòng `L12` tại dòng nguồn 3 và 4 bị cách ly với mã `DUPLICATE_KEY`. | `test_tc03_duplicate_line_id` |
| TC04 | Giữ `L11`. Dòng `L12` tại dòng nguồn 3 giữ lại giá trị `P99` trong phần dữ liệu bị cách ly và báo `UNKNOWN_PRODUCT`. | `test_tc04_unknown_product` |

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_validation.py -k "tc01 or tc02 or tc03 or tc04"
```

### Kết quả thực thi Prompt 05

Chạy qua CLI trên Python 3.13 và SQLite của `.venv`. Các truy vấn kiểm tra đọc từ SQLite mà từng ca đã tạo. Bằng chứng tái lập nằm trong [tests/test_sqlite_revenue.py](../tests/test_sqlite_revenue.py) và [báo cáo bộ chính](../data/quality_report.json).

| Kiểm tra | Kết quả thực tế | Hàm kiểm tra |
| --- | --- | --- |
| TC05 | `L11` và `L12` cùng tham chiếu `O01`. Bảng `orders` có một dòng. `foreign_key_check` không trả vi phạm. | `test_tc05_two_lines_one_order` |
| TC06 | `SALE:L01` = 190.000 đồng, `RETURN:R01` và `RETURN:R02` = −95.000 đồng mỗi lượt. Tổng cả kỳ = 0 đồng. | `test_tc06_one_sale_two_returns` |
| TC07 | Tháng 1 = 95.000 đồng. Theo ngày, 10/01 = 190.000 đồng và 20/01 = −95.000 đồng. | `test_tc07_net_revenue_after_same_month_return` |
| TC08 | Đơn `O01` có trạng thái `CANCELLED` và còn một dòng hàng trong bảng quan hệ. Có 0 sự kiện và doanh thu 0 đồng. | `test_tc08_cancelled_order_has_no_revenue_event` |
| O01 trả khác tháng và chạy lặp | Tháng 1 = 190.000 đồng, tháng 2 = −95.000 đồng. Lọc tháng 2, `Điện gia dụng` và `Miền Bắc` vẫn thấy lượt trả. Hai lần chạy cùng đầu ra đều có 1 đơn, 1 dòng, 1 sản phẩm, 1 lượt trả, 90 ngày và 2 sự kiện. | `test_return_in_later_month_and_repeat_on_same_output` |
| Hồi quy TC01–TC04 | Cả bốn ca đạt với pipeline đã tích hợp nạp SQLite. | `tests/test_validation.py` |
| Lỗi trước và trong khi xuất | Thiếu cột CSV, thiếu `schema.sql`, lỗi SQL khi tạo sự kiện và lỗi ghi giữa lúc công bố đều báo `FAILED`. Các tệp kết quả hoàn tất trước đó giữ nguyên nội dung và thời gian sửa. | `test_failed_run_keeps_previous_clean_and_sqlite`, `test_publication_failure_restores_files_already_replaced` |

Trên bộ chính `c01-synthetic-v1` seed `42`, hai lần chạy cùng đầu ra đều cho 100 đơn, 300 dòng, 10 sản phẩm, 22 lượt trả và 90 ngày trong SQLite. `fact_events` có 270 sự kiện bán và 22 sự kiện trả. Tổng doanh thu thuần theo tháng lần lượt là 148.983.500, 153.216.500 và 142.521.500 đồng. Không có vi phạm khóa ngoại và SHA-256 của 69 tệp nguồn và bộ mẫu không đổi.

```powershell
.\.venv\Scripts\python.exe -m src.pipeline
.\.venv\Scripts\python.exe -m pytest -q
```

### Minh chứng xác nhận tuần 2 (Prompt 06)

[Bảng kết quả kiểm thử](../evidence/test_results.csv) giữ các dòng lịch sử TC01–TC08 với lệnh, kết quả mong đợi, kết quả thực tế, thời điểm và phiên bản dữ liệu. Với TC01–TC08, cột `evidence_key` chỉ tới mục `cases.TCxx` trong [kết quả chạy và truy vấn SQLite tuần 2](../evidence/week2_run.json). Tệp JSON còn lưu số dòng theo bảng, giá trị kiểm tra khóa ngoại, dấu vết cách ly, checksum và mẫu O01 trả khác tháng. Phiên bản mã thực thi tuần 2 là `b38fe013d3e2ddc76a1cc6e3e52153ede3c68980`.

Pipeline chạy trên bộ chính và 10 bộ mẫu với thư mục đầu ra tạm. TC02 trả mã 2 đúng như mong đợi. Các ca TC01–TC08 đều đạt, và pytest ghi nhận 21 ca đạt. Xem [báo cáo tuần 2 và hướng dẫn demo](weekly/week2.md) để chạy lại O01 và truy vết `L_ERR_PRODUCT`.

### Kết quả thực thi Prompt 07

Hai dòng TC09–TC10 trong [bảng kết quả](../evidence/test_results.csv) liên kết đến số liệu thực tế trong [minh chứng KPI](../evidence/prompt07_kpis.json). `code_sha` cho hai ca này là mã Git blob của nội dung `src/metrics.py` đã chạy. Tệp JSON ghi cả blob kiểm thử và commit nền để đối chiếu. SQLite được sinh vào thư mục tạm từ dữ liệu giả lập.

| Ca | Kết quả thực tế | Hàm kiểm tra |
| --- | --- | --- |
| TC09 | Tháng 1 có doanh thu 95.000, giá vốn ròng 60.000, lợi nhuận gộp 35.000 đồng và 1 đơn. | `test_tc09_o01_profit_after_return_in_same_month` |
| TC10 | Bộ B có hai danh mục. Mỗi danh mục có 1 đơn. Khi chọn cả hai, tổng đếm lại theo `order_id` và vẫn là 1. | `test_tc10_count_once_across_two_categories` |

Kiểm tra thêm ở cấp hàm xác nhận kỳ hoàn khác tháng, kỳ trống, lượt trả nhiều lần có số lượng khác nhau, `cost = 0`, nhóm thiếu giá vốn, lọc riêng danh mục đủ giá vốn và kỳ chỉ có lượt trả thiếu giá vốn gốc. Kiểm tra thiếu giá vốn chuẩn bị cho TC16. TC16 cần kết quả trên dashboard và báo cáo nên vẫn `NOT_RUN`. Bộ chính giữ nguyên doanh thu thuần theo tháng của Prompt 05, và cả 30 ca pytest đều đạt, gồm hồi quy TC01–TC08.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_metrics.py
.\.venv\Scripts\python.exe -m pytest -q
```

### Kết quả thực thi Prompt 08

[Bảng theo dõi](../evidence/test_results.csv) và [minh chứng AppTest](../evidence/prompt08_dashboard.json) ghi giá trị thẻ KPI, dữ liệu biểu đồ và sự kiện hiển thị sau thao tác trên widget. Hai ca dùng SQLite sinh vào thư mục tạm. `code_sha` của TC11–TC12 nhận diện blob `app.py` đã chạy. JSON ghi các blob mã liên quan và commit nền. Phương pháp kiểm tra là AppTest, không dùng ảnh chụp trình duyệt.

| Ca | Bộ lọc và kết quả thực tế | Hàm kiểm tra |
| --- | --- | --- |
| TC11 | `o01_tra_khac_thang`, 01–31/01/2026, `Điện gia dụng`, `Miền Bắc`. UI và [SQL riêng TC11](../tests/sql/tc11.sql) cùng trả doanh thu 190.000, giá vốn 120.000, lợi nhuận 70.000 đồng và 1 đơn. Bảng chỉ có `SALE:L01`. | `test_tc11_january_ui_matches_independent_sql` |
| TC12 | `ky_trong`, 01–31/03/2026. Bốn KPI bằng 0. Xu hướng tháng 3 bằng 0, biểu đồ phân tổ không có điểm và bảng sự kiện có 0 dòng. Có thông báo kỳ trống. | `test_tc12_empty_march_shows_zero_and_empty_detail` |

Kiểm tra thêm xác nhận bộ lọc kết hợp chỉ giữ `RETURN:R01`, doanh thu −95.000 đồng và 0 đơn. Chọn rỗng cho 0 và nút đặt lại khôi phục toàn bộ. Khi thiếu giá vốn, UI hiện cảnh báo, giữ doanh thu và số đơn, để trống giá vốn và lợi nhuận ở nhóm bị ảnh hưởng. App ẩn số liệu khi thiếu đầu ra, pipeline đang chạy hoặc `FAILED` và đọc kết quả thay thế ở lần chạy kế tiếp. Cảnh báo thiếu giá vốn trên UI là một phần của TC16. TC16 vẫn cần xác nhận báo cáo nghiệp vụ. SQL của TC11 chỉ phục vụ ca kiểm thử này, còn đối soát tổng quát thuộc US07.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_dashboard.py
.\.venv\Scripts\python.exe -m pytest -q
```

### Kết quả thực thi Prompt 09

[Bảng theo dõi](../evidence/test_results.csv) và [minh chứng đối soát](../evidence/prompt09_reconciliation.json) lưu số đo thực tế từ SQLite tạm và kết quả AppTest truy vết. `code_sha` của hai ca nhận diện blob `src/reconcile.py`. Tệp JSON ghi các blob mã liên quan và commit nền.

| Ca | Kết quả thực tế | Hàm kiểm tra |
| --- | --- | --- |
| TC13 | Hai danh mục khớp ở 70.000 và 50.000 đồng. Tổng khớp ở 120.000 đồng và đếm đúng 1 đơn. | `test_tc13_category_revenue_matches_total_and_order_count_is_distinct` |
| TC14 | Chỉ đổi bản sao KPI ứng dụng thành 96.000 đồng. SQL còn 95.000 đồng, sai lệch +1.000 đồng, **Không khớp**. Khi so lại bản gốc, hai phía cùng 95.000 đồng và **Khớp**. Tệp SQLite của ca không đổi. | `test_tc14_copied_kpi_detects_plus_1000_and_original_matches` |

Bộ chính có **55 dòng đối soát** ở tổng, theo tháng, theo danh mục và theo khu vực. Không có sai lệch. Đã kiểm tra kỳ trống, hoàn khác tháng, giá vốn bằng 0, thiếu giá vốn ở một hoặc cả hai phía, bộ lọc kết hợp và truy vết mã lượt trả trên dashboard. CLI trả lần lượt `0`, `1` và `2` cho đầu ra khớp, sai lệch và đầu ra không hợp lệ. Toàn bộ **48 ca pytest** đạt, gồm hồi quy TC01–TC12. TC15–TC16 vẫn ở `NOT_RUN`.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_reconcile.py
.\.venv\Scripts\python.exe -m pytest -q
```

### Kết quả thực thi Prompt 10

[Bảng kết quả](../evidence/test_results.csv) giữ lịch sử TC01–TC14. [Minh chứng phân tích](../evidence/prompt10_analysis.json) ghi bộ lọc, dữ liệu và câu chữ từ dashboard và báo cáo, cùng kết quả đối chiếu [bản chụp bộ chính](analysis.md) với truy vấn SQLite. `code_sha` của TC15–TC16 nhận diện blob `src/analysis.py` đã chạy.

| Ca | Kết quả thực tế | Hàm kiểm tra |
| --- | --- | --- |
| TC15 | Bản sao bộ A thêm đơn O02 của Miền Nam. Với tháng 1 và toàn bộ danh mục, khu vực, bảng và kết luận của cả hai đầu ra cùng ghi Miền Bắc 95.000 đồng, Miền Nam 80.000 đồng. Công thức và bộ lọc được lưu trong minh chứng. | `test_tc15_region_ranking_and_conclusion_agree_in_ui_and_report` |
| TC16 | Trên `thieu_cost`, UI và báo cáo tháng 1 cùng ghi 95.000 đồng doanh thu, 1 đơn và cảnh báo **Thiếu dữ liệu giá vốn**. Hai chỉ số chi phí và lợi nhuận để trống với dấu `—`. Báo cáo ghi chưa đủ dữ liệu để kết luận về lợi nhuận. | `test_tc16_missing_cost_is_disclosed_in_ui_and_business_report` |

Kiểm tra thêm xác nhận kết luận đồng hạng liệt kê đủ khu vực, chọn rỗng không sinh thứ hạng và lọc riêng nhóm đủ giá vốn vẫn có kết luận lợi nhuận. Tái tạo báo cáo bộ chính cho nội dung trùng bản lưu. Toàn bộ **53 ca pytest** đạt, gồm hồi quy TC01–TC14.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_analysis.py
.\.venv\Scripts\python.exe -m pytest -q
```

## Ca bổ sung của nhóm

| Mã | Tình huống | Đầu vào và thao tác | Kết quả mong đợi | Minh chứng cần thu | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| BS01 | Hoàn trả khác tháng | Từ bộ A, chuyển `R01` sang `2026-02-05`. Tổng hợp từng tháng rồi gộp cả hai. | Tháng 1 có doanh thu 190.000, giá vốn ròng 120.000, lợi nhuận 70.000, 1 đơn. Tháng 2 lần lượt có −95.000, −60.000, −35.000 và 0 đơn. Gộp hai tháng lần lượt có 95.000, 60.000, 35.000 và 1 đơn. | `test_return_in_later_month_is_negative_without_a_new_order` | `PASS` |
| BS02 | Kỳ chỉ có hoàn trả | Dùng biến thể BS01 và chọn riêng tháng 2 trên dashboard. | Vẫn hiện khoản hoàn −95.000 và lợi nhuận −35.000, đếm 0 đơn. Kỳ có sự kiện nên hiển thị chi tiết lượt trả. | AppTest tại `cases.TC11.actual.february` | `PASS` |
| BS03 | Trả nhiều lần | Nạp bộ C. Tổng hợp theo tháng và trên cả hai tháng, sau đó kiểm tra số lượng trả lũy kế của `L01`. | Hai lượt hợp lệ có tổng số lượng trả bằng 2. Tháng 1 có doanh thu 95.000 và tháng 2 có −95.000. Cả kỳ có doanh thu, giá vốn ròng và lợi nhuận bằng 0, số đơn bằng 1. | `cases.TC06.actual` và `test_each_return_uses_its_own_quantity_without_multiplying_sale` | `PASS` |
| BS04 | Thiếu giá vốn trong một phần dữ liệu | Nạp bộ B, chỉ đặt `L12.cost = NULL`. So sánh bộ lọc cả hai danh mục với riêng `Điện gia dụng`. | Cả hai danh mục có doanh thu 120.000 và 1 đơn, giá vốn và lợi nhuận để trống kèm cảnh báo. Riêng `Điện gia dụng` có doanh thu 70.000, giá vốn 40.000, lợi nhuận 30.000 và 1 đơn. | `test_missing_cost_only_blocks_profit_in_selected_scope` và AppTest `test_known_groups_still_show_profit_with_partial_missing_cost` | `PASS` |
| BS05 | Kết hợp thời gian, danh mục và khu vực | Dùng biến thể BS01. Thêm một dòng bán đủ giá vốn vào tháng 2 ở `Miền Nam` thuộc `Điện gia dụng` và một dòng bán đủ giá vốn tháng 2 ở `Miền Bắc` thuộc `Đồ bếp`. Chọn tháng 2, `Điện gia dụng`, `Miền Bắc`. | Chỉ có `R01` khớp cả ba điều kiện. Doanh thu −95.000, giá vốn ròng −60.000, lợi nhuận −35.000, 0 đơn. KPI, biểu đồ, chi tiết và SQL thống nhất. | AppTest `test_combined_filters_keep_only_return_and_reset_all` và `test_combined_filters_and_cross_month_refund` | `PASS` |

## Ghi kết quả và tái kiểm tra

### Lần chạy đồng phiên bản Prompt 11

```powershell
.\.venv\Scripts\python.exe -m src.run_checks
```

[Bảng TC01–TC16](../evidence/prompt11/test_results.csv) và [JSON minh chứng](../evidence/prompt11/summary.json) ghi **16 PASS, 0 FAIL, 0 BLOCKED, 0 NOT_RUN**. Toàn bộ pytest có **53 ca đạt**. Cột `pytest_node` cho biết lệnh tái lập riêng qua `python -m pytest -q`. `evidence_key` trỏ đến giá trị quan sát trong `summary.json`. Mã thực thi được nhận diện bằng commit nền kèm blob trước commit minh chứng. [Lịch sử các chặng](../evidence/test_results.csv) giữ các kết quả trước đó.

TC11–TC12 thao tác widget và đọc KPI, biểu đồ, bảng sự kiện bằng AppTest. TC15–TC16 kiểm tra cả giao diện và văn bản Markdown sinh từ bộ mẫu. Trong TC14, `altered` lưu bản sao lệch **+1.000 đồng** báo **Không khớp**, còn `rerun` lưu bản gốc so lại báo **Khớp**. Bộ chính được tái tạo trong thư mục tạm, khớp **55 dòng đối soát**, xuất lại báo cáo trùng nội dung bản lưu và giữ nguyên checksum của 69 tệp nguồn, bộ mẫu. Xem [truy vết yêu cầu và ca bổ sung](traceability.md).

Lệnh tạo thư mục kết quả mới dưới `evidence/runs/` cho mỗi lần chạy. Thử giới hạn pytest chỉ thu TC01 cho thấy lệnh trả mã `1` và ghi 15 ca `NOT_RUN` kèm lý do, dù pytest trả mã `0` cho ca được chọn.

Mỗi lượt chạy ghi mã ca, phiên bản dữ liệu, dữ liệu hoặc điều kiện đầu vào, thao tác, kết quả mong đợi, kết quả thực tế, trạng thái, SHA phiên bản và đường dẫn minh chứng. Dùng `PASS` khi có bằng chứng đạt, `FAIL` khi kết quả khác mong đợi và `BLOCKED` khi chưa thể thực thi do điều kiện còn thiếu. Với `FAIL` hoặc `BLOCKED`, ghi nguyên nhân hoặc mã lỗi, lưu bằng chứng và bổ sung lượt chạy lại sau khi xử lý. Giữ kết quả trước và sau sửa. Có thể lưu ảnh vào `evidence/screenshots/` và kèm kết quả SQL hoặc log kiểm thử đã loại thông tin nhạy cảm trong hồ sơ bàn giao.
