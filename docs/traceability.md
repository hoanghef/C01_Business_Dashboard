# Bảng truy vết yêu cầu C01

Phạm vi đối chiếu là mục 4, 7, 9 và 10 của đề bài C01. [Bảng kết quả Prompt 11](../evidence/prompt11/test_results.csv) chứa kết quả 16 ca bắt buộc từ cùng một lần chạy. Mỗi ca có dữ liệu đầu vào, lệnh pytest, giá trị quan sát được và khóa `cases.TCxx` trong [minh chứng JSON](../evidence/prompt11/summary.json).

Phiên bản kiểm tra lấy commit nền `ba81a03124e144540f2dbf22fa783fa7c64680a7` và các Git blob ghi tại `code_version.changed_blobs`. Đây là mã đã thực thi trước commit lưu minh chứng. `code_unchanged` xác nhận mã trong phạm vi kiểm tra giữ nguyên trong lần chạy.

## US01–US08

| Yêu cầu của đề | Phần triển khai | Tiêu chí xác nhận | Ca và minh chứng |
| --- | --- | --- | --- |
| US01 — Tiếp nhận dữ liệu | [Đọc CSV và kiểm tra lược đồ](../src/validate.py), [pipeline](../src/pipeline.py), [báo cáo chất lượng](../data/quality_report.json) | Nhận năm bảng đủ cột, thống kê kết quả tiếp nhận. Thiếu `order_id` trả lỗi và dừng trước khi xuất bảng sạch mới. | TC01–TC02 · [Kết quả theo ca](../evidence/prompt11/test_results.csv) |
| US02 — Làm sạch | [Kiểm tra dòng và tham chiếu](../src/validate.py), [dòng cách ly](../data/rejected/rejected_rows.jsonl) | Cách ly khóa trùng và tham chiếu sai, giữ giá trị và số dòng nguồn. Báo cáo cân bằng số đọc, giữ và cách ly. | TC03–TC04 · [Kết quả theo ca](../evidence/prompt11/test_results.csv) |
| US03 — Mô hình dữ liệu | [Lược đồ SQLite](../sql/schema.sql), [nạp dữ liệu](../src/database.py), [tạo sự kiện](../sql/load_events.sql) | Hai dòng cùng đơn được giữ riêng, một dòng bán không lặp khi có nhiều lượt trả. Kiểm tra khóa ngoại qua `PRAGMA foreign_key_check`. | TC05–TC06 · [Kết quả theo ca](../evidence/prompt11/test_results.csv) |
| US04 — Doanh thu thuần | [Hai nhánh bán/trả](../sql/load_events.sql), [tổng hợp doanh thu](../sql/revenue_by_period.sql) | O01 trả cùng kỳ có 95.000 đồng, hoàn khác kỳ ghi theo ngày trả, đơn hủy không sinh doanh thu. | TC07–TC08 · [Kết quả theo ca](../evidence/prompt11/test_results.csv) |
| US05 — Lợi nhuận và số đơn | [Hàm KPI](../src/metrics.py), [quy tắc và mẫu số](business_rules.md) | O01 trả cùng kỳ có giá vốn ròng 60.000 đồng, lợi nhuận gộp 35.000 đồng, 1 đơn. Tổng nhiều danh mục đếm lại đơn duy nhất. KPI hiển thị là số tuyệt đối. | TC09–TC10 · [Kết quả theo ca](../evidence/prompt11/test_results.csv) |
| US06 — Bảng điều khiển | [Dashboard Streamlit và Plotly](../app.py), [SQL độc lập cho TC11](../tests/sql/tc11.sql) | KPI, xu hướng, danh mục, khu vực và chi tiết dùng cùng bộ lọc. Tháng 1 khớp SQL. Kỳ trống có số 0 và thông báo. | TC11–TC12 · [Kết quả widget, KPI và biểu đồ](../evidence/prompt11/summary.json) |
| US07 — Đối soát | [SQL từ bảng sạch](../sql/reconcile.sql), [so sánh và CLI](../src/reconcile.py), [truy vết trong dashboard](../app.py) | Tổng theo danh mục khớp tổng chung. Bản sao lệch +1.000 đồng báo Không khớp. So lại kết quả gốc báo Khớp. | TC13–TC14 · [Hai kết quả TC14 và bộ chính](../evidence/prompt11/summary.json) |
| US08 — Phân tích và bàn giao | [Phần Phân tích và bộ tạo báo cáo](../src/analysis.py), [năm câu hỏi bộ chính](analysis.md), [hướng dẫn](../README.md) | Kết luận có bảng, bộ lọc, cách tính và giới hạn. Khi thiếu giá vốn, UI và báo cáo giữ doanh thu và số đơn, để trống lợi nhuận. Phần hồ sơ cuối kỳ được theo dõi bên dưới. | TC15–TC16 · [Kết luận và văn bản báo cáo đã kiểm tra](../evidence/prompt11/summary.json) |

