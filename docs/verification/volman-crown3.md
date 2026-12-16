# Bob Volman: kiểm tra tích hợp và dữ liệu

> **Lưu trữ phiên bản 3.4, không còn là quy tắc đang chạy.** Các bảng và lệnh bên dưới ghi lại quá trình thử nghiệm, gồm chính sách hòa vốn theo 1,5R đã bị rút lại. Quy tắc SL hiện hành chỉ dùng tipping point của cấu trúc giá; xem [báo cáo phiên bản 3.5](volman-unified.md). Các lệnh tái chạy cũ trong tài liệu này có thể không còn dùng được.

Ngày kiểm tra: 2026-12-16. Bản Crown-3 gốc chuyển thể BB (Block Break), PS (Pullback Squeeze) và SB (Second Break); phần cuối tài liệu kiểm tra thêm PB (Pattern Break Pullback) cho XAUUSD 15m. Đây là các quy tắc định lượng, không sao chép đầy đủ quyết định tùy ngữ cảnh trong sách. Chỉ tạo tín hiệu trên khung từ 5m; 1m vẫn tắt vì mẫu nghiên cứu ngắn trước đó không cho thấy kết quả đủ tốt.

[Ảnh kiểm tra giao diện XAUUSD 30m trước nâng cấp EMA](../screenshots/volman-crown3.png) minh họa hộp nén, biên phá và bảng bằng chứng. Cấu hình indicator EMA trên chart đã được sửa ở phần nâng cấp bên dưới.

## Quy tắc đang chạy

- D1 cùng hướng; EMA20 dốc ít nhất 0,13 ATR trong 5 nến, nằm đúng bên EMA50 và EMA50 không dốc mạnh ngược chiều.
- Nến phá đóng dứt khoát: thân ít nhất 0,40 ATR, đóng sát cực trị, râu ngược không quá 30% biên nến; giá không cách EMA20 quá 1,75 ATR.
- BB dùng hộp 12 nến và 4 nến nén cuối; PS dùng 3 nến nén tại EMA20; SB dùng hai chân hồi với chân thứ hai trong 2 nến cuối.
- Riêng XAUUSD 15m có thêm PB: phá đường hồi về EMA20 sau xung lực, chỉ xét khi BB/PS/SB không khớp.
- Cản S/R kế tiếp cách ít nhất 1,8 ATR; SL ngoài cực trị cấu trúc với sàn 0,95 ATR; TP 1,8R cho Forex/Chỉ số và 3R cho các nhóm khác. Giá tham chiếu vào lệnh là open nến kế tiếp; R đã trừ spread cấu hình từng mã.
- Cả 12 nến hình thành mẫu và nến vào kế tiếp phải thuộc chuỗi nến đúng độ dài khung. Gap từ close nến phá tới open nến vào không quá 0,5 ATR. Điều kiện này chặn nến lịch sử bị cắt cụt hoặc xen vào không đúng khung.

## Phát hiện về chất lượng nến

Trong DB cục bộ, một số hàng XAUUSD 15m/30m không phải nến đầy đủ: nến kế tiếp cách nến tín hiệu chỉ 1–76 giây, kèm chênh lệch open lớn. Ví dụ tín hiệu 15m lúc 2026-12-04 05:15 UTC có nến kế ở +76 giây; phép mô phỏng cũ tính **+10,82R** mặc dù TP dự kiến là 3R. Tín hiệu 30m lúc 2026-11-19 20:30 UTC có nến kế ở +23 giây và tính **+7,45R**. Hai kết quả này không thể dùng để đánh giá lợi thế của setup trên các nến đúng khung.

Đầu vào lịch sử Deriv nay bỏ hàng có `epoch` lệch lưới thời gian. Những hàng cũ trong DB được giữ nguyên để tránh sửa dữ liệu người dùng; bộ Volman tự bỏ qua cửa sổ có nến lệch. Đây là sửa tính hợp lệ dữ liệu, không phải cải thiện lợi nhuận.

## Kết quả kiểm tra

