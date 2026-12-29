# Yêu cầu và kế hoạch dự án C01

Nguồn yêu cầu là đề bài thực tập công nghiệp C01, đặc biệt các mục 3–10. Quản lý kinh doanh dùng dashboard để theo dõi hoạt động bán lẻ. Nhân viên phân tích kiểm tra dữ liệu và chuẩn hóa chỉ số. Người hướng dẫn có thể đối chiếu phép tính trên dữ liệu thử đã thống nhất.

## Phạm vi bắt buộc

- Dữ liệu bán lẻ giả lập gồm **100 đơn trong 3 tháng, ít nhất 200 dòng hàng, 10 sản phẩm và 3 khu vực**, có đơn hủy, hoàn trả và dòng lỗi. Lưu nguồn, quy tắc tạo, phiên bản và các ngoại lệ của dữ liệu thử.
- Dashboard thể hiện KPI doanh thu thuần, lợi nhuận gộp và số đơn hoàn thành, xu hướng tháng, cơ cấu danh mục và kết quả theo khu vực. Bộ lọc thời gian, danh mục và khu vực áp dụng nhất quán.
- Sản phẩm phải chạy theo hướng dẫn, kiểm tra đầu vào, báo lỗi rõ, giữ tính toàn vẹn của dữ liệu và cho phép đối soát độc lập. Phạm vi loại trừ dự báo, tích hợp ERP và truy cập dữ liệu khách hàng thật. Chỉ số phục vụ tình huống giả lập theo quy ước của đề.
- Nghiệm thu yêu cầu đáp ứng US01–US08, đạt TC01–TC16 trên bản bàn giao, có bằng chứng, số liệu nhất quán và xử lý các lỗi nghiêm trọng. Hồ sơ gồm dữ liệu thô và sạch, mã SQL/Python, dashboard, báo cáo ít nhất 5 câu hỏi nghiệp vụ, tài liệu phân tích và thiết kế, hướng dẫn tái lập, hồ sơ kiểm thử, báo cáo tiến độ 4 tuần và bản trình bày.

## Ánh xạ yêu cầu và kiểm thử

| Mã | Đầu ra | Tiêu chí chấp nhận | Ca bắt buộc |
| --- | --- | --- | --- |
| US01 | Dữ liệu nguồn đọc được và báo cáo đầu vào | Báo cáo lược đồ, khóa và kết quả đọc. Tệp đủ cột được tiếp nhận. Thiếu `order_id` phải báo lỗi và dừng tổng hợp. | TC01, TC02 |
| US02 | Bảng sạch và bảng dòng lỗi có lý do | Kiểm tra trùng khóa, sai kiểu, giá trị âm và tham chiếu. Ghi nhận khi cách ly hoặc khử trùng `line_id` lặp. Cách ly dòng có sản phẩm không tồn tại. | TC03, TC04 |
| US03 | Mô hình `orders`, `lines`, `products`, `returns` và lịch ngày | Giữ đúng khóa và cấp độ dòng hàng. Một đơn có thể có hai dòng. Nhiều lượt hoàn trả của một dòng giữ nguyên doanh thu gốc của dòng đó. | TC05, TC06 |
| US04 | Doanh thu thuần và chi tiết tính theo kỳ | Ghi nhận bán của đơn `COMPLETED`, trừ hoàn trả hợp lệ vào kỳ trả và loại đơn `CANCELLED`. O01 sau trả cùng kỳ có doanh thu 95.000 đồng. | TC07, TC08 |
| US05 | Giá vốn ròng, lợi nhuận gộp, số đơn hoàn thành và định nghĩa mẫu số | Khấu trừ giá vốn hàng trả, đếm `order_id` duy nhất trong tập đã lọc và công bố mẫu số của chỉ số dẫn xuất nếu dùng. O01 sau trả cùng kỳ có lãi 35.000 đồng và 1 đơn. Hai dòng cùng đơn vẫn đếm 1. | TC09, TC10 |
| US06 | Dashboard có KPI, xu hướng tháng, cơ cấu danh mục và khu vực | Các phần dùng cùng bộ lọc. KPI tháng 1 khớp SQL. Kỳ trống hiển thị 0 hoặc thông báo không có dữ liệu, giao diện chạy bình thường. | TC11, TC12 |
| US07 | Bảng đối soát tổng hợp và chi tiết | Tổng doanh thu theo danh mục khớp tổng chung trong cùng phạm vi lọc. Sai lệch 1.000 đồng được hiển thị rõ và kết quả đối soát báo không khớp. | TC13, TC14 |
| US08 | Báo cáo nghiệp vụ và hồ sơ bàn giao | Trả lời ít nhất 5 câu hỏi bằng bảng hoặc biểu đồ, dữ liệu và bộ lọc có thể kiểm chứng. Câu hỏi về khu vực dẫn đầu nêu cách tính. Ghi hạn chế và dừng kết luận lợi nhuận khi thiếu dữ liệu chi phí. | TC15, TC16 |

