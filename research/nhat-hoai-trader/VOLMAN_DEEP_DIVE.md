# Đọc sâu tài liệu Bob Volman: bối cảnh, entry, SL, TP

Đã đọc chữ và kiểm tra trực quan các trang quy tắc/hình minh họa. Số trang là **trang PDF, bắt đầu từ 1**. Tài liệu là slide diễn giải của Nhật Hoài Trader, gồm ví dụ EURUSD 70 tick và một số ví dụ chuyển sang nến thời gian hoặc cổ phiếu; đây không phải báo cáo backtest. Không đồng nhất quy tắc trình bày trên slide với lời của Bob Volman nếu slide không dẫn nguồn cụ thể.

Để phân biệt phần nguyên bản với phần diễn giải, tôi đối chiếu thêm [sách gốc *Forex Price Action Scalping* của Bob Volman](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf), nhất là trang PDF 29, 52 và chương 14 (trang PDF 250–287).

## Danh mục nguồn trong nhóm

| Mã | PDF | Trọng tâm |
| --- | --- | --- |
| S1 | [Scalping #1: nền tảng](<01_bob_volman/bob volman scalping %231 - Nhật Hoài Trader.pdf>) | 70 tick, mục tiêu scalper, SL/TP mẫu |
| S2 | [Scalping #2: EMA và 7 thiết lập](<01_bob_volman/bob volman scalping 2 - Nhật Hoài Trader.pdf>) | Phân loại setup, EMA, bối cảnh |
| S3 | [Scalping #3: DD](01_bob_volman/bob_volman_scalping_3_thiết_lập_DD_Nhật_Hoài_Trader.pdf) | Pullback, doji, điểm kích hoạt |
| S4 | [Scalping #4: FB](01_bob_volman/bob_volman_scalping_%234_thiết_lập_FB_Nhật_Hoài_Trader.pdf) | Lần phá đầu tiên của pullback đầu tiên |
| S5 | [Scalping #5: SB](<01_bob_volman/bob volman scalping 5 - setup SB - Nhật Hoài Trader.pdf>) | Break đầu thất bại, break thứ hai |
| S6 | [Scalping #6: BB](01_bob_volman/bob_volman_scalping_%236_thiết_lập_BB_Nhật_Hoài_Trader.pdf) | Block nén, vị trí block |
| S7 | [Scalping #7: RB](<01_bob_volman/bob volman scalping 7-RB-Nhật Hoài Trader.pdf>) | Vẽ range, buildup sát biên |
| S8 | [Scalping #9: ARB](<01_bob_volman/Bob Volman Scalping bài 9--ARB--Nhật Hoài Trader.pdf>) | Buildup/pullback sau khi phá range |
| S9 | [Forex Price Action Scalping so với Understanding Price Action](01_bob_volman/forex_price_action_scalping_vs_understanding_price_action_Nhật.pdf) | Phân biệt hai bộ setup và quản lý lệnh |
| S10 | [BVPA là phương pháp triệu đô](01_bob_volman/BVPA_là_phương_pháp_triệu_đô_Nhật_Hoài_trader.pdf) | So sánh khái niệm co hẹp; không có rule entry/SL/TP riêng |
| S11 | [Tổng quan Volman](01_bob_volman/toàn_bộ_về_Bob_Volman_PA_Nhật_Hoài_Trader_copy.pdf) | Hình DD/BB/RB, quản lý lệnh |
| S12 | [Volman trên chứng khoán](01_bob_volman/Bob_Volman_PA_trên_thị_trường_stock_Mỹ_Việt_Nhật_Hoài.pdf) | Phiên bản xác nhận nến mạnh/khối lượng |

## Hai bộ setup thường bị trộn lẫn

S2 tr. 5 và S9 tr. 5 liệt kê **7 setup của Forex Price Action Scalping**: thị trường có trend gồm DD, FB, SB; thị trường tích lũy gồm BB, RB, IRB, ARB. Trong cùng S9 tr. 5, **Understanding Price Action** lại có PB = *Pattern Break*, PBP = *Pattern Break Pullback*, PR = *Pullback Reversal*, TFF = *Trade for Failure*. Vì vậy tên `PB = Pattern Break Pullback` trong code dự án vừa dùng sai chữ viết tắt theo S9, vừa ghép ý tưởng từ quyển khác vào nhánh 7 setup scalping. `PS` cũng không nằm trong danh sách 7 setup trên; nó là biến thể do dự án đặt.

S1 tr. 3–4 nói bối cảnh gốc của phần scalping là EURUSD, spread thấp, **70 tick**, nến hình thành theo hoạt động giao dịch; S9 tr. 3 so sánh 70 tick với khung 5 phút của sách còn lại. S2 tr. 15 chọn EMA trong khoảng **20–25**; các biểu đồ của slide thường hiện EMA21. [Sách gốc tr. PDF 52](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf#page=52) dùng **20 EMA**. Vì vậy EMA20 mà dự án đã chọn khớp sách gốc, nhưng tính đồng bộ trên 1m–1d là một cách chuyển thể phải kiểm chứng riêng, không thể tự nhận tương đương 70 tick.

## Bối cảnh trước entry

S2 tr. 7–14 yêu cầu đọc quan hệ giữa giá và EMA trước setup: giá trên EMA, EMA dốc lên → ưu tiên setup buy thuận trend; dưới EMA, EMA dốc xuống → ưu tiên sell; giá cắt qua lại EMA đang phẳng → vẽ range và tìm setup tích lũy. Ưu tiên setup gần EMA; quá xa dễ quay lại EMA. **S2 tr. 9 in “giá dưới EMA và EMA dốc lên: xu hướng giảm”**; đây là lỗi chữ hiển nhiên so với lập luận và hình xu hướng giảm, không nên mã hóa literal “dốc lên” cho sell. S2 tr. 3 nêu các câu hỏi phải giải quyết trong trading plan (điểm entry/SL, dời stop, setup mất hiệu lực, trượt giá), nhưng không tự trả lời chúng bằng tham số.

## Entry của từng setup: điều kiện được tài liệu xác nhận

| Setup | Điều kiện và điểm entry trong nguồn | Điều kiện loại bỏ/giới hạn rõ ràng |
| --- | --- | --- |
| **DD** | Trend đã chạy; pullback một nhịp chéo, không quá dốc, hồi khoảng **40–60%** và chững tại EMA; ≥2 doji nhỏ gần EMA. **Buy market khi giá vượt đỉnh doji cao nhất (signal bar)**; sell đối xứng được nêu trong slide. S3 tr. 2, 4; hình tr. 10–13. [Sách gốc tr. PDF 52](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf#page=52) cụ thể hóa phá signal high/low **1 pip** rồi vào market. | Không có kháng cự ngay phía trước; cụm doji gọn trên/dưới EMA. Doji có râu trên >1 pip: bỏ qua khi trend yếu, có thể nhận khi trend mạnh (S3 tr. 4, 14). Mốc 1 pip dành cho EURUSD, không dùng nguyên cho XAUUSD. |
| **FB** | Chỉ sau **sóng bùng nổ đầu tiên ra khỏi range** khởi đầu một trend mới. Pullback đầu tiên là một nhịp đơn, chéo, không quá dốc, không có cụm giằng co; về gần EMA (**không bắt buộc chạm chính xác EMA**, S4 tr. 5). Buy khi giá vượt **đỉnh nến đầu tiên trong pullback giảm**; sell dưới đáy nến đầu tiên trong pullback tăng. S4 tr. 2–5. | Không xem mọi pullback quanh EMA là FB; nếu trend đã trải qua nhiều nhịp hồi thì thiếu bối cảnh “đầu tiên”. |
| **SB** | Trend rõ, pullback một nhịp chéo về/chạm EMA, hồi khoảng **40–60%**. Có **break thứ nhất thất bại**, giá quay lại; vào theo **break thứ hai** của đỉnh/đáy nến trước và mô hình W/M nhỏ. Break thứ hai cách break đầu **1–6 nến**. S5 tr. 2–5. | Không phải chỉ cần hai đáy/đỉnh xa nhau. Phải thấy chuỗi phá đầu → thất bại → phá lại theo thời gian. |
| **BB** | Nhiều nến gom chặt thành một **block hẹp**, vẽ được hộp bao quanh; **cạnh hộp bị phá** là đường tín hiệu. Bối cảnh tốt: block ở cuối pullback chéo hoặc chính block là pullback ngang. S6 tr. 2–5. | Slide nhấn mạnh block tự nó thường không đủ tạo sóng lớn; phải đánh giá bối cảnh. Không vẽ một hộp rộng tùy ý rồi gọi là BB. |
| **RB** | Range đi ngang kéo dài, EMA phẳng và bị giá cắt qua lại. Vẽ hai biên ngang; tìm **buildup áp sát biên**, rồi entry khi giá phá biên đó. Khi biến động cao lấy biên có nhiều lần chạm bật; khi thấp lấy biên cực đại. S7 tr. 2–3, 8–10; S11 tr. 13. | **False break:** đâm thẳng qua biên không buildup. **Tease break:** buildup nằm xa biên, giá phá buildup mới tiếp cận biên. Buildup quá mỏng cũng dễ thất bại; hình tr. 9 so với buildup dày ở tr. 10. Hai trường hợp đầu không được gán là RB thật (S7 tr. 8–10). |
| **IRB** | S2 tr. 5, 12 nói có thể phá một buildup **bên trong** range lớn. | Không có PDF chuyên đề IRB trong bộ này để ấn định chính xác entry/SL; không tự chuyển quy tắc RB sang IRB. |
| **ARB** | Sau khi range đã bị phá nhưng RB/IRB không khớp: (1) buildup ngay quanh biên vừa phá, hoặc (2) giá đi ra rồi pullback về biên hay trở vào range; đợi phản ứng và phá theo hướng ra khỏi range. S8 tr. 2–6; hình tr. 3–5. | Không đuổi theo cú phá thiếu buildup. Hình S8 tr. 3 ghi rõ bỏ qua short sớm, chỉ short dưới đường chấm sau buildup; tr. 6 nhắc nguyên tắc **chạm lại trần** khi pullback trở vào range. |

S12 tr. 6–11 là **biến thể chứng khoán**: hướng dựa trên EMA21, thời điểm là cú nén với đường hồi/SR/hộp, xác nhận bằng nến mạnh; cổ phiếu vào 1/2 vị thế qua stop rồi thêm 1/2 khi volume ≥ trung bình 20 ngày, chỉ số vào toàn bộ bằng stop. Đây không phải quy tắc khối lượng gốc cho mọi thị trường hay cho vàng.

## SL ban đầu và dời SL

- S3 tr. 4 cho DD một hướng dẫn **SL 1–1,5 ATR**, tính sẵn trước phiên. S1 tr. 10–11 cho phương thức scalper chung **SL 1,5–2 ATR**, ví dụ ATR EURUSD khoảng 1 pip. Hai slide này đưa hai khoảng số khác nhau. [Sách gốc tr. PDF 29](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf#page=29) dùng stop ban đầu **10 pip** cho phương pháp EURUSD 70 tick, sau đó chỉ được siết theo hướng target. Đây là ba cách trình bày khác nhau; không có cơ sở dùng một con số ATR/pip duy nhất cho mọi setup, tài sản và khung.
- Trong sách gốc, 10 pip là **giới hạn stop ban đầu của bracket**, còn tipping point kỹ thuật có thể gần hơn. Volman nêu [stop thực tế trung bình khoảng 6–7 pip](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf#page=252) và [bỏ qua lệnh khi không tìm được điểm stop kỹ thuật trong 10 pip](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf#page=245). Đây là giới hạn riêng cho EURUSD 70 tick, không phải lệnh đặt SL vàng cách 10 pip.
- Hình tổng quan S11 tr. 5, 9, 13 đặt SL phía sau **cấu trúc gần entry**: cụm doji, phần cuối block, hoặc lần thử biên range gần nhất. Nó không mặc nhiên đặt ở biên xa nhất của toàn range. S2 tr. 10 nhắc RB cho phép stop chặt; tr. 14 có ví dụ RB/ARB dùng chung một stop phía trên buildup cục bộ. Những hình này gợi ý điểm vô hiệu theo giá, nhưng không cho ATR buffer chính xác.
- S9 tr. 8 nêu kỹ thuật **Tipping Point** để dời SL trong Forex Price Action Scalping. S11 tr. 28 nói bảo vệ hòa vốn sớm nhưng không có trigger số. [Sách gốc chương 14, ví dụ tr. PDF 260 và 280](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf#page=260) đặt tipping point sau mức kỹ thuật của biểu đồ, đợi phá mức xác nhận, tránh siết qua các swing không đáng kể; điểm hòa vốn chỉ là một kết quả có thể xảy ra. Kết luận triển khai: đợi cấu trúc mới được xác nhận và chỉ dời về điểm vô hiệu mới; **không tự động dời khi đạt +1R hay một mốc R khác**. Quy tắc số nến xác nhận/buffer của code là giả thuyết cần backtest, không được slide ấn định.

## TP và thoát lệnh

S1 tr. 7 đưa **mục tiêu** scalper: 10–20 pip, winrate 60–70%, RR 1,5:1; tr. 10 đưa **cách thức mẫu** TP 1,5R. S9 tr. 8 cũng mô tả hướng đến 1,5:1 cho sách scalping. Đây là **mục tiêu/đề xuất trong slide**, không phải kết quả thống kê của bộ PDF. **[Sách gốc tr. PDF 29](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf#page=29) dùng target cố định 10 pip cho EURUSD 70 tick, không phải 1,5R.** Các slide setup S3–S8 không cho một TP cố định áp dụng chung; nhiều hình cho target tại số tròn, cản hoặc “magnet” cụ thể (ví dụ S2 tr. 12, 14; S6 tr. 8–9 chỉ rõ mức 60/70; S8 tr. 6–8). TP 1,8R/3R hiện tại trong code không được rút ra từ sách gốc hoặc các slide này. Chốt theo cản trước mặt và thoát khi cú phá thất bại cần được mô tả như giả thuyết nghiên cứu, rồi kiểm tra riêng với cả baseline 10 pip quy đổi theo điều kiện EURUSD và baseline 1,5R của slide.

## Đối chiếu với code hiện tại

Đã xem [gold_breakout.py](../../backend/app/analysis/gold_breakout.py) và [hình bốn tín hiệu do code vẽ](../../docs/verification/volman-entry-patterns.png). Không thay đổi code trong đợt đọc tài liệu này.

| Nội dung | Code hiện tại | Sai khác / việc cần kiểm chứng |
| --- | --- | --- |
| Danh mục | BB → PS → SB → PB | Thiếu DD, FB, RB, IRB, ARB của S2/S9; PS là biến thể dự án, `PB` đang được gọi là Pattern Break Pullback trong khi S9 dùng `PBP` cho tên đó ở **sách khác**. |
| SB | Xác định low1/low2 hoặc high1/high2 quanh EMA với `VOLMAN_SB_LEG2_WINDOWS=(2,)` | Chưa biểu diễn tường minh **break đầu thất bại rồi break thứ hai trong 1–6 nến** như S5 tr. 5; hai pivot hình học chưa đủ chứng minh SB theo slide. |
| Entry | Tính barrier và xác nhận nến đóng qua barrier, sau đó khớp tại **open nến kế** | S3/S4/S5 mô tả entry khi **giá phá mức nến tín hiệu**. Open nến kế có thể xa mức phá; cần xem giá khớp thực tế và spread trên từng khung. |
| SL | Đặt ngoài cụm rồi ép tối thiểu **0,95 ATR** tính từ close nến phá | S11 vẽ stop theo điểm vô hiệu cục bộ; sàn ATR đôi khi đẩy stop xa cấu trúc. S1 và S3 cho khoảng ATR nhưng khác nhau, không chứng minh sàn 0,95 ATR. |
| TP | 1,8R cho Forex/chỉ số hoặc 3R cho nhóm khác, tính từ close nến tín hiệu | Khác 1,5R mẫu ở S1/S9. Vì entry tại open nến kế, RR thực tế khác RR được gắn lúc tạo tín hiệu. |
| Dời SL | Swing hồi xác nhận + phá cực trị cũ, SL chỉ siết và có hiệu lực từ nến kế | Phù hợp nguyên tắc cấu trúc/tipping point hơn mốc +R; tham số pivot và ATR buffer vẫn là giả thuyết dự án. |

**Ưu tiên trước khi sửa chiến lược:** vẽ nhiều ví dụ **đạt và không đạt** cho từng DD/FB/SB/BB/RB/IRB/ARB ở dữ liệu cùng khung; lưu tọa độ biên nén, nến kích hoạt, entry thực, điểm vô hiệu và target phía trước. Với OHLC không thể biết thứ tự entry và SL/TP trong cùng một nến, nên ghi không xác định hoặc áp quy ước bảo thủ. Chỉ chọn thông số sau khi kiểm tra riêng trên dữ liệu 2024–2026 và chi phí giao dịch thật của từng khung.
