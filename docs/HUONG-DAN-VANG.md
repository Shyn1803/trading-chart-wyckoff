# Hướng dẫn dùng thuật toán Vàng (XAUUSD)

Thuật toán: `gold-breakout/2.2.0`, phá vỡ mốc giá theo phiên London và New York.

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

## 4. Quy tắc vào lệnh

Một tín hiệu cần đủ các điều kiện:

1. Đang trong khung giờ chờ ở mục 3.
2. Một nến **đã đóng** vượt qua mốc, trong khi nến trước đó còn ở phía trong. Nếu giá đã phá từ trước thì không đuổi theo.
3. Đúng xu hướng ngày (trừ nguồn "London · ngày trước"). Xu hướng tăng khi giá đóng cửa ngày trước nằm trên đa số trong ba trung bình 10, 20, 50 ngày; ngược lại là giảm.
4. **Vào tại giá mở của nến kế tiếp.**

Có 4 nguồn tín hiệu chạy độc lập:

| Nguồn | Mốc cần phá | SL | TP | Lọc xu hướng |
|---|---|---|---|---|
| London · biên Á | đỉnh/đáy phiên Á | 3 ATR | 2R | có |
| New York · biên Á | đỉnh/đáy phiên Á | 2 ATR | 3R | có |
| London · ngày trước | đỉnh/đáy ngày trước | 1 ATR | 1,5R | không |
| New York · ngày trước | đỉnh/đáy ngày trước | 2 ATR | 3R | có |

- **ATR** là biên độ dao động trung bình gần đây; app tự tính.
- **SL và TP** tính từ giá đóng của nến tín hiệu, nên R:R thực tế ở giá vào có thể lệch một chút.
- **Mỗi nguồn** tối đa một lệnh đang mở. Hai nguồn cùng nến, cùng hướng chỉ tính một.
- **Mốc "ngày trước"** là ngày giao dịch trước đó theo giờ UTC (07:00 đến 07:00 giờ VN).

## 5. Giữ và đóng lệnh

**Không đóng theo giờ.** Lệnh chạy tới khi chạm TP hoặc SL.

| Kết quả | Dấu trên chart | Ý nghĩa |
|---|---|---|
| Chạm TP | `TP1` | Chốt toàn bộ |
| Chạm SL ban đầu | `SL` | Thua 1R |
| Chạm SL đã dời | `SL` | Lãi hoặc lỗ ít hơn 1R |

**Nến đầu tiên sau khi vào lệnh:** nếu đó là **pinbar ngược lệnh** thì dời SL sát nến đó ngay (cách thêm 0,1 ATR), không cần điều kiện nào khác. Pinbar ngược là nến có râu phía ngược lệnh dài ít nhất gấp đôi thân và bằng nửa cây nến, cả cây nến cao ít nhất 0,5 ATR (lệnh bán: râu dưới; lệnh mua: râu trên; doji có hai râu đều nhau cũng tính). Từ nến thứ hai trở đi, pinbar ngược chỉ được tính khi **khối lượng từ 2 lần trung bình 20 nến trước** (khối lượng lấy từ Binance XAUUSDT, chỉ có từ 12/2025). Đo riêng trên 2026, quy tắc này làm tỷ lệ thắng M30 tăng từ 35% lên 38% nhưng tổng R giảm nhẹ (M30 +44R còn +40R; H1 +62R còn +59R). Các con số ở mục 9 được tính trước khi có quy tắc này.

**Khi nào dời SL** (dấu `DỜI` trên chart, rê chuột để xem giá; đường ngang trắng là mức SL mới, kéo tới khi đóng lệnh): có một mô hình nến đảo chiều ngược lệnh, kèm ít nhất 2 trong 3 điều sau:

1. Nến đó nằm tại vùng hỗ trợ/kháng cự cản lệnh.
2. Trendline đang đỡ lệnh bị phá.
3. Khung lớn đã đổi sang ngược lệnh.

- SL mới đặt sát đáy (lệnh mua) hoặc đỉnh (lệnh bán) của nến đảo chiều, cách thêm 0,1 ATR.
- Có hiệu lực từ nến kế tiếp, chỉ siết chặt, không bao giờ nới ra.
- Lệnh có thể giữ nhiều ngày: trên 30m trung bình khoảng 12 giờ, lâu nhất khoảng 5 ngày. **Phí qua đêm chưa được tính** trong số liệu.
- Nếu giá mở nến vào lệnh đã vượt SL hoặc TP thì bỏ lệnh đó.

## 6. Quản lý vốn

- **1R** là số tiền mất khi dính SL.
- Panel bên phải gợi ý số lot với rủi ro **1% vốn** mỗi lệnh. Nhập đúng số vốn của bạn.
- Có thể có tới **4 lệnh cùng lúc**, nên rủi ro mở có thể tới 4%. Muốn giữ tổng 1–2% thì giảm rủi ro mỗi lệnh hoặc giới hạn số lệnh mở.
- Chuỗi thua dài là bình thường: khung 30m từng sụt tới 57R (giai đoạn 2023–2024). Với 1% mỗi lệnh, đó là mức mất rất lớn.
- So spread của sàn bạn với **0,26 USD/oz** mà app giả định. Spread cao hơn thì kết quả xấu đi.