| Bộ dữ liệu / quy tắc | Lệnh đóng | Thắng | Tổng R sau spread |
|---|---:|---:|---:|
| DB gần đây, trước lọc nến lệch | 43 | 22 | +39,91R |
| DB gần đây, sau lọc nến lệch khi đọc cache và tại entry | 30 | 14 | +10,95R |
| CSV XAUUSD 15m năm 2024, sau lọc | 36 | — | −6,88R |
| CSV XAUUSD 15m năm 2025, sau lọc | 35 | — | +18,27R |
| CSV EURUSD 15m năm 2024–2025, sau lọc | 13 | 4 | −5,25R |

DB gần đây gồm 82 chuỗi hợp lệ, 60.991 nến còn lại sau khi bỏ hàng Deriv lệch lưới thời gian, có 5m–1d và đủ dữ liệu D1; nhiều chuỗi cùng thời gian/tài sản nên không độc lập. Hàng "trước lọc" được đo trên 63.362 nến gốc. CSV lưu trong `.team/data` được đánh giá theo các cửa sổ có phần khởi động và phần đuôi, mỗi tín hiệu chỉ đếm một lần ở phần giữa. Nguồn CSV có thể khác feed live. Chỉ tính các lệnh mô phỏng đã đóng; chưa có bid/ask thực, trượt giá hay kiểm chứng giao dịch tài khoản.

### XAUUSD 15m trên cùng nguồn CSV, 2024–2026 (SL cấu trúc ban đầu)

File `.team/data/xauusd_15m.csv` kết thúc lúc **2026-12-08 23:45 UTC**, nên 2026 chưa đủ cả năm. Đây là lệnh mô phỏng **đã đóng**, R sau spread cấu hình $0,26/oz, chưa tính trượt giá. TP dự kiến của ba setup Vàng là **3R**; dời SL theo cấu trúc khiến R thực nhận khác 3R.

| Năm | Chỉ BB: lệnh | BB thắng/thua | BB tổng R | Cả BB+PS+SB: lệnh | Thắng/thua | Tổng R |
|---|---:|---:|---:|---:|---:|---:|
| 2024 | 2 | 0 / 2 | −1,33R | 36 | 8 / 28 | −6,88R |
| 2025 | 3 | 3 / 0 | +4,25R | 35 | 16 / 19 | +18,27R |
| 2026 đến 08/12 | 4 | 2 / 2 | +5,53R | 23 | 10 / 13 | +6,72R |
| **Tổng** | **9** | **5 / 4** | **+8,45R** | **94** | **34 / 60** | **+18,11R** |

Trên 9 lệnh BB, lệnh thắng đạt trung bình **+2,05R**, lệnh thua **−0,45R**. Trên cả 94 lệnh Crown-3, các mức tương ứng là **+1,90R** và **−0,77R**. Cỡ mẫu BB quá nhỏ để dùng tỷ lệ thắng 5/9 làm ước lượng đáng tin cậy.

### XAUUSD 5m: kiểm tra cách tăng tần suất (SL cấu trúc ban đầu)

Chạy cùng Crown-3 và spread trên `.team/data/xauusd_5m.csv`, kết thúc **2026-12-08 23:55 UTC**. Đây là nguồn nến 5m riêng, không phải nến 15m chia nhỏ. Chỉ tính lệnh mô phỏng đã đóng.

| Năm | BB+PS+SB: lệnh | Thắng/thua | Tổng R | BB | PS | SB |
|---|---:|---:|---:|---:|---:|---:|
| 2024 | 60 | 17 / 43 | −17,16R | 18 | 26 | 16 |
| 2025 | 89 | 41 / 48 | +18,19R | 25 | 28 | 36 |
| 2026 đến 08/12 | 53 | 23 / 30 | +16,24R | 16 | 22 | 15 |
| **Tổng** | **202** | **81 / 121** | **+17,27R** | **59** | **76** | **67** |

5m tạo **2,15 lần** số lệnh 15m (202 so với 94), nhưng tổng R gần như bằng nhau (+17,27R so với +18,11R). R mỗi lệnh giảm từ khoảng +0,19R xuống +0,09R, và năm 2024 âm sâu hơn. Vì vậy 5m có thể dùng để theo dõi thêm tín hiệu, nhưng chưa có bằng chứng rằng chuyển ưu tiên giao dịch sang 5m cải thiện kết quả. Không cộng R của hai khung vì tín hiệu có thể tương quan.

