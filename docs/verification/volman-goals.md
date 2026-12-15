# Goal cho Bob Volman trên XAUUSD

Mốc hiện tại là backtest nến lưu trữ **2024-01-01 đến 2026-12-08**, lệnh đã đóng, đã trừ spread cấu hình $0,26/oz. Mẫu **BB/PS/SB chạy trên 5m**; **BB/PS/SB/PB chạy trên 15m**. Cả hai có dời SL theo cấu trúc và đưa SL về hòa vốn sau spread khi nến đóng đạt +1,5R. Hai khung có thể cùng phản ánh một biến động giá nên không cộng số lệnh hay R thành danh mục.

| Chỉ số | 5m hiện tại | 15m hiện tại | Goal cho phiên bản kế tiếp |
|---|---:|---:|---:|
| Lệnh đã đóng | 202 | 164 | 5m ≥ 8 lệnh/tháng; 15m ≥ 6 lệnh/tháng |
| Tần suất bình quân | ~5,7/tháng | ~4,7/tháng | Đạt mục tiêu trên cùng khoảng thời gian quan sát |
| Thắng / thua | 81 / 121 | 65 / 99 | Theo dõi; không tối ưu tỷ lệ thắng riêng lẻ |
| Tỷ lệ thắng | 40,1% | 39,6% | Theo dõi; kết quả R sau chi phí là tiêu chí chính |
| Tổng R | +18,84R | +32,38R | Dương trong từng giai đoạn 12 tháng tiếp theo |
| R trung bình/lệnh | +0,093R | +0,197R | 5m ≥ +0,15R; 15m ≥ +0,18R sau spread |
| Profit factor | Chưa đo với chính sách SL mới | 1,46 | ≥ 1,30 trên từng khung |
| Drawdown cực đại | Cần đo theo thời gian thoát lệnh | Cần đo theo thời gian thoát lệnh | 5m ≤ 15R; 15m ≤ 12R |

## Điều kiện để chấp nhận thêm setup

1. Thử trên dữ liệu **sau ngày 2026-12-08**, ít nhất 6 tháng và 50 lệnh đã đóng cho từng khung trước khi kết luận. Báo cáo theo từng tháng, từng setup và cả danh mục có xử lý lệnh chồng nhau.
2. Tổng R vẫn dương khi **spread gấp đôi** mức cấu hình; kiểm tra thêm trượt giá thực tế nếu có dữ liệu khớp lệnh. Mọi chỉ số lợi nhuận dùng R sau chi phí.
3. Nến nguồn phải đúng bước thời gian; tín hiệu live xuất hiện tại open nến kế và entry thực tế phải được ghi để so với giá tham chiếu. Không tính kết quả từ nến lệch như các ví dụ +7 đến +10R trước đây.
4. Mọi biến thể tăng số lệnh phải báo số lệnh **mới thực sự được chọn**, số lệnh cũ bị thay thế, R từng năm và drawdown. Không gộp 5m với 15m để làm đẹp kết quả.

**Điểm cần cải thiện trước mắt:** 5m thiếu khoảng +0,057R/lệnh để đạt goal; năm 2024 vẫn âm trên cả hai khung. PB chỉ được bật trên 15m vì thử trên 5m làm R năm 2025 và 2026 giảm. Các goal là tiêu chí đánh giá nghiên cứu, không phải cam kết lợi nhuận.

Số liệu và lệnh chạy lại: [Báo cáo Bob Volman](volman-crown3.md).