Các ca ở cột cuối là mức kiểm tra tối thiểu. Ví dụ, US02 vẫn cần kiểm tra kiểu và giá trị âm dù TC03 và TC04 tập trung vào trùng khóa và tham chiếu. Xem [kế hoạch kiểm thử](test_plan.md) để biết đầu vào và minh chứng của từng ca.

## Lựa chọn triển khai của nhóm

Nhóm dự kiến dùng Python 3.13, pandas để xử lý dữ liệu, SQLite để lưu bảng sạch và đối soát bằng SQL, Streamlit và Plotly cho dashboard, pytest cho kiểm thử và Git/GitHub cho quản lý phiên bản. Nhóm dự kiến tạo dữ liệu có seed cố định, lưu dữ liệu thô, sạch, bị loại và kết quả xử lý ở các thư mục riêng. Mục tiêu triển khai là vẫn có ít nhất 200 dòng hàng hợp lệ sau khi cách ly dòng lỗi. Các quyết định này cần được thống nhất với người hướng dẫn cùng phiên bản công cụ và [các quy ước nghiệp vụ dự kiến](business_rules.md).

## Kế hoạch 4 tuần, 20 ngày làm việc

| Tuần | Công việc theo ngày | Đầu ra cuối tuần |
| --- | --- | --- |
| 1 | Ngày 1–2 chốt bài toán, phạm vi, công cụ và dữ liệu. Ngày 3 phân tích yêu cầu và tình huống. Ngày 4 thiết kế và lập kế hoạch kiểm thử. Ngày 5 trình bày và thống nhất. | Yêu cầu, thiết kế, từ điển, kế hoạch kiểm thử, môi trường và dữ liệu hoặc hồ sơ khởi tạo. |
| 2 | Ngày 6 tiếp nhận dữ liệu. Ngày 7 làm sạch. Ngày 8 xây mô hình. Ngày 9 tính doanh thu thuần và kiểm tra. Ngày 10 trình diễn và sửa lỗi. | Bảng sạch, mô hình quan hệ, phép tính doanh thu O01, kết quả TC01–TC08 và báo cáo tiến độ. |
| 3 | Ngày 11 tính lợi nhuận và số đơn. Ngày 12 dựng dashboard. Ngày 13 đối soát. Ngày 14 phân tích, chuẩn bị tài liệu và tích hợp. Ngày 15 trình bày và kiểm tra. | Dashboard tích hợp, KPI, báo cáo đối soát, kết quả kiểm tra và danh sách việc còn lại. |
| 4 | Ngày 16 kiểm tra toàn bộ. Ngày 17 sửa và kiểm tra lại. Ngày 18 hoàn thiện và thử bàn giao trên môi trường sạch. Ngày 19 viết báo cáo và trình diễn thử. Ngày 20 trình bày và nghiệm thu. | Dữ liệu, mã, dashboard, báo cáo 5 câu hỏi, hồ sơ kiểm tra, báo cáo 4 tuần và bản trình bày. |

Báo cáo mỗi tuần ghi mục tiêu, công việc, kết quả kèm đường dẫn minh chứng, vướng mắc, việc chưa xong cùng nguyên nhân và kế hoạch tuần tiếp theo. Mọi thay đổi về phạm vi, dữ liệu hoặc công nghệ được thống nhất trước khi áp dụng.
