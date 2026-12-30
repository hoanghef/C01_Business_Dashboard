# Phân tích hoạt động kinh doanh C01

**Bộ dữ liệu.** c01-synthetic-v1 (seed 42).

**Phạm vi áp dụng cho các câu hỏi.** Từ 2026-01-01 đến 2026-03-31, tính cả hai đầu ngày. Danh mục tất cả. Khu vực tất cả.

| Doanh thu thuần (VND) | Giá vốn ròng (VND) | Lợi nhuận gộp (VND) | Số đơn hoàn thành |
| --- | --- | --- | --- |
| 444.721.500 | 307.231.050 | 137.490.450 | 90 |

## 1. Doanh thu thuần cao nhất ở tháng nào và biến động ra sao?

Cộng tiền bán sau chiết khấu và tiền hoàn có dấu theo tháng của ngày sự kiện. Mức thay đổi là doanh thu tháng đang xem trừ tháng liền trước.

| Tháng | Doanh thu thuần (VND) | Thay đổi (VND) |
| --- | --- | --- |
| 2026-01 | 148.983.500 | — |
| 2026-02 | 153.216.500 | +4.233.000 |
| 2026-03 | 142.521.500 | -10.695.000 |

Tháng dẫn đầu là 2026-02, đạt **153.216.500 đồng**. So với tháng liền trước trong bộ lọc, mức thay đổi lần lượt là 2026-02 +4.233.000 đồng, 2026-03 -10.695.000 đồng.

**Giới hạn.** Tháng có dữ liệu được xét dẫn đầu. Tháng trống có giá trị 0 trong bảng. Khi lọc lẻ ngày, tháng đầu hoặc cuối có thể chỉ gồm một phần tháng.

## 2. Danh mục nào dẫn đầu doanh thu và lợi nhuận gộp?

Tổng hợp theo danh mục của dòng bán gốc. Lợi nhuận gộp bằng doanh thu thuần trừ giá vốn ròng trong cùng danh mục.

| Danh mục | Doanh thu thuần (VND) | Giá vốn ròng (VND) | Lợi nhuận gộp (VND) |
| --- | --- | --- | --- |
| Đồ bếp | 148.462.000 | 103.191.150 | 45.270.850 |
| Điện gia dụng | 127.131.500 | 87.850.550 | 39.280.950 |
| Văn phòng phẩm | 88.444.000 | 60.606.700 | 27.837.300 |
| Đồ gia dụng | 80.684.000 | 55.582.650 | 25.101.350 |

Đồ bếp dẫn đầu doanh thu thuần với **148.462.000 đồng**. Đồ bếp dẫn đầu lợi nhuận gộp với **45.270.850 đồng**.

**Giới hạn.** Đây là số tuyệt đối của bộ giả lập. Một nhóm có thể giữ lợi nhuận đã biết dù phạm vi rộng hơn thiếu giá vốn.

## 3. Khu vực nào có doanh thu thuần cao nhất?

Doanh thu thuần = tổng tiền bán sau chiết khấu − tổng tiền hoàn, nhóm theo khu vực của đơn gốc và lọc theo ngày sự kiện.

| Khu vực | Doanh thu thuần (VND) |
| --- | --- |
| Miền Trung | 156.565.000 |
| Miền Nam | 144.841.000 |
| Miền Bắc | 143.315.500 |

Miền Trung dẫn đầu với **156.565.000 đồng**, cao hơn Miền Nam (144.841.000 đồng).

**Giới hạn.** Thứ hạng phản ánh dữ liệu giả lập trong phạm vi lọc, chưa tính quy mô thị trường hoặc dân số từng khu vực.

## 4. Hoàn trả làm giảm doanh thu từng tháng bao nhiêu?

Cộng SALE sau chiết khấu và lấy độ lớn của tổng RETURN trong từng tháng. Doanh thu thuần bằng tiền bán trừ khoản hoàn.

| Tháng | Tiền bán (VND) | Khoản hoàn (VND) | Doanh thu thuần (VND) |
| --- | --- | --- | --- |
| 2026-01 | 155.106.500 | 6.123.000 | 148.983.500 |
| 2026-02 | 164.846.250 | 11.629.750 | 153.216.500 |
| 2026-03 | 146.880.500 | 4.359.000 | 142.521.500 |

Do hoàn trả, doanh thu tháng 2026-01 giảm 6.123.000 đồng, tháng 2026-02 giảm 11.629.750 đồng, tháng 2026-03 giảm 4.359.000 đồng.

**Giới hạn.** Hoàn trả được ghi vào ngày trả. Tháng bán của đơn gốc có thể nằm ngoài kỳ lọc hiện tại.

## 5. Thứ hạng doanh thu và lợi nhuận theo tháng có giống nhau?

Xếp riêng theo doanh thu thuần và lợi nhuận gộp giảm dần. Giá trị bằng nhau cùng hạng. Chỉ xếp các tháng có sự kiện và chỉ xếp lợi nhuận khi đủ giá vốn cho phạm vi lọc.

| Tháng | Hạng doanh thu | Doanh thu thuần (VND) | Giá vốn ròng (VND) | Lợi nhuận gộp (VND) | Hạng lợi nhuận |
| --- | --- | --- | --- | --- | --- |
| 2026-01 | 2 | 148.983.500 | 107.050.850 | 41.932.650 | 3 |
| 2026-02 | 1 | 153.216.500 | 101.799.850 | 51.416.650 | 1 |
| 2026-03 | 3 | 142.521.500 | 98.380.350 | 44.141.150 | 2 |

Thứ hạng doanh thu thuần và lợi nhuận gộp theo tháng khác nhau. So với 2026-01, tháng 2026-03 có doanh thu thấp hơn 6.462.000 đồng, giá vốn ròng thấp hơn 8.670.500 đồng và lợi nhuận cao hơn 2.208.500 đồng. Danh mục dẫn đầu doanh thu ở tháng 2026-01 là Đồ bếp (47.468.250 đồng), tháng 2026-02 là Đồ bếp (54.878.000 đồng), tháng 2026-03 là Điện gia dụng (48.539.000 đồng).

**Giới hạn.** Bảng cơ cấu bên dưới chỉ mô tả đóng góp doanh thu của từng danh mục. Số liệu không đủ để quy sự chênh lệch lợi nhuận cho riêng một danh mục hoặc suy ra xu hướng thực tế.

**Doanh thu thuần theo danh mục và tháng (VND)**

| Tháng | Văn phòng phẩm | Điện gia dụng | Đồ bếp | Đồ gia dụng |
| --- | --- | --- | --- | --- |
| 2026-01 | 41.671.250 | 24.492.250 | 47.468.250 | 35.351.750 |
| 2026-02 | 31.540.250 | 54.100.250 | 54.878.000 | 12.698.000 |
| 2026-03 | 15.232.500 | 48.539.000 | 46.115.750 | 32.634.250 |

## Minh họa cho câu 4 — O01 trả khác tháng

Bộ mẫu `o01_tra_khac_thang` được nạp riêng. Phạm vi chỉ gồm đơn O01, cả tháng bán và tháng trả.

| Ngày sự kiện | Mã sự kiện | Doanh thu (VND) |
| --- | --- | --- |
| 2026-01-10 | SALE:L01 | 190.000 |
| 2026-02-05 | RETURN:R01 | -95.000 |

Tháng bán ghi tiền bán sau chiết khấu. Tháng trả ghi khoản hoàn có dấu âm vào ngày trả. Bảng này minh họa cách ghi nhận và nằm ngoài số liệu tổng hợp của bộ chính.
