# Câu hỏi bảo vệ C01

| # | Câu hỏi | Trả lời ngắn |
| --- | --- | --- |
| 1 | Vì sao lấy dòng hàng làm đơn vị tính? | Một đơn có thể chứa nhiều sản phẩm, danh mục, đơn giá và giá vốn. Dòng hàng giữ đủ thông tin để tính và truy vết. |
| 2 | Vì sao không cộng số đơn của từng danh mục? | Cùng một đơn có thể nằm trong hai danh mục. Tính lại số mã đơn duy nhất từ SALE trên phạm vi tổng. |
| 3 | Khoản hoàn sang tháng sau đi vào tháng nào? | Ngày trả là ngày sự kiện của RETURN. O01 ghi doanh thu 190.000 đồng ở tháng 1 và −95.000 đồng ở tháng 2. |
| 4 | Kỳ chỉ có hoàn trả có thể âm không? | Có. Tiền hoàn và giá vốn hoàn đều ghi dấu âm, còn số đơn hoàn thành bằng 0. |
| 5 | Có hai lượt trả cùng dòng thì làm sao tránh nhân doanh thu? | Tạo một SALE từ dòng gốc và hai RETURN từ hai lượt trả, sau đó ghép dọc. Ghép ngang sẽ lặp dòng bán cho từng lượt trả. |
| 6 | Vì sao `SUM(DISTINCT ...)` không giải quyết lỗi nhân dòng? | Hai dòng bán hợp lệ có thể có cùng số tiền. DISTINCT theo số tiền sẽ loại nhầm một dòng. |
| 7 | `cost` trống khác `cost = 0` thế nào? | Trống là chưa biết. Phạm vi có sự kiện đó vẫn công bố doanh thu và số đơn, đồng thời để trống giá vốn và lợi nhuận. 0 là giá vốn đã biết. |
| 8 | Giá vốn của hàng trả lấy ở đâu? | Lấy số lượng của đúng lượt trả nhân giá vốn mỗi đơn vị trên dòng gốc, ghi giảm vào ngày trả. |
| 9 | Xử lý đơn hủy như thế nào? | Giữ đơn hợp lệ trong bảng quan hệ để truy vết. Các sự kiện bán chỉ lấy đơn hoàn thành. |
| 10 | Hai đầu ngày lọc có được tính không? | Có. Ngày lọc dùng ngày sự kiện, danh mục lấy theo sản phẩm gốc và khu vực lấy từ đơn gốc. |
| 11 | SQL đối soát độc lập ở điểm nào? | SQL dựng lại bán và trả từ các bảng sạch, áp dụng cùng bộ lọc và tính lại KPI. Một lỗi tạo `fact_events` có thể lộ ra khi so hai nhánh. |
| 12 | Vì sao TC14 đạt dù báo Không khớp? | Ca này cố tình tăng 1.000 đồng ở bản sao kết quả ứng dụng. Phát hiện đúng chênh lệch là tiêu chí đạt. Lần so gốc báo Khớp. |
| 13 | Lỗi thiếu cột khác lỗi một dòng ra sao? | Thiếu cột khiến cấu trúc đầu vào bất hợp lệ, nên lần chạy dừng. Dòng sai có thể được cách ly với số dòng nguồn và lý do. |
| 14 | Seed 42 giúp kiểm chứng gì? | Cùng phiên bản công cụ và cùng seed tạo lại cùng CSV. Manifest lưu checksum để đối chiếu. |
| 15 | Có thể dùng kết quả để quyết định kinh doanh thật không? | Bộ giả lập kiểm chứng phương pháp tính và luồng dữ liệu. Kết luận xếp hạng chỉ mô tả bộ dữ liệu và kỳ đã chọn. |

## Tự luyện

1. Tính tay bốn KPI O01 rồi giải thích chúng với bảng SALE và RETURN.
2. Chọn Đồ bếp và Miền Trung trong tháng 2, sau đó truy vết một dòng từ dashboard về đơn gốc.
3. Từ `L_ERR_PRODUCT`, tìm tên tệp, số dòng và mã lý do cách ly.
4. Mở tháng chỉ có lượt trả, rồi đổi sang kỳ trống và giải thích sự khác biệt giữa các thẻ.
5. Chỉ hai phần `altered` và `rerun` của TC14, đọc dấu và đơn vị của sai lệch.