### Nâng cấp entry live và dời SL (16/12/2026)

Luồng live trước đây chỉ phát hiện tín hiệu sau khi **nến kế đã đóng**, dù kết quả mô phỏng ghi entry ở **open của nến kế**. Nay bộ phát hiện dùng giá open của nến live kế tiếp để xác nhận entry ngay lúc nến đó mở; mọi cấu trúc tín hiệu vẫn lấy từ nến đã đóng. Nến live chỉ được ghép khi đúng một bước thời gian. Sửa này không thay đổi số lệnh lịch sử, nhưng khớp thời điểm hiển thị tín hiệu với giả định của backtest.

Chart sử dụng **indicator EMA 20 có sẵn** của OpenAlgo Charts. API của indicator nhận `length: 20`; cấu hình cũ truyền `period: 20` nên có thể hiển thị EMA 9 mặc định. Chart nay sửa hoặc thêm EMA 20 khi cần. Đường EMA tự vẽ riêng cho Volman đã được bỏ; hộp nén, biên phá và hai chân SB vẫn nằm trong lớp tín hiệu. Bảng yếu tố entry còn hiển thị gap open, khoảng cách tới biên phá và spread theo R.

Với Volman XAUUSD **5m và 15m**, thêm quy tắc bảo vệ lãi: khi nến **đóng** đạt ít nhất **+1,5R**, dời SL tới mức hòa vốn sau spread nếu SL cấu trúc chưa chặt hơn. SL mới có hiệu lực từ nến kế; gap vẫn có thể làm giá thoát xấu hơn. 30m chỉ có 19 lệnh trong dữ liệu cũ và ngưỡng 1,5R không đổi kết quả, nên tiếp tục dùng SL cấu trúc. Các mã và khung khác chưa áp dụng quy tắc mới.

| Khung/năm | Lệnh | R SL cấu trúc | R thêm bảo vệ 1,5R |
|---|---:|---:|---:|
| 15m 2024 | 36 | −6,88R | −6,53R |
| 15m 2025 | 35 | +18,27R | +18,70R |
| 15m 2026 đến 08/12 | 23 | +6,72R | +6,84R |
| **15m tổng** | **94** | **+18,11R** | **+19,00R** |
| 5m 2024 | 60 | −17,15R | −17,02R |
| 5m 2025 | 89 | +18,19R | +19,17R |
| 5m 2026 đến 08/12 | 53 | +16,24R | +16,69R |
| **5m tổng** | **202** | **+17,27R** | **+18,84R** |

Đã thử thêm các yếu tố entry: open nến kế vẫn nằm ngoài biên phá trong toàn bộ 296 lệnh; giới hạn mức chạy quá biên ở 0,8 ATR và yêu cầu đường trống đến cản đủ cho TP đều làm mất nhiều lệnh, không cải thiện nhất quán giữa 5m, 15m và 2026. Vì thế các bộ lọc này chưa được bật. Mức tăng R từ dời SL còn nhỏ; riêng 5m năm 2024 vẫn lỗ sâu. Đây là phép mô phỏng trên nến lịch sử với spread cấu hình, chưa có trượt giá, bid/ask thực hay tập kiểm chứng độc lập.

Để đối chiếu với ví dụ 30m trong DB, 30m được tổng hợp từ **chính CSV 15m trên**, chỉ giữ các nhóm đủ hai nến 15m liên tiếp. Không cộng kết quả 15m và 30m thành một danh mục vì các tín hiệu có thể cùng phản ánh một biến động giá.

| Năm | BB 30m: lệnh | Thắng/thua | Tổng R | Cả BB+PS+SB 30m: lệnh | Thắng/thua | Tổng R |
|---|---:|---:|---:|---:|---:|---:|
| 2024 | 2 | 1 / 1 | −0,57R | 4 | 1 / 3 | −2,68R |
| 2025 | 2 | 2 / 0 | +1,60R | 12 | 7 / 5 | +4,37R |
| 2026 đến 08/12 | 1 | 0 / 1 | −1,01R | 3 | 1 / 2 | +1,06R |
| **Tổng** | **5** | **3 / 2** | **+0,01R** | **19** | **9 / 10** | **+2,75R** |

