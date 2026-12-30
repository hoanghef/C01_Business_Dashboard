# Báo cáo dự án C01

## 1. Giới thiệu

Trong tình huống bán lẻ giả lập, nhóm xây dựng quy trình đọc và kiểm tra đơn hàng, tính doanh thu thuần, giá vốn ròng, lợi nhuận gộp và số đơn hoàn thành. Dashboard cho phép theo dõi theo tháng, danh mục và khu vực. Kết quả có thể truy ngược về dòng bán hoặc lượt trả và được đối soát bằng SQL.

Phạm vi dữ liệu là `c01-synthetic-v1`, seed `42`, từ 01/01 đến 31/03/2026. Số liệu bộ chính trong báo cáo và kết quả TC01–TC16 dựa trên [lần kiểm tra Prompt 11](../evidence/prompt11/summary.json). Minh chứng đó ghi commit nền `ba81a03124e144540f2dbf22fa783fa7c64680a7` và Git blob của các tệp mã, kiểm thử đã thay đổi trước commit. Commit `1ae598e141abcb3896a61c9cb837f8c852690435` lưu mã đã kiểm tra và minh chứng tương ứng. [Danh mục bàn giao](handover.md) chỉ nơi xem SHA thử riêng từ bản clone.

## 2. Phân tích yêu cầu

Người quản lý xem số liệu và phân tích theo bộ lọc. Người kiểm tra cần xác định khoản tiền đến từ sự kiện nào, dòng nguồn nào bị cách ly và công thức đối soát ra sao. Người tiếp nhận cần tái tạo được môi trường, SQLite và báo cáo từ repo. [Yêu cầu US01–US08](requirements.md) mô tả tiêu chí và kế hoạch 20 ngày. [Bảng truy vết](traceability.md) nối từng tiêu chí với phần triển khai và ca kiểm thử.

Đơn hủy được giữ ở dữ liệu đơn nhưng không đóng góp vào KPI bán. Hoàn trả được tính theo ngày trả. Tổng số đơn chỉ đếm `order_id` duy nhất từ các sự kiện bán trong phạm vi lọc. Khi thiếu giá vốn, doanh thu và số đơn vẫn có thể kiểm chứng. Giá vốn ròng và lợi nhuận của phạm vi bị ảnh hưởng để trống, kèm cảnh báo.

## 3. Thiết kế và phương pháp

Pipeline đọc năm CSV, kiểm tra lược đồ, cách ly dòng lỗi và nạp dữ liệu sạch vào SQLite. Dữ liệu sạch và dòng cách ly đều có thông tin truy về nguồn. `fact_events` ghép dọc sự kiện bán và trả theo `line_id` và `return_id`. Một dòng bán có hai lượt trả sẽ có một sự kiện bán và hai sự kiện trả. Cách này giữ nguyên doanh thu gốc khi tổng hợp. [Mô hình và quy trình](design.md) · [Từ điển dữ liệu](data_dictionary.md).

Dashboard và báo cáo Markdown dùng chung hàm KPI và điều kiện lọc. Đối soát tính lại từ các bảng sạch với các nhánh bán, trả riêng, có thể phát hiện lỗi xảy ra lúc tạo sự kiện. [Công thức và phạm vi](business_rules.md) · [SQL đối soát](../sql/reconcile.sql).

## 4. Thực hiện và kết quả

Bộ chính có 100 đơn, 10 sản phẩm và 3 khu vực. Pipeline giữ 300 trong 302 dòng hàng và 22 trong 23 lượt trả. Hai dòng hàng và một lượt trả bị cách ly. SQLite có 270 sự kiện bán, 22 sự kiện trả và không có vi phạm khóa ngoại.

| Chỉ tiêu toàn bộ kỳ | Kết quả |
| --- | ---: |
| Doanh thu thuần | 444.721.500 đồng |
| Giá vốn ròng | 307.231.050 đồng |
| Lợi nhuận gộp | 137.490.450 đồng |
| Số đơn hoàn thành | 90 |

[Báo cáo năm câu hỏi nghiệp vụ](analysis.md) ghi bảng theo tháng, danh mục và khu vực, khoản hoàn theo tháng, so sánh thứ hạng và ví dụ O01 trả khác tháng. Trong bộ O01 trả cùng kỳ, 190.000 đồng tiền bán trừ 95.000 đồng hoàn cho doanh thu thuần 95.000 đồng. Giá vốn 120.000 đồng giảm 60.000 đồng khi một chiếc được trả. Lợi nhuận còn 35.000 đồng, số đơn hoàn thành là 1.

## 5. Kiểm thử và đánh giá

Lần kiểm thử đồng phiên bản của Prompt 11 cho **16/16 TC bắt buộc đạt**, **53/53 ca pytest đạt** và **55/55 dòng đối soát khớp** trên bộ chính. AppTest thao tác bộ lọc trên giao diện ở TC11–TC12. TC15–TC16 kiểm tra cả giao diện lẫn báo cáo Markdown từ bộ mẫu. Với TC14, bản sao sai có chênh lệch +1.000 đồng và báo Không khớp. Kết quả gốc chạy lại báo Khớp. [Kế hoạch và lịch sử](test_plan.md) · [Kết quả TC01–TC16](../evidence/prompt11/test_results.csv) · [Minh chứng chi tiết](../evidence/prompt11/summary.json).

## 6. Kết luận và giới hạn

Dữ liệu và trường hợp kiểm thử đã xác nhận luồng tiếp nhận, làm sạch, tạo sự kiện, tính KPI, hiển thị, đối soát và phân tích nghiệp vụ. Số liệu chỉ mô tả bộ giả lập ba tháng. Chênh lệch giữa các nhóm không đủ để kết luận nguyên nhân kinh doanh, dự báo hoặc suy rộng sang thị trường thật.

Các quy ước cần người hướng dẫn xác nhận gồm phạm vi và thứ tự xét hoàn trả lũy kế, xử lý thiếu giá vốn, đếm lại đơn khi chọn nhiều danh mục và cách diễn giải tỷ trọng khi có doanh thu âm. Theo dõi đề xuất tại [quy tắc nghiệp vụ](business_rules.md). Bản trình bày và minh chứng trình diễn nghiệm thu được theo dõi riêng trong danh mục bàn giao.

## 7. Phụ lục

- Nguồn nghiệp vụ là đề bài thực tập công nghiệp C01, mục 4 về yêu cầu chức năng, mục 7 về dữ liệu, mục 9 về kiểm thử và mục 10 về bàn giao. [Tóm tắt yêu cầu](requirements.md).
- [Hướng dẫn clone, cài đặt và kiểm chứng](user_guide.md) · [Danh mục và trạng thái bàn giao](handover.md).
- Báo cáo tiến độ [tuần 1](weekly/week1.md), [tuần 2](weekly/week2.md), [tuần 3](weekly/week3.md), [tuần 4](weekly/week4.md).
