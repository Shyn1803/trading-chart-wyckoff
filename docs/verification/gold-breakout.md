# Gold session breakout (`gold-breakout/1.0.0`)

> **Từ gold-breakout/2.0.0:** bỏ đóng theo giờ, thêm dời SL theo dấu hiệu đảo chiều. Các số bên dưới thuộc bản 1.0.0 (đóng theo giờ, SL cố định). Số của bản mới nằm ở [HUONG-DAN-VANG.md](../HUONG-DAN-VANG.md).

Chiến lược mặc định cho XAUUSD trong app. Mã: `backend/app/analysis/gold_breakout.py`.

## Quy tắc

- Tín hiệu: một nến đóng **vừa cắt** qua mốc (nến trước còn ở phía trong).
- Vào lệnh tại open nến kế tiếp. SL theo ATR (56 nến 15m quy đổi), TP theo bội số R.
- Mỗi nguồn chờ tín hiệu 5 giờ từ giờ mở phiên (giờ London, có DST), tối đa một lệnh mở.
- Hai nguồn cùng nến cùng hướng chỉ tính một.
- Xu hướng ngày: đa số của "close ngày làm việc trước > trung bình 10/20/50 ngày".

| Nguồn | Từ (London) | Mốc | TP | SL | Lọc xu hướng | Đóng muộn nhất (UTC) |
|---|---|---|---|---|---|---|
| London · biên Á | 07:00 | đỉnh/đáy từ 00:00 UTC tới 07:00 London | 2R | 3 ATR | có | 21:00 |
| New York · biên Á | 13:00 | như trên | 3R | 2 ATR | có | 21:00 |
| London · ngày trước | 07:00 | đỉnh/đáy ngày làm việc trước | 1,5R | 1 ATR | không | 20:00 |
| New York · ngày trước | 13:00 | như trên | 3R | 2 ATR | có | 21:00 |

## Kết quả (Dukascopy XAUUSD BID, 2016 → 09/12/2026)

R "gộp" chưa trừ phí; "ròng" đã trừ spread khứ hồi $0,26/oz.

| Khung | Giai đoạn | Lệnh/tháng | Thắng | R gộp | R ròng | DD ròng |
|---|---|---|---|---|---|---|
| 5m | 2016-2022 | 30.6 | 30.3% | -123 | -650 | 659 |
| 5m | 2023-2024 | 31.6 | 32.5% | +35 | -70 | 103 |
| 5m | 2025 | 27.6 | 35.0% | +40 | +20 | 20 |
| 5m | 2026 | 24.3 | 34.8% | +31 | +23 | 22 |
| 15m | 2016-2022 | 26.7 | 35.8% | +12 | -238 | 251 |
| 15m | 2023-2024 | 28.0 | 35.7% | +8 | -43 | 74 |
| 15m | 2025 | 24.2 | 41.0% | +30 | +21 | 21 |
| 15m | 2026 | 21.3 | 45.2% | +54 | +51 | 11 |
| 30m | 2016-2022 | 23.6 | 42.3% | +123 | -28 | 82 |
| 30m | 2023-2024 | 24.5 | 41.1% | +40 | +10 | 47 |
| 30m | 2025 | 21.5 | 46.9% | +25 | +19 | 19 |
| 30m | 2026 | 19.0 | 50.0% | +46 | +44 | 12 |
| 1h | 2016-2022 | 20.1 | 45.6% | +94 | +7 | 41 |
| 1h | 2023-2024 | 20.9 | 44.5% | +20 | +2 | 25 |
| 1h | 2025 | 18.9 | 48.5% | +16 | +12 | 11 |
| 1h | 2026 | 16.5 | 55.1% | +27 | +25 | 8 |
| 4h | 2016-2022 | 4.0 | 39.7% | -29 | -41 | 46 |
| 4h | 2023-2024 | 4.1 | 44.4% | +5 | +2 | 8 |
| 4h | 2025 | 3.8 | 52.2% | -3 | -3 | 6 |
| 4h | 2026 | 3.2 | 50.0% | +1 | +1 | 4 |

## Giới hạn

- **Thông số được chọn từ nhiều tổ hợp trên đúng giai đoạn 2025-2026 (khung 30m).**
  Số 2025-2026 cao hơn kỳ vọng thực. Chưa có tập dữ liệu độc lập cho bộ thông số này.
- 30m và 1h có lãi gộp ở mọi giai đoạn, nhưng lãi ròng 2016-2024 gần bằng 0.
- 5m và 15m lỗ ròng trước 2025. 4h gần như không có lợi thế. 1m chưa kiểm định.
- App dùng nến Deriv (tối đa 1.000 nến) khác Dukascopy, nên tín hiệu có thể lệch.
  Strategy Lab chỉ phản ánh cửa sổ đang tải, quá ngắn để kết luận.
- Bốn nguồn chạy song song: rủi ro mở có thể gấp 4 lần rủi ro mỗi lệnh.
- Không phải khuyến nghị đầu tư; app không đặt lệnh.
