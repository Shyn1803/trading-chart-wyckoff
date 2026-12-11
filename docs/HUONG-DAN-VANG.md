# Hướng dẫn dùng thuật toán Vàng (XAUUSD)

Thuật toán: `gold-breakout/1.0.0`, phá vỡ mốc giá theo phiên London và New York.

> Đây là công cụ nghiên cứu, không phải khuyến nghị đầu tư. App không đặt lệnh.
> Thông số được chọn trên chính dữ liệu 2025–2026 nên kết quả thật có thể thấp hơn nhiều.

## 1. Mở app

Mở hai tab Terminal:

```sh
cd backend && DATABASE_PATH=data/wyckoff.db .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```sh
cd frontend && npx vite --host 127.0.0.1 --port 5173 --strictPort
```

Vào http://127.0.0.1:5173, chọn **XAUUSD**.

## 2. Chọn khung thời gian

| Khung | Nên dùng? | Lý do |
|---|---|---|
| **30m** | Ưu tiên | Khung dùng để chọn thông số; có lãi gộp ở mọi giai đoạn |
| **1h** | Được | Tỷ lệ thắng cao hơn, ít lệnh hơn |
| 15m | Thận trọng | Lỗ sau spread trước 2025 |
| 5m, 4h, 1m | Không | Lỗ, không có lợi thế hoặc chưa kiểm định |

## 3. Khi nào có lệnh

Giờ Việt Nam. "Hè" là khi London dùng giờ mùa hè (cuối tháng 3 đến cuối tháng 10).

| Việc | Hè | Đông |
|---|---|---|
| Phiên Á (để lấy đỉnh/đáy) | 07:00 – 13:00 | 07:00 – 14:00 |
| Chờ tín hiệu London | 13:00 – 18:00 | 14:00 – 19:00 |
| Chờ tín hiệu New York | 19:00 – 00:00 | 20:00 – 01:00 |
| Đóng lệnh muộn nhất | 03:00 hoặc 04:00 sáng hôm sau | như hè |

## 4. Quy tắc vào lệnh

Một tín hiệu cần đủ các điều kiện:

1. Đang trong khung giờ chờ ở mục 3.
2. Một nến **đã đóng** vượt qua mốc, trong khi nến trước đó còn ở phía trong. Nếu giá đã phá từ trước thì không đuổi theo.
3. Đúng xu hướng ngày (trừ nguồn "London · ngày trước"). Xu hướng tăng khi giá đóng cửa ngày trước nằm trên đa số trong ba trung bình 10, 20, 50 ngày; ngược lại là giảm.
4. **Vào tại giá mở của nến kế tiếp.**

Có 4 nguồn tín hiệu chạy độc lập:

| Nguồn | Mốc cần phá | SL | TP | Lọc xu hướng | Đóng muộn nhất (giờ VN) |
|---|---|---|---|---|---|
| London · biên Á | đỉnh/đáy phiên Á | 3 ATR | 2R | có | 04:00 |
| New York · biên Á | đỉnh/đáy phiên Á | 2 ATR | 3R | có | 04:00 |
| London · ngày trước | đỉnh/đáy ngày trước | 1 ATR | 1,5R | không | 03:00 |
| New York · ngày trước | đỉnh/đáy ngày trước | 2 ATR | 3R | có | 04:00 |

- **ATR** là biên độ dao động trung bình gần đây; app tự tính.
- **SL và TP** tính từ giá đóng của nến tín hiệu, nên R:R thực tế ở giá vào có thể lệch một chút.
- **Mỗi nguồn** tối đa một lệnh đang mở. Hai nguồn cùng nến, cùng hướng chỉ tính một.
- **Mốc "ngày trước"** là ngày giao dịch trước đó theo giờ UTC (07:00 đến 07:00 giờ VN).

## 5. Giữ và đóng lệnh

Lệnh kết thúc theo một trong ba cách:

| Kết quả | Dấu trên chart | Ý nghĩa |
|---|---|---|
| Chạm TP | `TP1` | Chốt toàn bộ |
| Chạm SL | `SL` | Thua 1R |
| Hết giờ | `TG` | Đóng theo giá lúc đó, lãi hoặc lỗ |

- Bản hiện tại **không dời SL**.
- Không giữ lệnh qua đêm.
- Nếu giá mở nến vào lệnh đã vượt SL hoặc TP thì bỏ lệnh đó.

## 6. Quản lý vốn

- **1R** là số tiền mất khi dính SL.
- Panel bên phải gợi ý số lot với rủi ro **1% vốn** mỗi lệnh. Nhập đúng số vốn của bạn.
- Có thể có tới **4 lệnh cùng lúc**, nên rủi ro mở có thể tới 4%. Muốn giữ tổng 1–2% thì giảm rủi ro mỗi lệnh hoặc giới hạn số lệnh mở.
- Chuỗi thua dài là bình thường: khung 30m từng sụt tới 82R (giai đoạn 2016–2022). Với 1% mỗi lệnh, đó là mức mất rất lớn.
- So spread của sàn bạn với **0,26 USD/oz** mà app giả định. Spread cao hơn thì kết quả xấu đi.

## 7. Đọc màn hình

| Phần | Nội dung | Dùng để vào lệnh? |
|---|---|---|
| Tab **Tín hiệu**, dấu `B`/`S` | Tín hiệu của thuật toán | **Có** |
| Tab **Mô hình nến**, ▲▼ | Mô hình nến Nhật, hình minh hoạ, % lịch sử | Không, chỉ tham khảo |
| **Vùng hỗ trợ/kháng cự** | Đỉnh đáy ngày trước, phiên Á, swing | Không, chỉ để đọc chart |
| Nhãn Wyckoff (SOS, UTAD…) | Giả thuyết cấu trúc | Không |
| Tab **Strategy Lab** | Thống kê trên dữ liệu đang tải | Cửa sổ quá ngắn để kết luận |

- Bấm một dòng thì chart nhảy tới nến đó; bấm dấu trên chart thì bảng cuộn tới dòng.
- Bấm **tên mô hình nến** để xem hình và thống kê.
- Menu **Lớp phân tích** để ẩn bớt khi chart rối.

## 8. Danh sách kiểm tra trước mỗi lệnh

- [ ] Đang ở khung 30m hoặc 1h.
- [ ] Tín hiệu nằm ở tab **Tín hiệu**, nến tín hiệu đã đóng.
- [ ] Vào ngay đầu nến kế tiếp; đã trễ và giá chạy xa thì bỏ.
- [ ] Đặt SL và TP ngay khi vào.
- [ ] Số lot tính theo rủi ro đã định; tổng rủi ro đang mở trong giới hạn.
- [ ] Đặt nhắc giờ đóng lệnh.
- [ ] Không có tin lớn sắp ra. Thuật toán **không** lọc tin tức; đây là bước bạn tự kiểm tra.

Nên chạy thử trên tài khoản demo vài tuần, ghi lại từng lệnh rồi so với app trước khi dùng tiền thật. Giá của sàn bạn khác nguồn Deriv trong app nên tín hiệu có thể lệch.

## 9. Kết quả kiểm định

Dukascopy XAUUSD, 2016 → 09/12/2026. R ghi theo dạng: trước phí / sau spread.

| Khung | Giai đoạn | Lệnh/tháng | Tỷ lệ thắng | Tổng R | Sụt giảm lớn nhất (R) |
|---|---|---|---|---|---|
| 30m | 2016–2022 | 23,6 | 42% | +123 / −28 | 82 |
| 30m | 2023–2024 | 24,5 | 41% | +40 / +10 | 47 |
| 30m | 2025 | 21,5 | 47% | +25 / +19 | 19 |
| 30m | 2026 | 19,0 | 50% | +46 / +44 | 12 |
| 1h | 2016–2022 | 20,1 | 46% | +94 / +7 | 41 |
| 1h | 2023–2024 | 20,9 | 45% | +20 / +2 | 25 |
| 1h | 2025 | 18,9 | 49% | +16 / +12 | 11 |
| 1h | 2026 | 16,5 | 55% | +27 / +25 | 8 |

Trước 2025, lãi sau spread gần bằng 0. Không nên kỳ vọng số 2025–2026 lặp lại.

Chi tiết và các khung khác: [verification/gold-breakout.md](verification/gold-breakout.md).

## 10. Đã thử nhưng không hiệu quả

Đã đo và **không** đưa vào luật:

- Vào lệnh theo mô hình nến Nhật, kể cả khi có xu hướng, hỗ trợ/kháng cự và nến xác nhận.
- Mua ở hỗ trợ, bán ở kháng cự theo vùng tự động: lỗ sau spread.
- Vào theo phá trendline, hoặc chờ retest.
- Dời SL theo pin bar hoặc thoát khi có nến đảo chiều: đa số giai đoạn không tốt hơn.

Đang cân nhắc, **chưa áp dụng**: dời SL về giá vào khi lãi đạt +1,5R.
