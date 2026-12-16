# Goal cho Bob Volman 3.5 trên XAUUSD

Một bộ BB/PS/SB/PB và một chính sách dời SL theo tipping point chạy trên mọi khung 1m–1d. R chỉ dùng để đo kết quả và đặt TP; **không dùng R để kích hoạt dời SL**. Đánh giá từng khung riêng vì tín hiệu có thể chồng lên cùng một biến động giá.

## Mốc hiện tại

Backtest CSV 2024-01-01 đến 2026-12-08, lệnh đã đóng, sau spread cấu hình $0,26/oz. 30m–4h được tổng hợp từ nến 15m đầy đủ. 1m chưa có archive đủ dài.

| Khung | Lệnh | Thắng / thua | Tổng R | R/lệnh | Profit factor |
|---|---:|---:|---:|---:|---:|
| 5m | 323 | 118 / 205 | +31,17R | +0,096R | 1,19 |
| 15m | 164 | 61 / 103 | +32,31R | +0,197R | 1,39 |
| 30m | 47 | 15 / 32 | +2,98R | +0,063R | 1,11 |
| 1h | 9 | 2 / 7 | −1,20R | −0,134R | 0,72 |
| 4h | 5 | 5 / 0 | +9,10R | +1,820R | Chưa xác định |
| 1d | 0 | 0 / 0 | 0R | — | — |

## Tiêu chí đánh giá phiên bản tiếp theo

1. **Tần suất:** hướng tới ít nhất 8 lệnh/tháng trên 5m và 6 lệnh/tháng trên 15m, nhưng không nới bộ lọc chỉ để đạt số lượng. Với các khung còn dưới 50 lệnh, trước tiên phải tích lũy mẫu đủ lớn; 1m cần dữ liệu lịch sử đúng khung.
2. **Hiệu quả sau chi phí:** R trung bình ít nhất +0,15/lệnh và profit factor ít nhất 1,30 trên từng khung có từ 50 lệnh. Kết quả dương trong mỗi giai đoạn 12 tháng; hiện 5m và 15m năm 2024 còn âm.
3. **Dữ liệu ngoài mẫu:** theo dõi từ sau 2026-12-08 ít nhất 6 tháng và 50 lệnh đóng trên khung cần kết luận. Báo lệnh mới, lệnh bị thay thế, R từng năm, drawdown theo thời gian thoát và lệnh chồng nhau.
4. **Khớp lệnh:** nến đúng khung, entry tại open nến kế; kiểm tra spread gấp đôi và trượt giá thực tế khi có dữ liệu. Không dùng các lệnh +7–10R do nến 15m/30m bị cắt cụt làm bằng chứng.

Các goal là tiêu chí nghiên cứu, không phải cam kết lợi nhuận. [Báo cáo bản 3.5.3 và cách tái chạy](volman-3.5.3.md); [bản 3.5.2](volman-unified.md) là mốc cũ.
