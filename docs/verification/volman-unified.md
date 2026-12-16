# Bob Volman 3.5.2: cùng quy tắc trên mọi khung

Đây là kết quả lịch sử của bản 3.5.2. [Bản 3.5.3 và số liệu sau sửa SB](volman-3.5.3.md) được báo riêng để tránh trộn hai thuật toán.

Kiểm tra ngày 2026-12-16. Bốn mẫu BB, PS, SB và PB của XAUUSD được xét bằng cùng một thuật toán trên 1m, 5m, 15m, 30m, 1h, 4h và 1d. Chúng dùng EMA20, bộ lọc xu hướng D1, nến phá, khoảng trống tới cản và spread như nhau. PB chỉ được xét sau BB/PS/SB. Các mẫu là bản mã hóa định lượng từ ý tưởng của Volman, không tái tạo toàn bộ nhận định bằng mắt trong sách.

[Đối chiếu bằng bốn biểu đồ nến thật](volman-pattern-visual-audit.md) cho thấy BB/SB là bản lượng hóa từ hai setup trong sách 2011; PS/PB là biến thể do dự án đặt tên.

Entry tham chiếu nằm ở open nến kế sau khi nến phá đóng xác nhận, với gap từ close nến tín hiệu tối đa 0,5 ATR. Vị trí open so với biên setup được hiển thị, kể cả khi giá hồi nhẹ vào trong biên. [Nghiên cứu điểm vào](volman-entry.md) giải thích lựa chọn này và các biến thể đã thử. Từ bản 3.5.1, hạn entry và thời điểm xác nhận dùng thời gian của nến kế thực tế khi qua khoảng nghỉ phiên 4h.

## Dời SL theo tipping point

- SL ban đầu nằm ngoài cực trị cụm tạo tín hiệu, tối thiểu 0,95 ATR từ giá đóng nến tín hiệu.
- Với lệnh mua, sau khi một đáy hồi mới được xác nhận bằng hai nến hai bên, nến đóng vượt đỉnh trước nhịp hồi thì SL mới nằm dưới đáy đó 0,12 ATR. Lệnh bán dùng đỉnh hồi và phá đáy đối xứng.
- Khi có dấu hiệu đảo chiều, chỉ dùng pivot đảo chiều đã xác nhận để siết SL. Nhánh Volman không dùng đường trendline của setup khác để kích hoạt dời SL; cũng không siết theo cụm nến tiếp diễn hoặc Doji đơn thuần.
- SL mới chỉ hiệu lực từ nến sau, chỉ được siết chặt hơn và phải nằm phía sau giá đóng. Không có mốc +R hay quy tắc tự động dời về hòa vốn. SL có thể trùng vùng entry nếu đó thực sự là tipping point mới.

Quy tắc này dựa trên [chương 14 của Bob Volman, *Tipping Point Technique*](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf#page=256). Tác giả phân biệt điểm vô hiệu của cấu trúc với mức hòa vốn kế toán và chỉ ra rằng một cú hồi kiểm tra lại vùng phá là bình thường. Ngưỡng pivot, đệm ATR và điều kiện phá cực trị ở trên là cách lượng hóa của dự án, cần kiểm chứng thêm trên dữ liệu tương lai.

## Kiểm tra dữ liệu và kết quả

CSV XAUUSD 5m/15m trong `.team/data` bắt đầu trước năm 2024 và kết thúc ngày 2026-12-08; 2026 chưa đủ năm. Khung 30m, 1h, 4h dùng các nhóm 15m đầy đủ; 1d dùng nhóm theo ngày. Nến 4h đầy đủ có thể cách nhau 8 giờ qua khoảng nghỉ phiên 16:00–00:00 UTC; khoảng trống cuối tuần vẫn bị loại khỏi cửa sổ mẫu. Nến lệch lưới và open nến kế cách close nến phá hơn 0,5 ATR bị loại. Chỉ tính lệnh đã đóng, sau spread cấu hình $0,26/oz; chưa có bid/ask hay trượt giá thực tế. Các khung có thể cùng phản ánh một biến động, nên không cộng chúng thành danh mục.

| Khung | Năm | Lệnh | Thắng / thua | Tổng R sau spread |
|---|---:|---:|---:|---:|
| 5m | 2024 | 89 | 31 / 58 | −2,11R |
| 5m | 2025 | 142 | 54 / 88 | +17,89R |
| 5m | 2026 đến 08/12 | 92 | 33 / 59 | +15,38R |
| **5m** | **Tổng** | **323** | **118 / 205** | **+31,17R** |
| 15m | 2024 | 57 | 17 / 40 | −6,44R |
| 15m | 2025 | 61 | 25 / 36 | +17,68R |
| 15m | 2026 đến 08/12 | 46 | 19 / 27 | +21,07R |
| **15m** | **Tổng** | **164** | **61 / 103** | **+32,31R** |
| 30m | 2024 | 9 | 4 / 5 | +4,66R |
| 30m | 2025 | 27 | 7 / 20 | −3,60R |
| 30m | 2026 đến 08/12 | 11 | 4 / 7 | +1,92R |
| **30m** | **Tổng** | **47** | **15 / 32** | **+2,98R** |
| 1h | 2024–2026 | 9 | 2 / 7 | −1,20R |
| 4h | 2024–2026 | 5 | 5 / 0 | +9,10R |
| 1d | 2024–2026 | 0 | 0 / 0 | 0R |

Khung 1m chưa có CSV lưu trữ đủ dài để đánh giá ba năm. Cùng logic được gọi trên 1m trong test, nhưng spread và các bộ lọc có thể khiến không có entry. 1d cũng được xét nhưng chưa tạo lệnh trong mẫu này. Cỡ mẫu 1h/4h quá nhỏ để suy ra lợi thế. Việc dùng một thuật toán cho mọi khung không bảo đảm cùng tần suất hoặc cùng hiệu quả.

Lệnh dưới đây chỉ tái tạo bảng 3.5.2 khi chạy trên mã ở commit `f08ce50` cùng archive `.team/data`. Trên mã 3.5.3, `--variant baseline` chỉ giới hạn cửa sổ SB còn 2 nến và vẫn dùng bộ nhận diện SB mới; nó **không** tái tạo thuật toán 3.5.2. Chạy từ `backend/`:

```bash
PYTHONPATH=. .venv/bin/python scripts/validate_volman_archive.py --end-year 2026 --symbol XAUUSD --variant baseline --timeframe 15m --pb
```

Thay `15m` bằng `5m`, `30m`, `1h`, `4h` hoặc `1d` để kiểm tra từng khung. `--pb` bật đủ bốn mẫu giống cấu hình XAUUSD hiện hành.