Ví dụ truy vết US07. Tìm yêu cầu đối soát tại mục 4.1 của đề, đọc tiêu chí TC14 trong [kế hoạch](test_plan.md), rồi mở dòng TC14 trong [bảng kết quả](../evidence/prompt11/test_results.csv). Chạy lệnh ở cột `pytest_node` bằng `python -m pytest -q` và xem `cases.TC14.actual.altered` cùng `cases.TC14.actual.rerun` trong [JSON](../evidence/prompt11/summary.json).

## Kiểm tra ngoài 16 ca bắt buộc

| Nội dung | Kết quả và điểm kiểm tra |
| --- | --- |
| Quy mô và tính toàn vẹn bộ chính | 100 đơn trong 01–03/2026, 10 sản phẩm, 3 khu vực, 300 dòng hàng sạch. SQLite có 270 sự kiện bán và 22 sự kiện trả, khóa ngoại không vi phạm. Đối soát khớp 55 dòng. SHA-256 của 69 tệp nguồn và bộ mẫu không đổi. [Minh chứng bộ chính](../evidence/prompt11/summary.json) |
| Hoàn khác tháng, trả nhiều lần, trả vượt giới hạn | `test_return_in_later_month_is_negative_without_a_new_order`, `test_each_return_uses_its_own_quantity_without_multiplying_sale` và `test_return_limits_use_date_then_id_and_keep_later_valid_rows` đều đạt. Bộ chính truy được `R_ERR_QTY` tại `returns.csv` dòng 24. [Danh sách ca đã chạy và kết quả bộ chính](../evidence/prompt11/summary.json) |
| Giá vốn trống hoặc bằng 0, kỳ trống | `test_missing_cost_only_blocks_profit_in_selected_scope`, `test_unknown_original_cost_is_reported_in_return_only_period`, `test_zero_unit_cost_is_known_for_sale_and_return` và `test_empty_period_has_zero_absolute_kpis` đều đạt. TC12 và TC16 kiểm tra phần hiển thị, TC16 kiểm tra thêm báo cáo được tạo. [Kết quả chi tiết](../evidence/prompt11/summary.json) |
| Lọc kết hợp và đơn thuộc nhiều danh mục | `test_combined_filters_keep_only_return_and_reset_all` và `test_combined_filters_and_cross_month_refund` đều đạt. TC10 xác nhận tổng đếm một đơn dù nhóm danh mục gồm hai dòng của đơn đó. [Kết quả chi tiết](../evidence/prompt11/summary.json) |
| Pipeline lỗi sau lần thành công | `test_failed_run_keeps_previous_clean_and_sqlite`, `test_publication_failure_restores_files_already_replaced` và `test_missing_running_failed_and_replaced_output` đều đạt. [Danh sách ca đã chạy](../evidence/prompt11/summary.json) |
| Năm câu hỏi và khả năng tái lập | Lệnh kiểm tra tạo lại SQLite và báo cáo trong thư mục tạm, đối chiếu SQL và xác nhận nội dung Markdown trùng bản lưu. AppTest thao tác widget và đọc giao diện, không dùng ảnh chụp. [Báo cáo](analysis.md) · [Minh chứng](../evidence/prompt11/summary.json) |

## Hồ sơ bàn giao theo mục 10

| Thành phần | Tình trạng tại Prompt 11 |
| --- | --- |
| Sản phẩm chuyên môn | Đã có [dữ liệu thô giả lập](../data/raw/), [dữ liệu sạch](../data/clean/), [SQL](../sql/), [Python](../src/), [dashboard](../app.py) và [báo cáo năm câu hỏi](analysis.md). Tệp SQLite tái tạo bằng pipeline. |
| Tài liệu phân tích và thiết kế | Đã có [yêu cầu và kế hoạch 20 ngày](requirements.md), [mô hình và quy trình](design.md), [từ điển](data_dictionary.md) và [quy tắc nghiệp vụ](business_rules.md). Chưa có minh chứng người hướng dẫn xác nhận các quy ước đề xuất. |
| Hồ sơ kiểm thử | Đã có [kế hoạch và lịch sử](test_plan.md) cùng [kết quả đồng phiên bản](../evidence/prompt11/test_results.csv). Không phát hiện lỗi sản phẩm trong phạm vi kiểm tra. |
| Hướng dẫn bàn giao | Đã có [hướng dẫn chạy và kiểm chứng](../README.md) và [môi trường cùng phiên bản](environment.md). Đã kiểm chứng tái tạo đầu ra trong thư mục tạm bằng `.venv` hiện có. Chưa xác nhận cài lại từ đầu trên máy sạch. |
| Báo cáo dự án và trình bày | Có [báo cáo tuần 2 và hướng dẫn demo](weekly/week2.md). Chưa thấy báo cáo tuần 1, 3, 4, báo cáo dự án cuối kỳ, bản trình bày hoặc minh chứng trình diễn nghiệm thu trong repo. |
