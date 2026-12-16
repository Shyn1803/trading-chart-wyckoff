# Entry, SL và TP từ 9 tài liệu đầu

**Cập nhật:** Thư viện hiện có 76 tài liệu. Bản này chỉ tổng hợp 9 tài liệu được gửi đợt đầu. Đọc [phân tích Volman chi tiết](VOLMAN_DEEP_DIVE.md) để xem bộ setup DD/FB/SB/BB/RB/IRB/ARB trong loạt slide mới, và [danh mục toàn bộ](CATALOG.md) để tra từng nguồn. Các báo cáo chuyên đề còn lại được liên kết trong [README](README.md).

**Đính chính phạm vi TP:** câu “không có TP cố định” bên dưới chỉ nói về **hai bộ slide tổng quan của đợt đầu**. Sách gốc *Forex Price Action Scalping* đặt target **10 pip** và stop ban đầu **10 pip** cho EURUSD 70 tick; slide scalping #1 của Nhật Hoài lại đưa ví dụ **TP 1,5R, SL 1,5–2 ATR**. Không chuyển các con số đó nguyên xi sang XAUUSD hoặc mọi khung thời gian. [Báo cáo đối chiếu nguồn](VOLMAN_DEEP_DIVE.md), [sách gốc tr. PDF 29](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf#page=29).

Nguồn chính là 8 bộ slide PDF trong [danh mục](README.md). Đây là bản đọc quy tắc trong slide, **chưa phải kết quả backtest**. Các quy tắc không có trong slide được ghi rõ là chưa xác định. Số trang dưới đây tính theo trang PDF, bắt đầu từ 1.

## 1. Bob Volman

Hai bộ slide dùng ý tưởng **giá co hẹp rồi phá vỡ**. Bản áp dụng cho chứng khoán tách ba phần: hướng, thời điểm, xác nhận (tr. 6); chỉ mua khi giá đóng trên EMA21 và EMA21 dốc lên, chỉ bán khi ngược lại; khi EMA21 phẳng và giá cắt qua lại thì xác định range (tr. 7). Các dạng nén có thể dựa vào đường hồi, hỗ trợ/kháng cự hoặc cạnh hộp (tr. 9). Đó là **đường của cụm nén hiện tại**, không phải bất kỳ đường nối nhiều đỉnh/đáy xa nhau trên chart. [Slide chứng khoán](01_bob_volman/Bob_Volman_PA_trên_thị_trường_stock_Mỹ_Việt_Nhật_Hoài.pdf).

| Setup trong slide | Entry | SL ban đầu | TP / thoát |
| --- | --- | --- | --- |
| DD, Doji đôi | Trong xu hướng, một nhịp hồi nông, chéo và hài hòa gần EMA21; mua khi giá vượt đỉnh cặp doji, bán đối xứng khi phá đáy. Tổng quan Volman tr. 4–5. | Dưới đáy cặp doji/đáy hồi gần nhất cho lệnh mua; đối xứng cho lệnh bán (tr. 5). | Slide **không định nghĩa** mức TP cố định. |
| BB, Block Break | Cụm nến bị chặn trong một block; đặt lệnh theo hướng phá cạnh block, sau khi nén hoàn chỉnh. Tổng quan tr. 9–12. | Dưới đáy nén gần nhất cho lệnh mua, trên đỉnh nén gần nhất cho lệnh bán; hình tr. 9 đặt SL sát phần cuối block, không ở biên xa của cả vùng. | Không có TP cố định. |
| RB, Range Break | Vùng tích lũy dài hơn block; vào khi phá cạnh range theo hướng hợp lệ. Tổng quan tr. 13–16. | Sau lần thử cạnh range gần nhất, dựa trên hình ở tr. 13; không mặc định đặt qua toàn bộ chiều cao range. | Không có TP cố định. |
| Biến thể chứng khoán | Cổ phiếu: 1/2 vị thế bằng lệnh stop khi nến mạnh kết thúc cú nén, 1/2 còn lại bằng lệnh market khi volume nến khớp ≥ trung bình 20 ngày. Chỉ số: toàn bộ bằng lệnh stop sau nến mạnh. Slide chứng khoán tr. 11. | Bộ slide này không cho một công thức SL ban đầu chung cho mọi setup. | Không cho một công thức TP chung. Hình tr. 13 nêu pin bar giảm lớn là tín hiệu dời SL, nhưng chưa xác định chính xác mức mới. |

Các sơ đồ DD/BB/RB trong bộ slide chỉ vẽ **lệnh mua**. Quy tắc bán đối xứng trong bảng là suy luận để thiết kế thuật toán, chưa được sơ đồ này trực tiếp chứng minh.

