# Bob Volman Crown-3: kiểm tra tích hợp và dữ liệu

Ngày kiểm tra: 2026-12-16. Đây là bản chuyển thể có quy tắc định lượng của ba mẫu BB (Block Break), PS (Pullback Squeeze) và SB (Second Break), không phải việc sao chép đầy đủ cách giao dịch tùy ngữ cảnh trong sách. Chỉ tạo tín hiệu trên khung từ 5m; 1m vẫn tắt vì mẫu nghiên cứu ngắn trước đó không cho thấy kết quả đủ tốt.

[Ảnh kiểm tra giao diện XAUUSD 30m, chọn tín hiệu Pullback Squeeze](../screenshots/volman-crown3.png): đường EMA20, hộp nén, biên phá và bảng bằng chứng hiển thị cùng tín hiệu. Trình duyệt không báo lỗi JavaScript khi chọn lệnh.

## Quy tắc đang chạy

- D1 cùng hướng; EMA20 dốc ít nhất 0,13 ATR trong 5 nến, nằm đúng bên EMA50 và EMA50 không dốc mạnh ngược chiều.
- Nến phá đóng dứt khoát: thân ít nhất 0,40 ATR, đóng sát cực trị, râu ngược không quá 30% biên nến; giá không cách EMA20 quá 1,75 ATR.
- BB dùng hộp 12 nến và 4 nến nén cuối; PS dùng 3 nến nén tại EMA20; SB dùng hai chân hồi với chân thứ hai trong 2 nến cuối.
- Cản S/R kế tiếp cách ít nhất 1,8 ATR; SL ngoài cực trị cấu trúc với sàn 0,95 ATR; TP 1,8R cho Forex/Chỉ số và 3R cho các nhóm khác. Giá tham chiếu vào lệnh là open nến kế tiếp; R đã trừ spread cấu hình từng mã.
- Cả 12 nến hình thành mẫu và nến vào kế tiếp phải thuộc chuỗi nến đúng độ dài khung. Gap từ close nến phá tới open nến vào không quá 0,5 ATR. Điều kiện này chặn nến lịch sử bị cắt cụt hoặc xen vào không đúng khung.

## Phát hiện về chất lượng nến

Trong DB cục bộ, một số hàng XAUUSD 15m/30m không phải nến đầy đủ: nến kế tiếp cách nến tín hiệu chỉ 1–76 giây, kèm chênh lệch open lớn. Ví dụ tín hiệu 15m lúc 2026-12-04 05:15 UTC có nến kế ở +76 giây; phép mô phỏng cũ tính **+10,82R** mặc dù TP dự kiến là 3R. Tín hiệu 30m lúc 2026-11-19 20:30 UTC có nến kế ở +23 giây và tính **+7,45R**. Hai kết quả này không thể dùng để đánh giá lợi thế của setup trên các nến đúng khung.

Đầu vào lịch sử Deriv nay bỏ hàng có `epoch` lệch lưới thời gian. Những hàng cũ trong DB được giữ nguyên để tránh sửa dữ liệu người dùng; bộ Volman tự bỏ qua cửa sổ có nến lệch. Đây là sửa tính hợp lệ dữ liệu, không phải cải thiện lợi nhuận.

## Kết quả kiểm tra

| Bộ dữ liệu / quy tắc | Lệnh đóng | Thắng | Tổng R sau spread |
|---|---:|---:|---:|
| DB gần đây, trước lọc nến lệch | 43 | 22 | +39,91R |
| DB gần đây, sau lọc nến lệch khi đọc cache và tại entry | 30 | 14 | +10,95R |
| CSV XAUUSD 15m năm 2024, sau lọc | 36 | — | −6,88R |
| CSV XAUUSD 15m năm 2025, sau lọc | 35 | — | +18,27R |
| CSV EURUSD 15m năm 2024–2025, sau lọc | 13 | 4 | −5,25R |

DB gần đây gồm 82 chuỗi hợp lệ, 60.991 nến còn lại sau khi bỏ hàng Deriv lệch lưới thời gian, có 5m–1d và đủ dữ liệu D1; nhiều chuỗi cùng thời gian/tài sản nên không độc lập. Hàng "trước lọc" được đo trên 63.362 nến gốc. CSV lưu trong `.team/data` được đánh giá theo các cửa sổ có phần khởi động và phần đuôi, mỗi tín hiệu chỉ đếm một lần ở phần giữa. Nguồn CSV có thể khác feed live. Chỉ tính các lệnh mô phỏng đã đóng; chưa có bid/ask thực, trượt giá hay kiểm chứng giao dịch tài khoản.

Các biến thể để tăng tần suất đã được thử trên DB gần đây: hạ khoảng trống S/R xuống 1,2–1,5 ATR; nén PS 2–5 nến; hộp BB 8–14 nến; chân SB thứ hai 3–4 nến. Chúng thêm ít lệnh và các lệnh mới ở phần dữ liệu muộn chủ yếu lỗ, nên **không bật trong tín hiệu live**. Trên CSV cũ, kéo dài chân SB tăng nhẹ R của XAUUSD 2025 nhưng làm EURUSD kém hơn và không sửa được XAUUSD 2024 âm.

**Kết luận sử dụng:** Crown-3 đang ở trạng thái thử nghiệm. Kết quả +R gần đây không chứng minh có lợi thế ổn định; không nên tăng số lệnh bằng cách nới ngưỡng trên cùng dữ liệu đã dùng để chọn ngưỡng. Cần thêm dữ liệu tương lai đúng nguồn, kiểm tra theo từng mã/khung và chi phí khớp lệnh trước khi thay đổi điều kiện vào lệnh.

Các phép thử có thể chạy lại trong thư mục `backend/` bằng `PYTHONPATH=. .venv/bin/python scripts/study_volman_variants.py --family sb` (cũng hỗ trợ `room`, `ps`, `bb`) và `PYTHONPATH=. .venv/bin/python scripts/validate_volman_archive.py`.
