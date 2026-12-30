# Dàn slide bảo vệ C01

Thời lượng dự kiến 9 phút 15 giây, gồm 3 phút trình diễn. Điền tên thành viên và học phần ở slide mở đầu trước buổi bảo vệ.

| Slide | Thời lượng | Lời dẫn và điểm cần chỉ |
| --- | --- | --- |
| 1. Bảng điều khiển phân tích hoạt động kinh doanh | 0:20 | Giới thiệu C01 và mục tiêu đọc KPI có thể truy vết đến dữ liệu nguồn. |
| 2. Một bộ dữ liệu cho ba câu hỏi vận hành | 0:35 | Nêu phạm vi bán và trả hàng trong quý I/2026. Bộ giả lập seed 42 có 100 đơn, 10 sản phẩm, 3 khu vực và 300 dòng hàng sạch. |
| 3. Từ CSV đến một tập sự kiện nhất quán | 0:40 | Đi theo mũi tên từ CSV qua kiểm tra, SQLite và dashboard. Nêu 3 dòng bị cách ly. Một dòng bán tạo một sự kiện, mỗi lượt trả tạo một sự kiện riêng. |
| 4. Bốn KPI dùng cùng một bộ lọc | 0:45 | Giải thích tiền có dấu và cách đếm mã đơn duy nhất từ SALE. Hai đầu ngày được tính, ngày lọc lượt trả là ngày trả. |
| 5. O01 cùng kỳ cho 95.000 đồng doanh thu | 0:40 | Đọc phép tính trên bộ mẫu A. Hai chiếc bán sau chiết khấu thu 190.000 đồng, hoàn một chiếc giảm 95.000 đồng và giảm 60.000 đồng giá vốn. |
| 6. SQL tính lại từ các bảng sạch | 0:45 | Chỉ hai nhánh tính. TC14 làm lệch bản sao kết quả ứng dụng thành 96.000 đồng. SQL 95.000 đồng, chênh +1.000 đồng, báo Không khớp. |
| 7. Tháng 2 dẫn đầu về doanh thu và lợi nhuận | 0:45 | Phát hiện 1 và 5. Doanh thu tháng 2 đạt 153.216.500 đồng. Tháng 3 đứng sau tháng 1 về doanh thu nhưng đứng trước về lợi nhuận nhờ giá vốn ròng thấp hơn. |
| 8. Đồ bếp và Miền Trung dẫn đầu theo hai lát cắt | 0:35 | Phát hiện 2 và 3. Đồ bếp dẫn doanh thu và lợi nhuận gộp. Miền Trung đứng đầu doanh thu theo khu vực. |
| 9. Khoản hoàn trả cao nhất vào tháng 2 | 0:40 | Phát hiện 4. Chỉ ba khoản giảm theo tháng. Đối chiếu với O01 trả khác tháng để giải thích tháng trả có 0 đơn. |
| 10. Kiểm chứng và giới hạn | 0:30 | Nêu 16/16 TC, 53/53 pytest, 55 dòng đối soát bộ chính và giới hạn của dữ liệu giả lập. Các quy ước đề xuất cần giảng viên xác nhận. |
| 11. Demo theo bốn bước | 3:00 | Dùng [kịch bản demo](demo_script.md) để chạy bộ chính, O01 cùng kỳ, O01 trả khác kỳ và đối soát TC14. |

Nguồn số liệu của bộ chính nằm trong [báo cáo phân tích](../docs/analysis.md). Công thức và phạm vi của O01 nằm trong [quy tắc nghiệp vụ](../docs/business_rules.md). Kết quả kiểm thử và môi trường thử bản clone nằm trong [minh chứng TC01–TC16](../evidence/prompt11/summary.json) và [minh chứng tái lập](../evidence/prompt12/clean_run.json).
