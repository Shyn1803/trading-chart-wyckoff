# Volman 3.5.3: hình học SB và backtest sau sửa

Kiểm tra ngày 2026-12-17. Bản 3.5.3 giữ một thuật toán BB/PS/SB/PBP trên mọi khung; khóa nội bộ `PB` vẫn dùng để tương thích dữ liệu cũ. BB và SB là bản lượng hóa từ ý tưởng Volman; PS và PBP là biến thể của dự án. [Báo cáo nghiên cứu 76 tài liệu](../../research/nhat-hoai-trader/SYNTHESIS_76.md) đối chiếu entry, SL, TP với sách và các slide. [Ảnh bốn mẫu trên nến XAUUSD 15m thật](volman-pattern-visual-audit.md) cho thấy biên mẫu, EMA20, giá entry và chuỗi 1/F/2 của SB.

[Atlas HTML các mô hình giả định](../../frontend/public/volman-models.html) đánh dấu nơi giá tương tác EMA20 trong từng mẫu, đồng thời phân biệt block nén BB với cụm hồi PS và chuỗi sự kiện SB/PBP. EMA20 dùng để đọc hướng và áp lực; biên của chính mẫu mới là mức kích hoạt. Bộ lọc BB hiện dùng độ rộng hộp, số lần gần biên và bốn nến cuối; nó chưa kiểm tra đầy đủ độ chồng lấn của nhiều nến hoặc độ rõ của cả hai biên như người đọc biểu đồ. Vì thế ảnh nến thật xác nhận hình học do code tính, chưa chứng minh mọi BB được chọn đều là block chất lượng theo sách.

[Trang đối chiếu chart XAUUSD thật](../../frontend/public/volman-real-chart.html) bổ sung sáu cửa sổ nến 15m lấy từ archive. Ví dụ BB 18/04/2024 được code nhận nhưng cụm cuối lùi về EMA thay vì giữ sát biên; đây là ứng viên cần xem lại, không được dùng như ảnh mẫu của BB đẹp. Nhận xét này chưa được chuyển thành bộ lọc giao dịch hoặc tính lại backtest.

## Điều đã sửa

- SB phải có lần phá đầu qua cực trị nến trước, sau đó có nến thất bại đi ngược và đóng trở lại, rồi lần phá thứ hai sau 2–6 nến. Nhờ vậy hai pivot hồi gần nhau đơn thuần không còn được gắn nhãn SB.
- BB trả về hình học của cả block 12 nến và phần nén 4 nến cuối. Chart vẽ đúng hai vùng đó và đánh dấu 1/F/2 của SB. Khi chọn kế hoạch Volman, chart ẩn đường trendline tổng quát để đường đó không bị hiểu nhầm là biên setup.
- Giao diện ghi `PBP · Pattern Break Pullback · biến thể`. Nội bộ vẫn dùng khóa `PB` để không đổi dữ liệu tín hiệu đã lưu.
- Dời SL Volman vẫn chỉ theo swing hồi và tipping point đã xác nhận, hiệu lực từ nến sau. Không có ngưỡng +R để kích hoạt dời SL.

## Kết quả backtest

Archive XAUUSD 5m/15m kết thúc ngày 2026-12-08; năm 2026 chưa đủ năm. Khung lớn được tổng hợp từ 15m đầy đủ. Chỉ tính lệnh đã đóng; spread giả định $0,26/oz. Khi SL và TP cùng nằm trong một nến, mô phỏng cho SL trước. Không có bid/ask, trượt giá hoặc dữ liệu tick để xác nhận thứ tự khớp intrabar. Các năm này đã được dùng trong lúc phát triển, nên kết quả không phải kiểm định ngoài mẫu. Không cộng các khung thành một danh mục vì chúng có thể cùng phản ánh một biến động.

| Khung | Năm | Lệnh | Thắng / thua | Tổng R sau spread |
| --- | ---: | ---: | ---: | ---: |
| 5m | 2024 | 93 | 32 / 61 | −4,22R |
| 5m | 2025 | 143 | 55 / 88 | +15,28R |
| 5m | 2026 đến 08/12 | 96 | 32 / 64 | +8,81R |
| **5m** | **Tổng** | **332** | **119 / 213** | **+19,87R** |
| 15m | 2024 | 57 | 16 / 41 | −8,34R |
| 15m | 2025 | 63 | 25 / 38 | +13,55R |
| 15m | 2026 đến 08/12 | 47 | 20 / 27 | +24,61R |
| **15m** | **Tổng** | **167** | **61 / 106** | **+29,82R** |
| 30m | 2024 | 10 | 4 / 6 | +3,69R |
| 30m | 2025 | 30 | 8 / 22 | −2,60R |
| 30m | 2026 đến 08/12 | 12 | 4 / 8 | +0,92R |
| **30m** | **Tổng** | **52** | **16 / 36** | **+2,00R** |
| 1h | 2024–2026 | 10 | 3 / 7 | +1,92R |
| 4h | 2024–2026 | 5 | 5 / 0 | +9,10R |
| 1d | 2024–2026 | 0 | 0 / 0 | 0R |

So với [bản 3.5.2](volman-unified.md), 5m tăng 323 → 332 lệnh nhưng tổng giảm +31,17 → +19,87R; 15m tăng 164 → 167 lệnh nhưng tổng giảm +32,31 → +29,82R; 30m tăng 47 → 52 lệnh nhưng tổng giảm +2,98 → +2,00R. Sửa này làm nhận diện SB sát định nghĩa hơn; **không cải thiện lợi nhuận trên archive đã thử**. Mẫu 2024 của 5m và 15m vẫn âm. Cỡ mẫu 1h/4h quá nhỏ để suy ra lợi thế; 1d không phát sinh lệnh.

Riêng SB của bản mới: 5m có 80 lệnh, 27 thắng, **−13,44R**; 15m có 38 lệnh, 15 thắng, **+13,32R**; 30m có 13 lệnh, 3 thắng, **−2,80R**. Khác biệt này cần nghiên cứu điều kiện bối cảnh và chất lượng phá mức trên cùng một bộ quy tắc, thay vì bật tắt SB riêng theo khung chỉ vì kết quả lịch sử.

Lệnh vẫn vào tại open nến kế sau nến phá đóng xác nhận, với bộ lọc gap và spread hiện hành. Đây là lựa chọn có thể kiểm tra bằng OHLC; sách mô tả kích hoạt ở mức phá của mẫu. SL ban đầu vẫn có sàn khoảng cách 0,95 ATR và TP mục tiêu 1,8R/3R theo quy tắc dự án. [Đối chiếu nguồn](../../research/nhat-hoai-trader/SYNTHESIS_76.md) chỉ ra những tham số đó là giả thuyết của dự án, chưa phải quy tắc gốc áp cho vàng.

Tái chạy từ thư mục gốc:

```bash
PYTHONPATH=backend backend/.venv/bin/python backend/scripts/validate_volman_archive.py --end-year 2026 --symbol XAUUSD --variant current --timeframe 15m --pb
```

Thay `15m` bằng `5m`, `30m`, `1h`, `4h`, `1d` cho từng khung. Khung 1m chưa có archive đủ dài để báo ba năm.
