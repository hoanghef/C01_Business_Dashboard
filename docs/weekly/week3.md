# Báo cáo tuần 3 — KPI, dashboard và phân tích

Báo cáo hồi cứu theo nhóm công việc tuần 3 trong kế hoạch. Các mục dưới đây được xác nhận bằng commit và minh chứng, chưa xác nhận lịch làm việc của từng thành viên.

| Công việc | Kết quả có thể xác nhận |
| --- | --- |
| KPI lợi nhuận và số đơn | `a7d96f7` triển khai KPI giá vốn ròng, lợi nhuận gộp và số đơn. TC09–TC10 xác nhận O01 và cách đếm lại số đơn khi chọn nhiều danh mục. [Minh chứng](../../evidence/prompt07_kpis.json) |
| Dashboard và bộ lọc | `772e9f7` bổ sung Streamlit và biểu đồ. TC11 lọc tháng 1 khớp SQL độc lập. TC12 hiển thị kỳ trống. [Minh chứng AppTest](../../evidence/prompt08_dashboard.json) |
| Đối soát độc lập | `94b5f6e` bổ sung SQL từ bảng sạch và bảng truy vết. Bộ chính khớp 55 dòng. TC14 phát hiện sai lệch cố ý +1.000 đồng và bản gốc so lại khớp. [Minh chứng](../../evidence/prompt09_reconciliation.json) |
| Báo cáo nghiệp vụ | `ba81a03` bổ sung năm câu hỏi và cùng quy tắc kết luận cho dashboard và Markdown. TC15 xác nhận xếp hạng khu vực, TC16 xác nhận cảnh báo thiếu giá vốn ở UI và báo cáo. [Báo cáo](../analysis.md) · [Minh chứng](../../evidence/prompt10_analysis.json) |

Kết thúc nhóm công việc này, kiểm thử theo chặng có 53 ca pytest đạt. Việc đối chiếu toàn bộ ca trên cùng một phiên bản được ghi ở báo cáo tuần 4. Các quy ước đề xuất vẫn theo dõi trong [quy tắc nghiệp vụ](../business_rules.md).

- Ngày thực hiện, đóng góp thành viên và phản hồi của giảng viên — nhóm bổ sung từ hồ sơ thực tế.