## 7. Đọc màn hình

| Phần | Nội dung | Dùng để vào lệnh? |
|---|---|---|
| Tab **Tín hiệu**, dấu `B`/`S` | Tín hiệu của thuật toán | **Có** |
| Tab **Mô hình nến**, ▲▼ | Mô hình nến Nhật, hình minh hoạ, % lịch sử | Không, chỉ tham khảo |
| **Trendline** | Đường trắng nối đáy cao dần hoặc đỉnh thấp dần, dừng tại nến phá; rê chuột để xem mô tả | Không, chỉ tham khảo |
| **Vùng hỗ trợ/kháng cự** | Swing H1 và H4 (14 ngày gần nhất, chạm từ 2 lần), đỉnh đáy ngày trước, phiên Á; kéo từ râu tới thân nến; chart chỉ vẽ vùng gần giá nhất mỗi phía | Không, chỉ để đọc chart |
| Nhãn Wyckoff (SOS, UTAD…) | Giả thuyết cấu trúc | Không |
| Tab **Strategy Lab** | Thống kê trên dữ liệu đang tải | Cửa sổ quá ngắn để kết luận |

- Bấm một dòng thì chart nhảy tới nến đó; bấm dấu trên chart thì bảng cuộn tới dòng.
- Bấm **tên mô hình nến** để xem hình và thống kê.
- Mặc định chart hiện: tín hiệu, trendline, mô hình hiện tại (nét chấm), vùng hỗ trợ/kháng cự và mô hình nến đạt gần đủ điều kiện.
- Rê chuột vào đường, vùng hoặc dấu ▲▼ để xem mô tả.
- Menu **Lớp phân tích** để bật nhãn Wyckoff, Trading range hoặc mọi mô hình nến.

## 8. Danh sách kiểm tra trước mỗi lệnh

- [ ] Đang ở khung 30m hoặc 1h.
- [ ] Tín hiệu nằm ở tab **Tín hiệu**, nến tín hiệu đã đóng.
- [ ] Vào ngay đầu nến kế tiếp; đã trễ và giá chạy xa thì bỏ.
- [ ] Đặt SL và TP ngay khi vào.
- [ ] Số lot tính theo rủi ro đã định; tổng rủi ro đang mở trong giới hạn.
- [ ] Theo dõi dấu hiệu đảo chiều để dời SL theo mục 5.
- [ ] Không có tin lớn sắp ra. Thuật toán **không** lọc tin tức; đây là bước bạn tự kiểm tra.

Nên chạy thử trên tài khoản demo vài tuần, ghi lại từng lệnh rồi so với app trước khi dùng tiền thật. Giá của sàn bạn khác nguồn Deriv trong app nên tín hiệu có thể lệch.

## 9. Kết quả kiểm định

Dukascopy XAUUSD, 2016 → 09/12/2026. R ghi theo dạng: trước phí / sau spread.

| Khung | Giai đoạn | Lệnh/tháng | Tỷ lệ thắng | Tổng R | Sụt giảm lớn nhất (R) |
|---|---|---|---|---|---|
| 30m | 2016–2022 | 22,9 | 32% | +171 / +24 | 56 |
| 30m | 2023–2024 | 24,0 | 32% | +44 / +15 | 57 |
| 30m | 2025 | 21,1 | 36% | +68 / +62 | 16 |
| 30m | 2026 | 18,5 | 35% | +47 / +44 | 17 |
| 1h | 2016–2022 | 18,6 | 32% | +122 / +40 | 57 |
| 1h | 2023–2024 | 19,2 | 31% | +32 / +15 | 27 |
| 1h | 2025 | 18,0 | 35% | +34 / +31 | 24 |
| 1h | 2026 | 15,4 | 40% | +63 / +62 | 12 |

Cách dời SL được chọn sau khi đã nhìn cả dữ liệu 2023–2026, nên đó không phải kiểm định độc lập và số thực tế có thể thấp hơn.

Chi tiết và các khung khác: [verification/gold-breakout.md](verification/gold-breakout.md).

## 10. Đã thử nhưng không hiệu quả

Đã đo và **không** đưa vào luật:

- Vào lệnh theo mô hình nến Nhật, kể cả khi có xu hướng, hỗ trợ/kháng cự và nến xác nhận.
- Mua ở hỗ trợ, bán ở kháng cự theo vùng tự động: lỗ sau spread.
- Vào theo phá trendline, hoặc chờ retest.
- Lọc tín hiệu theo trendline: chênh lệch rất nhỏ và không ổn định giữa các khung.
- Cộng điểm nhiều tín hiệu đảo chiều, hoặc cho máy học trọng số, để dời SL: không hơn SL cố định một cách ổn định.
- Dời SL theo mọi mô hình nến đảo chiều (không cần thêm dấu hiệu): cắt mất lãi.
- Dời SL về giá vào khi lãi đạt 1R hoặc 1,5R: không tốt hơn.
