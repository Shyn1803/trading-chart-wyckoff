# Nghiên cứu điểm vào Bob Volman (16/12/2026)

Các số backtest dưới đây là ảnh chụp bản 3.5.1 để so sánh giả thuyết entry. Các lệnh tái chạy trong trang này chỉ khớp khi dùng mã 3.5.1; tham số `baseline` trên mã hiện tại không phục hồi thuật toán cũ. [Kết quả bản hiện hành](volman-3.5.3.md) dùng bản 3.5.3; [bản 3.5.2](volman-unified.md) là mốc so sánh trước khi sửa SB.

[Ảnh bốn setup thật và phần đối chiếu với code/sách](volman-pattern-visual-audit.md) ghi rõ BB/SB là bản lượng hóa, còn PS/PBP là biến thể của dự án.

## Từ sách sang dữ liệu của dự án

Trong *Forex Price Action Scalping*, Volman mô tả BB vào khi giá phá đường tín hiệu của block; SB cũng vào khi phá signal bar thuận xu hướng. Cấu trúc giá và bối cảnh quan trọng hơn một mẫu nến đứng riêng. ([Chương Block Break](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf#page=120), [Chương Second Break](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf#page=90).)

Ứng dụng hiện chỉ có nến OHLC lịch sử 5m/15m, không có đường đi giá từng tick để kiểm tra khớp lệnh ngay lúc phá biên. Bộ lọc hiện hành còn yêu cầu nến phá **đóng** ngoài biên với thân và vị trí đóng đạt chuẩn; những điều kiện này chưa thể biết tại khoảnh khắc giá vừa chạm biên. Vì vậy entry tham chiếu được giữ tại **open nến kế** sau xác nhận. Đây là biến thể thận trọng, có thể tái chạy trên archive, không phải đúng nguyên bản cách vào intrabar của Volman.

## Hai giả thuyết đã thử

CSV XAUUSD 2024–08/12/2026; R sau spread cấu hình $0,26/oz. Các khung kiểm tra riêng, không cộng thành danh mục.

| Khung | Entry hiện hành | Đợi nến kế phá thêm cực trị nến tín hiệu¹ | Thêm hồi 1–2 nến vào PS² |
|---|---:|---:|---:|
| 5m | 323 lệnh, +34,12R | 250 lệnh, +15,22R | Chưa thử |
| 15m | 164 lệnh, +32,32R | 104 lệnh, +34,08R | 204 lệnh, +40,87R |
| 30m | 47 lệnh, +3,04R | 31 lệnh, +0,31R | 55 lệnh, −4,83R |

¹ Đặt lệnh dừng ở trên đỉnh/dưới đáy nến tín hiệu 0,05 ATR, chỉ có hiệu lực trong nến kế. Nếu nến kế vừa chạm entry vừa chạm SL, tính SL trước. Tính R tại giá kích hoạt, hoặc open nếu gap vượt kích hoạt. Mô phỏng lại thứ tự chọn lệnh khi một lệnh không khớp, nhưng vẫn chỉ có OHLC và chưa có bid/ask thực. 5m giảm từ +34,12R xuống +15,22R; năm 2025 trên 15m giảm từ +17,68R xuống +9,43R; 30m cũng giảm. Không áp dụng biến thể này.

² Cho phép PS có 3, 2 hoặc 1 nến hồi, cùng các cổng entry còn lại; đây chỉ là cách thử nắm bắt First Break sớm hơn, không phải hiện thực đầy đủ setup FB trong sách. Năm 2024 trên 15m giảm từ −6,44R xuống −8,28R, còn 30m chuyển tổng R thành âm. Không bật biến thể này trong tín hiệu live.

## Quy tắc đang chạy

1. Nến phá đóng ngoài biên setup; EMA20/EMA50, xu hướng D1, spread, khoảng trống tới S/R và chất lượng nến phải đạt cổng chung trên mọi khung.
2. Open của nến kế cách close nến tín hiệu tối đa 0,5 ATR và phải còn nằm giữa SL/TP. Chart ghi khoảng cách có dấu giữa open và biên phá. Không chặn máy móc khi open hồi nhẹ vào trong biên: phép thử bộ lọc này chỉ loại một lệnh PB thắng +2,89R trên 5m năm 2025 và làm tổng R giảm từ +34,12R xuống +31,23R.
3. Giá vào và thời điểm xác nhận là open của **nến kế thực tế**. Với 4h, khoảng nghỉ phiên 16:00–00:00 UTC làm hai nến hợp lệ cách nhau 8 giờ; hạn entry không còn làm mất tín hiệu qua khoảng nghỉ này.
4. Chart hiện ghi rõ giá open cách biên phá bao nhiêu ATR, gap so với close và chi phí spread theo rủi ro ban đầu. SL tiếp tục dời theo tipping point, không theo mốc R.

Kết quả là nghiên cứu trên cùng dữ liệu đã dùng để phát triển thuật toán, chưa xác nhận ngoài mẫu hoặc khớp lệnh thật. Lệnh intrabar theo đúng đường phá của Volman cần dữ liệu tick và mô hình spread theo thời điểm trước khi thay thế entry tham chiếu hiện tại.

Tái chạy giả thuyết hồi ngắn từ `backend/`:

```bash
PYTHONPATH=. .venv/bin/python scripts/validate_volman_archive.py --end-year 2026 --symbol XAUUSD --variant baseline --timeframe 15m --pb --ps-windows 3,2,1
```

Thay `--ps-windows 3,2,1` bằng `--entry-mode next-bar-extreme` để tái chạy lệnh dừng ở cực trị nến tín hiệu.
