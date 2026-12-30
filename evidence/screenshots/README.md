# Minh chứng trình diễn C01

Các ảnh chụp từ ứng dụng Streamlit chạy trên localhost bằng Chrome 159.0.8154.113, tự động thao tác bằng Playwright. Mã ứng dụng khi chạy ở SHA `fb2f15240744b11b75495db4a6ea88df76b3c2bc`. Bộ chính `c01-synthetic-v1` dùng seed 42. Hai bộ O01 lấy CSV đã commit từ [thư mục bộ mẫu](../../data/fixtures/) và được nạp riêng vào các thư mục tạm.

| Ảnh Chrome | Dữ liệu và bộ lọc | Kết quả cần đọc |
| --- | --- | --- |
| [Bộ chính sau lọc](prompt13-main-filter.png) | Bộ chính, 01–28/02/2026, Đồ bếp, Miền Trung | 23.799.750 đồng doanh thu, 14.786.050 đồng giá vốn, 9.013.700 đồng lợi nhuận, 9 đơn. |
| [Bảng chi tiết sau lọc](prompt13-main-events.png) | Cùng bộ lọc như ảnh trên, cuộn đến bảng sự kiện | Dòng đầu `SALE:L068`, đơn `O023`, ngày 03/02/2026, 988.000 đồng. AppTest đếm đủ 12 hàng trong bảng. |
| [O01 cùng kỳ](prompt13-o01.png) | `a_o01_cung_thang`, 01/01–31/03/2026, Điện gia dụng, Miền Bắc. Cả hai sự kiện trong tháng 1. | 95.000 đồng doanh thu, 60.000 đồng giá vốn, 35.000 đồng lợi nhuận, 1 đơn. |
| [O01 chỉ có hoàn trả](prompt13-o01-return.png) | `o01_tra_khac_thang`, 01–28/02/2026, Điện gia dụng, Miền Bắc | −95.000 đồng doanh thu, −60.000 đồng giá vốn, −35.000 đồng lợi nhuận, 0 đơn. |
| [Đối soát O01 gốc](prompt13-o01-reconcile.png) | `a_o01_cung_thang`, 01/01–31/03/2026, Điện gia dụng, Miền Bắc. Bật **Chỉ xem dòng không khớp**. | Phạm vi tổng có 5 dòng khớp, 0 không khớp. Giao diện báo không có dòng không khớp. |

[Kết quả AppTest](prompt13-demo-checks.json) ghi KPI và số hàng thực tế ở năm phạm vi. Bộ chính giảm từ 292 sự kiện xuống 12 sau khi lọc. AppTest xác nhận O01 cùng kỳ có đủ `SALE:L01` và `RETURN:R01`, tháng 1 của mẫu trả khác kỳ chỉ có `SALE:L01` và tháng 2 chỉ có `RETURN:R01`.

Đối soát bằng lệnh cho bộ chính có 55 dòng, 0 không khớp. Đối soát tổng O01 cùng kỳ có 5 dòng khớp. Doanh thu, giá vốn, lợi nhuận và số đơn lần lượt là 95.000, 60.000, 35.000 đồng và 1 ở cả hai phía.

Đã chạy lại `tests/test_reconcile.py::test_tc14_copied_kpi_detects_plus_1000_and_original_matches` với kết quả **1 passed**. Trong [kết quả chi tiết TC14](../prompt11/summary.json), mục `cases.TC14.actual.altered` lưu bản sao 96.000 đồng so với SQL 95.000 đồng, sai lệch +1.000 đồng, **Không khớp**. Mục `rerun` lưu kết quả gốc 95.000 đồng ở cả hai phía, **Khớp**. Ảnh Chrome chụp phiên dữ liệu gốc. Xem [lệnh tái lập](../../presentation/demo_script.md).

Lần chạy `src.run_checks` trong Prompt 13 đạt **16/16 ca bắt buộc** và **53/53 ca pytest**. So checksum trước và sau trên 69 tệp dữ liệu nguồn và bộ mẫu, kết quả không đổi. Báo cáo tái tạo với kỳ 01/01–31/03/2026 trùng SHA-256 của [báo cáo đã lưu](../../docs/analysis.md). Kết quả tổng hợp và chi tiết TC14 của lần chạy này nằm trong mục `regression` của [tệp kết quả](prompt13-demo-checks.json).

Tệp PowerPoint được mở trong PowerPoint 16.0 và xuất 11 ảnh xem trước. Các slide được rà dấu tiếng Việt, bố cục, biểu đồ và độ rộng khung chữ. Bản cuối không có khung chữ nào vượt kích thước khi đo trong PowerPoint.
