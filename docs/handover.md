# Danh mục bàn giao C01

Đối chiếu theo mục 10 của đề bài C01. Hướng dẫn chạy từ bản clone dùng đường dẫn tương đối trong repo. Các tệp SQLite phát sinh được tái tạo từ CSV đã commit.

| Hạng mục | Đường dẫn | Cách kiểm tra | Trạng thái |
| --- | --- | --- | --- |
| Dữ liệu thô và bộ mẫu | [Manifest bộ chính](../data/raw/manifest.json), [dữ liệu thô](../data/raw/), [bộ mẫu](../data/fixtures/) | Đối chiếu checksum và chạy pipeline trực tiếp từ dữ liệu đã commit. | Đã có, dữ liệu giả lập. |
| Dữ liệu sạch và truy vết | [Bảng sạch](../data/clean/), [báo cáo chất lượng](../data/quality_report.json), [dòng cách ly](../data/rejected/rejected_rows.jsonl) | Chạy pipeline, xem trạng thái `SUCCESS` và đối chiếu số đọc, giữ, cách ly. | Đã có. SQLite tái tạo khi chạy. |
| Mã và dashboard | [Mã Python](../src/), [truy vấn SQL](../sql/), [ứng dụng Streamlit](../app.py) | Chạy pipeline, đối soát và mở dashboard. | Đã có. |
| Phân tích yêu cầu và thiết kế | [Yêu cầu](requirements.md), [thiết kế](design.md), [từ điển](data_dictionary.md), [quy tắc](business_rules.md) | Nối yêu cầu, bảng và công thức theo [ma trận truy vết](traceability.md). | Đã có tài liệu. Các quy ước đề xuất còn chờ người hướng dẫn xác nhận. |
| Hồ sơ kiểm thử | [Kế hoạch](test_plan.md), [TC01–TC16](../evidence/prompt11/test_results.csv), [minh chứng](../evidence/prompt11/summary.json) | Chạy `python -m src.run_checks` bằng interpreter trong `.venv`. So kết quả từng ca và tổng số. | Đã có kết quả đồng phiên bản của Prompt 11. |
| Phân tích năm câu hỏi | [Báo cáo số liệu bộ chính](analysis.md) | Tái tạo theo README, so với bản lưu cho cùng seed và bộ lọc. | Đã có. |
| Hướng dẫn tái lập và thử bản clone | [README](../README.md), [hướng dẫn người nhận](user_guide.md), [môi trường](environment.md) | Tạo môi trường ảo mới từ Python 3.13, cài lock, chạy từ gốc clone và kiểm tra giao diện. | Đã có hướng dẫn và [minh chứng bản clone](../evidence/prompt12/clean_run.json). |
| Báo cáo dự án và tiến độ | [Báo cáo dự án](final_report.md), [tuần 1](weekly/week1.md), [tuần 2](weekly/week2.md), [tuần 3](weekly/week3.md), [tuần 4](weekly/week4.md) | Đối chiếu nguồn Git và minh chứng trong từng báo cáo. | Đã có. Ngày, đóng góp cá nhân và phản hồi của giảng viên cần nhóm điền nếu có. |
| Bản trình bày và minh chứng trình diễn | [PowerPoint](../presentation/C01_Business_Dashboard.pptx), [dàn slide](../presentation/outline.md), [kịch bản](../presentation/demo_script.md), [câu hỏi bảo vệ](../presentation/qa.md), [minh chứng trình diễn](../evidence/screenshots/README.md) | Mở slide, chạy demo trên ba đầu ra riêng, đối chiếu ảnh Chrome, AppTest và TC14. | Đã có 11 slide và minh chứng cho cả bốn bước demo. |

Minh chứng bản clone phân biệt việc cài môi trường mới trên máy đang kiểm tra với việc chạy trên một máy khác. Log thô, SQLite, cache và `.venv` được giữ cục bộ.

Đã đối chiếu đủ các hạng mục kỹ thuật trong mục 10 của đề. Nhóm cần điền tên thành viên, học phần, đóng góp cá nhân và thông tin tiến độ còn thiếu trước khi nộp. Các quy ước trong [quy tắc nghiệp vụ](business_rules.md) được ghi là đề xuất ở những mục còn chờ xác nhận. Nhóm bổ sung phản hồi của người hướng dẫn và biểu mẫu học phần nếu được yêu cầu.
