# Đối chiếu hình học bốn nhãn entry Volman trong dự án

![Bốn tín hiệu thật XAUUSD 15m với EMA20, biên phá và giá mở cửa nến kế](volman-entry-patterns.png)

Ảnh lấy trực tiếp từ CSV XAUUSD 15m và chạy lại `find_signals()` của bản hiện tại. Vùng xanh là cụm giá được code xét; nền vàng là nến đóng xác nhận; tam giác xanh và đường chấm là **open nến kế**, tức giá entry tham chiếu. Bốn tín hiệu đều có thật trong backtest 2024. [Script dựng ảnh](../../backend/scripts/plot_volman_entry_patterns.py) lưu đúng timestamp để tái tạo.

Tái tạo từ thư mục gốc sau khi có archive `.team/data/xauusd_15m.csv`: cài `matplotlib` vào môi trường Python backend rồi chạy `PYTHONPATH=backend backend/.venv/bin/python backend/scripts/plot_volman_entry_patterns.py`.

| Nhãn | Tín hiệu UTC | Hình học được kiểm tra |
|---|---|---|
| BB | 2024-04-18 10:15, BUY | Biên trên lấy từ 12 nến, 4 nến cuối nén gần EMA20; nến xanh đóng vượt biên. |
| PS | 2024-01-15 06:15, BUY | Ba nến hồi nhỏ gần EMA20; nến xanh đóng trên đỉnh cụm. |
| SB | 2024-01-09 19:30, SELL | Hai đỉnh hồi thấp dần; nến đỏ đóng dưới đáy của **hai nến cuối**. Đường biên giờ chỉ bắt đầu từ hai nến này. |
| PB | 2024-01-09 17:30, SELL | Đường hồi đi lên từ đáy xung lực tới nến trước; nến đỏ đóng dưới giá trị đường hồi **tại nến phá** và dưới đáy nến trước. Chart giờ kéo đường hồi tới nến phá và hiển thị thêm đáy nến trước. |

## Kết luận kiểm tra

Hình sau khi sửa khớp các điều kiện định lượng trong code. Trước khi sửa, chart SB kéo biên phá lùi về nhịp đầu dù ngưỡng lấy từ hai nến cuối; chart PB dừng đường hồi trước nến phá. Hai lỗi này thuộc phần giải thích tín hiệu bằng hình, không thay đổi bộ lọc entry.

Không nên gọi cả bốn nhãn là bốn setup nguyên bản của Bob Volman. [Chương 6 của *Forex Price Action Scalping*](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf#page=44) liệt kê DD, FB, SB, BB, RB, IRB và ARB. BB/SB ở đây là bản lượng hóa từ các ý tưởng đó; **PS và PB là biến thể của dự án** và đã được ghi rõ trên nhãn. Cả bốn dùng entry ở open nến sau khi đóng xác nhận, khác cách vào ngay lúc phá biên trong sách vì archive OHLC không cho biết đường đi giá intrabar. Vì vậy ảnh xác nhận hình học **của thuật toán hiện tại**, không chứng minh thuật toán sao chép đầy đủ phương pháp Volman.