Tổng quan Volman tr. 28 nói ưu tiên cắt lỗ, bảo vệ hòa vốn, bảo vệ lợi nhuận, song **không cho điều kiện kích hoạt và giá SL mới cụ thể**. Trong sách gốc *Forex Price Action Scalping*, chương 14, Volman mô tả việc dời stop theo **tipping point** của cấu trúc giá; hòa vốn có thể là hệ quả, không phải mốc R để tự động kéo stop. Vì vậy thuật toán nên chỉ dời sau khi cấu trúc thuận chiều được xác nhận, tới phía sau đáy/đỉnh cấu trúc mới và chỉ siết theo hướng giảm rủi ro. Cần backtest quy tắc định lượng hóa này; slide tự nó chưa đủ để suy ra tham số số nến hay khoảng đệm. [Sách gốc, chương 14](https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf#page=256).

**Giới hạn đối với dự án:** các slide này minh họa DD/BB/RB, **không định nghĩa đầy đủ** bộ BB/PS/SB/PB mà dự án đang dùng. Không thể lấy hình DD hoặc RB để coi là bằng chứng cho PS/SB/PB. Slide dùng EMA21; nếu hệ thống giữ EMA20 theo yêu cầu hiện tại, đó là tham số chuyển thể cần ghi rõ và kiểm nghiệm. Không lấy SL/TP của Fader hay Turtle Soup để gán cho Volman.

**Đối chiếu code hiện tại:** [gold_breakout.py](../../backend/app/analysis/gold_breakout.py) có thứ tự BB → PS → SB → PB và đã dời SL theo swing xác nhận, không dựa vào +R. Tuy nhiên code thực thi entry tại **open nến kế**, dù đã tính biên phá của mẫu; do đó giá vào có thể khác điểm phá mà slide mô tả. Code còn ép SL tối thiểu cách giá đóng **0,95 ATR**, rồi đặt TP **1,8R hoặc 3R** từ giá đóng nến tín hiệu; các ngưỡng này là lựa chọn của dự án, **không có trong bộ slide Volman**. Giá khớp open nến kế khác giá đóng cũng khiến RR thực nhận khác RR danh nghĩa. Đây là các điểm cần đối chiếu bằng ảnh từng lệnh và backtest trước khi coi là Volman chuẩn.

## 2. Các phương pháp độc lập

| Phương pháp | Bối cảnh và Entry | SL | TP / thoát | Nguồn |
| --- | --- | --- | --- | --- |
| Fader (Kathy Lien) | D1 ADX(14) < 35 và lý tưởng đang giảm; canh H1. Mua sau khi giá xuyên đáy hôm trước ≥15 pip, đặt buy stop **trên đỉnh hôm trước 15 pip**; bán sau khi xuyên đỉnh hôm trước ≥15 pip, sell stop **dưới đáy hôm trước 15 pip**. | Tối đa 30 pip từ entry theo slide. | 60 pip, tức 2R nếu SL thực sự 30 pip. Ví dụ tr. 10 có dời về hòa vốn sau mục tiêu đầu tiên nhưng slide không xác định quy tắc chung. | [Fader, tr. 7–10](03_pha_vo_gia/Giao_dịch_phá_vỡ_giả_như_Bank_Trader_20261028090402.pdf) |
| Turtle Soup (bản slide) | Phá cực trị 20 ngày rồi đảo chiều. Buy stop ở đỉnh nến đảo chiều/nến mới nhất; nếu không khớp, hủy và dời tới đỉnh nến mới. Bán đối xứng ở đáy nến. | Mua dưới đáy mới của 20 ngày; bán trên đỉnh mới của 20 ngày. | Đóng ở giá mở cửa ngày thứ 8, không có TP giá cố định. | [Turtle Soup, tr. 4–6](04_scalping_khac/chiến_lược_scalping_phù_thủy_44_năm_Nhật_Hoài_Trader.pdf) |
| ADX Gapper | ADX(12) >30, DI(28) xác định hướng. Mua nếu gap xuống dưới đáy hôm trước nhưng sau đó vượt lại đáy ấy qua buy stop; bán đối xứng sau gap trên đỉnh hôm trước. | Slide ghi mua: dưới đáy phiên hiện tại. SL bán trên đỉnh phiên hiện tại là suy luận đối xứng, chưa ghi cụ thể. | Chốt trước khi đóng phiên; slide cho phép giữ qua đêm nếu đóng mạnh và nhắc trailing stop, **không có công thức trailing**. | [ADX Gapper, tr. 4–8](04_scalping_khac/2_Chiến_Lược_Scalping_Theo_Phong_Cách_Quản_Lý_Quỹ_20260923093210.pdf) |
| Wolfe Waves | Xác định các điểm 1–4 theo hình học của slide; kéo dài đường 1–3 tới điểm 5 đảo chiều dự kiến. | Sơ đồ mua: dưới điểm 5. Chưa có quy tắc bán cụ thể trong slide. | Đường EPA nối 1–4; slide nhắc dời hòa vốn sớm nhưng không có điều kiện định lượng. | [Wolfe Waves, tr. 12–14](04_scalping_khac/2_Chiến_Lược_Scalping_Theo_Phong_Cách_Quản_Lý_Quỹ_20260923093210.pdf) |

Các con số 15/30/60 pip của Fader là thông số **ngoại hối trong slide**, không thể mang nguyên sang XAUUSD hay mọi khung thời gian. Bản Turtle Soup trong slide cũng là cách trình bày lại; cần đối chiếu sách gốc trước khi gọi nó là quy tắc nguyên bản.

## 3. Tài liệu bổ trợ và điều không thể suy ra

- [Mô hình nến Nhật](02_mo_hinh_nen/MÔ%20HÌNH%20NẾN%20NHẬT%20-%20NHẬT%20HOÀI%20TRADER.pdf), tr. 8–17: chính slide nói nến đơn lẻ không đủ để giao dịch. Thân dài cho biết động lượng, râu dài cho biết sự từ chối/chưa chắc chắn; dùng để đánh giá chất lượng nến phá và dấu hiệu thất bại, **không tự tạo entry/SL/TP**.
- [6 cách tăng winrate](05_quan_ly_rui_ro/6%20cách%20tăng%20winrate--Nhật%20Hoài%20Trader.pdf), tr. 2, 4–5, 8: backtest, tuân thủ điều kiện, đặt setup trong bối cảnh và so khung lớn. Không có mức SL/TP hay tỷ lệ thắng kiểm chứng.
- [Stop loss, buy and hold, DCA](05_quan_ly_rui_ro/stop%20loss%20vs%20buyhold%20vs%20dca1--Nhật%20Hoài%20Trader%20(1).pdf), tr. 2–3, dẫn nghiên cứu cổ phiếu Stockholm 1998–2009. Luận văn gốc báo **trailing 15% = 73,91%**, **trailing 20% = 63,60%**, buy and hold = 1,29% trong mẫu của họ; câu “15–20% đều đạt 73,91%” trên slide là diễn đạt thiếu chính xác. Đây không phải cơ sở cho SL 15% của scalping vàng. [Luận văn gốc, bảng 1](https://lup.lub.lu.se/luur/download?fileOId=2435595&func=downloadFile&recordOId=1474565).
- [Backtest template](06_backtest/BACKTEST%20TEMPLATE--NhatHoaiTrader.xlsx) chỉ là biểu mẫu: phần Entry Rules và Exit Rules để trống, không có log lệnh, công thức hiệu suất hay kết quả. Không thể lấy winrate hoặc RR từ file này.

## 4. Quy tắc triển khai nên kiểm chứng trong dự án

1. Chọn một setup có hình học xác định từ **chỉ các nến đã đóng**: biên nén, swing gần nhất, nến kích hoạt. Với Volman cần ưu tiên vẽ đúng cụm BB/PS/SB/PB hiện tại rồi đối chiếu từng ảnh; tài liệu ở đây chưa đủ để xác nhận toàn bộ bốn setup.
2. Entry stop trên mức phá của **chính mẫu nén**, kèm chi phí spread và điều kiện nến phá có lực; không vào vì một đường trendline rộng, không liên quan đến mẫu.
3. SL ban đầu sau điểm vô hiệu gần nhất của mẫu, có đệm biến động/spread hợp lý; kiểm tra trên dữ liệu cùng khung. Dời SL chỉ sau tipping point được xác nhận và không nới SL. **Không dùng mốc +R làm điều kiện dời.**
4. TP/thoát của Volman phải là một giả thuyết nghiên cứu riêng: trở ngại cấu trúc gần nhất, phá thất bại, hoặc thoát theo cấu trúc. Slide không cung cấp một TP mặc định để chép vào code.
5. Mỗi lệnh backtest phải có timestamp nến thật, giá khớp, spread, thứ tự xảy ra entry/SL/TP và lý do dời stop. Nếu chỉ có OHLC và cả SL lẫn TP nằm trong cùng nến, ghi là không xác định hoặc áp quy ước bảo thủ; không báo lợi nhuận từ thứ tự chưa biết.
