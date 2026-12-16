# Đối chiếu hình học bốn nhãn entry Volman trong dự án

![Bốn tín hiệu thật XAUUSD 15m với EMA20, biên phá và giá mở cửa nến kế](volman-entry-patterns.png)

Ảnh lấy trực tiếp từ CSV XAUUSD 15m và chạy lại `find_signals()` của bản 3.5.3. Vùng xanh là cụm giá được code xét; nền vàng là nến đóng xác nhận; tam giác xanh và đường chấm là **open nến kế**, tức giá entry tham chiếu. Bốn tín hiệu đều có thật trong backtest 2024. [Script dựng ảnh](../../backend/scripts/plot_volman_entry_patterns.py) lưu đúng timestamp để tái tạo.

[Đối chiếu thêm sáu chart thật trong HTML](../../frontend/public/volman-real-chart.html) cho thấy ví dụ BB 18/04/2024 tuy qua detector nhưng buildup cuối không giữ sát biên rõ ràng. Ảnh ở trang này xác minh tọa độ do code trả về, không tự chứng minh chất lượng setup.

Tái tạo từ thư mục gốc sau khi có archive `.team/data/xauusd_15m.csv`: cài `matplotlib` vào môi trường Python backend rồi chạy `PYTHONPATH=backend backend/.venv/bin/python backend/scripts/plot_volman_entry_patterns.py`.

| Nhãn | Tín hiệu UTC | Hình học được kiểm tra |
|---|---|---|
| BB | 2024-04-18 10:15, BUY | Hộp nét đứt cho thấy đủ 12 nến tạo block; 4 nến cuối nén gần EMA20; nến xanh đóng vượt biên. |
| PS | 2024-01-15 06:15, BUY | Ba nến hồi nhỏ gần EMA20; nến xanh đóng trên đỉnh cụm. |
| SB | 2024-01-09 19:30, SELL | Dấu 1/F/2 lần lượt là lần phá đầu, nến thất bại quay lại, rồi lần phá thứ hai sau 2–6 nến. Nến đỏ đóng dưới đáy nến ngay trước. |
| PBP | 2024-01-09 17:30, SELL | Đường hồi đi lên từ đáy xung lực tới nến trước; nến đỏ đóng dưới giá trị đường hồi **tại nến phá** và dưới đáy nến trước. Khóa nội bộ `PB` chỉ giữ để tương thích. |

## Kết luận kiểm tra

Hình bản 3.5.3 khớp các điều kiện định lượng trong code. SB hiện kiểm tra chuỗi phá đầu → thất bại → phá lần hai; bản 3.5.2 chỉ kiểm tra hai pivot. Chart chỉ vẽ trendline của chính mẫu pullback khi có PBP; đường trendline tổng quát tạm ẩn khi chọn một kế hoạch Volman để tránh hiểu nhầm là tín hiệu của mẫu.

Không nên gọi cả bốn nhãn là bốn setup nguyên bản của Bob Volman. [Chương 6 của *Forex Price Action Scalping*](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf#page=44) liệt kê DD, FB, SB, BB, RB, IRB và ARB. BB/SB ở đây là bản lượng hóa từ các ý tưởng đó; **PS và PBP là biến thể của dự án** và đã được ghi rõ trên nhãn. Cả bốn dùng entry ở open nến sau khi đóng xác nhận, khác cách vào ngay lúc phá biên trong sách vì archive OHLC không cho biết đường đi giá intrabar. Vì vậy ảnh xác nhận hình học **của thuật toán hiện tại**, không chứng minh thuật toán sao chép đầy đủ phương pháp Volman.