Các biến thể để tăng tần suất đã được thử trên DB gần đây: hạ khoảng trống S/R xuống 1,2–1,5 ATR; nén PS 2–5 nến; hộp BB 8–14 nến; chân SB thứ hai 3–4 nến. Chúng thêm ít lệnh và các lệnh mới ở phần dữ liệu muộn chủ yếu lỗ, nên **không bật trong tín hiệu live**. Trên CSV cũ, kéo dài chân SB tăng nhẹ R của XAUUSD 2025 nhưng làm EURUSD kém hơn và không sửa được XAUUSD 2024 âm.

**Kết luận sử dụng:** Crown-3 đang ở trạng thái thử nghiệm. Kết quả +R gần đây không chứng minh có lợi thế ổn định; không nên tăng số lệnh bằng cách nới ngưỡng trên cùng dữ liệu đã dùng để chọn ngưỡng. Cần thêm dữ liệu tương lai đúng nguồn, kiểm tra theo từng mã/khung và chi phí khớp lệnh trước khi thay đổi điều kiện vào lệnh.

Các phép thử có thể chạy lại trong thư mục `backend/` bằng `PYTHONPATH=. .venv/bin/python scripts/study_volman_variants.py --family sb` (cũng hỗ trợ `room`, `ps`, `bb`) và `PYTHONPATH=. .venv/bin/python scripts/validate_volman_archive.py`. Bảng XAUUSD ba năm dùng thêm `--end-year 2026 --symbol XAUUSD --variant baseline` cho lệnh thứ hai; thêm `--timeframe 5m` hoặc `--timeframe 30m` cho các bảng tương ứng.

Bảng nâng cấp entry/SL thuộc nghiên cứu phiên bản 3.4; mã thử chính sách hòa vốn đã được gỡ cùng quy tắc này.

### Tăng số lệnh bằng Pattern Break Pullback (PB)

Mẫu PB là cú phá đường hồi trật tự về EMA 20 sau một nhịp xung lực. Tín hiệu yêu cầu đường hồi chưa bị phá trước đó, nến trước nhỏ lại, nến phá đóng vượt đường hồi và cực trị nến trước; SL đặt ngoài cực trị nhịp hồi. PB chỉ được xét khi BB/PS/SB không khớp, rồi dùng cùng bộ lọc D1, EMA, spread, vùng cản và chính sách dời SL 1,5R. Đây là bản mã hóa định lượng của ý tưởng Pattern Break Pullback, không đại diện đầy đủ cho quyết định tùy ngữ cảnh của Bob Volman.

| Khung/năm | BB+PS+SB: lệnh / R | Thêm PB: lệnh / R | PB được chọn |
|---|---:|---:|---:|
| 15m 2024 | 36 / −6,53R | 57 / −10,27R | 22 |
| 15m 2025 | 35 / +18,70R | 61 / +26,29R | 27 |
| 15m 2026 đến 08/12 | 23 / +6,84R | 46 / +16,36R | 23 |
| **15m tổng** | **94 / +19,00R** | **164 / +32,38R** | **72** |
| 5m 2024 | 60 / −17,02R | 89 / −4,21R | 29 |
| 5m 2025 | 89 / +19,17R | 142 / +7,83R | 56 |
| 5m 2026 đến 08/12 | 53 / +16,69R | 92 / +12,28R | 39 |
| **5m tổng** | **202 / +18,84R** | **323 / +15,89R** | **124** |

**Áp dụng:** PB được bật cho **XAUUSD 15m**. Trên khung này nó thêm 72 lệnh, nhưng hai lệnh cũ không còn được chọn do quy tắc tránh trùng, nên tổng tăng 70 lệnh. 2024 âm thêm khoảng 3,73R; 2025 và 2026 tăng. PB trên **5m chưa bật** vì dù thêm nhiều lệnh, nó giảm tổng R cả 2025 lẫn 2026. Các kết quả đều là mô phỏng lịch sử sau spread cấu hình, chưa có slippage hay bid/ask thực; quyết định bật 15m vẫn cần theo dõi với dữ liệu tương lai.

Các bảng PB ở trên thuộc phiên bản 3.4. Để chạy quy tắc hiện hành, xem lệnh trong [báo cáo 3.5](volman-unified.md).
