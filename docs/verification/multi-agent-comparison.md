# Kết quả phân tích và cải tiến bằng nhiều agent

Đã chạy ba nhóm nghiên cứu độc lập và một agent review cuối. Chưa có thuật toán đạt đồng thời mục tiêu lợi nhuận sau phí, tần suất, drawdown, vốn $1000 và tính ổn định qua giai đoạn khác. Không promote một ứng viên chỉ vì khung hoặc giai đoạn thắng. Đã tích hợp sửa lỗi thực thi, version hóa mô hình khớp giá và hỗ trợ profile hợp đồng rõ ràng; các thuật toán nghiên cứu vẫn tách khỏi strategy trên chart.

## Phân công và thay đổi thực tế

|Nhóm|Phạm vi|Kết quả|
|---|---|---|
|Execution/data audit|Gap, phí, contract, nguồn giá, coverage|Tìm lỗi pending open xuyên SL rồi retouch Entry; tìm thông số công bố Gold micro; chỉ rõ options reference không phải MT5 bid/ask|
|Entry/regime|3giả thuyết đã freeze: range_test, trend_pullback, regime_hybrid|Range có biên cố định và Spring/UT→Test; trend dùng HTF đã đóng; không ép đảo chiều range phải cùng EMA|
|Exit management|3giả thuyết đã freeze và fixed3Rbaseline|Chandelier3ATR, breakeven sau phí, thoát khi breakout thất bại; stop chỉ đổi sau close và hiệu lực nến kế|
|Final review|Core, causal HTF/stop, sizing, phí, receipt|Không còn lỗi chặn;55panel đối chiếu khớp số lệnh và netR|

Lỗi khớp lệnh đã được tái hiện bằng test BUY/SHORT fail rồi sửa: nếu open đã xuyên SL của lệnh chờ touch-entry, hủy trước khi xét retouch Entry. Không tạo một lệnh vào/thoát không rõ thứ tự từ setup đã bị vô hiệu. Phiên bản thực thi mới reference-fill/1.1.0 được gắn trong outcome/backtest/analysis/health/account; version phân loại tín hiệu giữ nguyên. Audit tìm0trường hợp lỗi này trong cohort ambiguous V1 May–Dec đã được admit, nên không quy nguyên nhân thua lịch sử cho lỗi này. Các báo cáo cũ giữ nguyên snapshot.

## Dữ liệu và giả định chung

Nguồn:18,052nến15m Deriv được xác minh SHA,201khoảng trống được giữ lại (phần lớn lịch đóng cửa), một revision close được ghi rõ trong coverage. Đây là public options reference OHLC, chưa phải lịch sử MT5 bid/ask thực thi. Không bịa volume hoặc lấp gap. Intraday dùng200nến context; native daily có99prior, ngoại lệ được giữ trong JSON.

Mức phí7bps/chiều và stress15bps/chiều là kịch bản nghiên cứu chưa hiệu chỉnh theo tài khoản broker của người dùng. Tất cả entry gates vẫn dùng7bps để so sánh đường đi của cùng strategy; stress không âm thầm thay threshold. Không dùng minimumspread được công bố thay cho spread lịch sử.

Profile standard mặc định giữ nguyên100oz/lot, minimum/step1oz. Profile micro được mô phỏng riêng:1oz/lot, minimum0.1oz, step0.1oz là giả định chưa xác minh. [Bảng Deriv primary đã index](https://deriv.com/ar/markets/commodities) công bố XAUUSDmicro1XAU/lot và minimum0.1lot; bản index không xác nhận availability/step hoặc điều kiện tài khoản hiện tại. Các mức leverage100vàmargin cap30% giữ nguyên giữa hai profile để cô lập ảnh hưởng sizing. Không khẳng định đây là tài khoản MT5 của người dùng.

Mọi tài khoản khởi điểm$1000; risk1%chính và2%sensitivity, không phải khuyến nghị tăng rủi ro. Sizing tại open thật của nến kế tiếp, làm tròn xuống theo step, tính phí hai chiều. Không swaps trong kịch bản gốc. Drawdown tài khoản là mark-to-market tại close nến; không phải intrabarmaximum. Dynamic-account receipts dùng cùng giả định, dù không lặp lại trường drawdown_basis/version trong từng row. Account stress có thể đổi tập lệnh do sizing, nên equity stress không buộc giảm đơn điệu so với base.

May–Dec đã được quan sát nhiều lần: kết quả exploratory. Root đã đo thêm March15–Apr30 sau khi các agent freeze quy tắc; đây là historical cross-period panel mới đo, không phải prospective/pristineholdout. Panel bắt đầu March15 00:00UTC và kết thúc đúng May1 00:00UTC+7 (April30 17:00UTC), không chồng7giờ với study cũ. Câu 'March–April reserved/untouched' trong báo cáo từng agent mô tả thời điểm bàn giao cho root; báo cáo tổng hợp này thay thế trạng thái đó. March chỉ15m/30m/1h có200prior;4h46prior vàdailykhông đủ, loại rõ ràng. Không chạy grid kết hợp3entry×3exit sau khi thấy kết quả.

## Toàn bộ so sánh May-Dec

E: entry/regime với fixedexit; X: exit policy trên cùng entry baseline breakout20/risk1.5. Mỗi dòng là portfolio liên tục riêng, không cộng tổng R giữa khung/candidate. Paired-entry exit analysis nằm trong agent-exits-report.md và không phải portfolio một slot.

|Frame|Candidate|Closed / open|Net7bps R|Stress15bps R|Std1oz equity1%|Micro equity1% / closed|Micro stress equity1%|
|---|---|---:|---:|---:|---:|---:|---:|
|15m|entry:range_test|191 / 0|-47.59|-148.07|$1000.00|$731.29 / 191|$567.07|
|15m|entry:trend_pullback|146 / 0|-37.29|-102.83|$1000.00|$801.05 / 146|$684.06|
|15m|entry:regime_hybrid|196 / 0|-28.15|-128.78|$1000.00|$850.37 / 196|$588.44|
|15m|exit:fixed3r|241 / 1|-53.03|-162.13|$1000.00|$749.10 / 235|$456.82|
|15m|exit:chandelier3atr|272 / 0|-88.41|-217.79|$1000.00|$560.56 / 282|$352.71|
|15m|exit:net_breakeven|281 / 0|-97.64|-228.39|$1000.00|$551.09 / 299|$326.57|
|15m|exit:failed_breakout|317 / 0|-128.42|-276.55|$1000.00|$461.50 / 335|$303.66|
|30m|entry:range_test|109 / 1|-43.80|-89.25|$1000.00|$758.72 / 109|$659.29|
|30m|entry:trend_pullback|76 / 0|-24.79|-50.58|$1000.00|$886.69 / 77|$788.32|
|30m|entry:regime_hybrid|115 / 1|-47.44|-94.81|$1000.00|$742.05 / 115|$640.26|
|30m|exit:fixed3r|150 / 1|-7.91|-55.93|$1000.00|$960.03 / 150|$770.55|
|30m|exit:chandelier3atr|155 / 0|-21.08|-72.61|$1000.00|$862.94 / 155|$719.98|
|30m|exit:net_breakeven|164 / 0|-17.87|-71.19|$1000.00|$901.53 / 164|$717.06|
|30m|exit:failed_breakout|175 / 1|-21.36|-77.96|$1000.00|$867.23 / 175|$699.87|
|1h|entry:range_test|45 / 1|+3.47|-7.52|$1000.00|$1005.13 / 45|$947.04|
|1h|entry:trend_pullback|43 / 0|-4.26|-13.84|$1000.00|$965.01 / 43|$934.37|
|1h|entry:regime_hybrid|45 / 1|+7.61|-3.28|$1000.00|$1036.47 / 45|$967.66|
|1h|exit:fixed3r|73 / 1|-3.26|-19.54|$1000.00|$957.95 / 73|$888.33|
|1h|exit:chandelier3atr|71 / 1|+0.85|-15.64|$1000.00|$1011.46 / 71|$917.23|
|1h|exit:net_breakeven|79 / 1|+0.88|-16.92|$1000.00|$1007.80 / 79|$903.87|
|1h|exit:failed_breakout|81 / 0|-2.61|-20.91|$1000.00|$967.04 / 81|$882.16|
|4h|entry:range_test|13 / 0|+10.05|+8.74|$1000.00|$1066.33 / 13|$1048.18|
|4h|entry:trend_pullback|11 / 0|-0.74|-1.84|$1000.00|$1009.65 / 10|$981.80|
|4h|entry:regime_hybrid|14 / 0|+8.99|+7.61|$1000.00|$1057.84 / 14|$1039.12|
|4h|exit:fixed3r|13 / 0|+1.64|+0.37|$1000.00|$1029.74 / 20|$1020.68|
|4h|exit:chandelier3atr|16 / 0|+1.74|+0.03|$1000.00|$1006.82 / 18|$992.01|
|4h|exit:net_breakeven|19 / 0|+4.56|+2.56|$1000.00|$1026.91 / 21|$1001.94|
|4h|exit:failed_breakout|12 / 0|+0.89|-0.21|$1000.00|$1030.91 / 18|$1034.18|
|1d|entry:range_test|3 / 0|-3.09|-3.20|$1000.00|$1000.00 / 0|$1000.00|
|1d|entry:regime_hybrid|3 / 0|-3.09|-3.20|$1000.00|$1000.00 / 0|$1000.00|
|1d|exit:fixed3r|4 / 0|-0.14|-0.29|$1000.00|$990.74 / 1|$990.16|
|1d|exit:chandelier3atr|4 / 0|-0.95|-1.12|$1000.00|$990.74 / 1|$990.16|
|1d|exit:net_breakeven|4 / 0|-1.03|-1.20|$1000.00|$990.74 / 1|$990.16|
|1d|exit:failed_breakout|4 / 0|+0.86|+0.70|$1000.00|$990.74 / 1|$990.16|

### Chi phí hòa vốn và độ bất định của cùng cohort

Breakeven bps tính từ grossR và tổng(entry+exit)/risk của chính các lệnh đóng. Đây là mức phí hòa vốn có điều kiện trên cohort cố định, không phải mức phí broker đo được hay kết quả của portfolio được chọn lại. CI mô tả trung bình netR/lệnh bằng circularblocks5trades,1000samples,seed20261209; không điều chỉnh cho việc đã thử nhiều giả thuyết. Dưới20lệnh được đánh dấu ít mẫu; CI dương cũng không đủ để promote trên dữ liệu đã dùng nhiều lần.

|Frame|Candidate|Mean netR|95% descriptive interval|Breakeven bps/side|Sample|
|---|---|---:|---|---:|---|
|15m|entry:range_test|-0.249|[-0.517, +0.023]|3.21|≥20|
|15m|entry:trend_pullback|-0.255|[-0.576, +0.064]|2.45|≥20|
|15m|entry:regime_hybrid|-0.144|[-0.425, +0.151]|4.76|≥20|
|15m|exit:fixed3r|-0.220|[-0.438, +0.020]|3.11|≥20|
|15m|exit:chandelier3atr|-0.325|[-0.534, -0.096]|1.53|≥20|
|15m|exit:net_breakeven|-0.347|[-0.536, -0.139]|1.03|≥20|
|15m|exit:failed_breakout|-0.405|[-0.565, -0.236]|0.06|≥20|
|30m|entry:range_test|-0.402|[-0.885, +0.071]|gross không dương|≥20|
|30m|entry:trend_pullback|-0.326|[-0.703, +0.081]|gross không dương|≥20|
|30m|entry:regime_hybrid|-0.413|[-0.844, +0.082]|gross không dương|≥20|
|30m|exit:fixed3r|-0.053|[-0.335, +0.251]|5.68|≥20|
|30m|exit:chandelier3atr|-0.136|[-0.390, +0.106]|3.73|≥20|
|30m|exit:net_breakeven|-0.109|[-0.350, +0.171]|4.32|≥20|
|30m|exit:failed_breakout|-0.122|[-0.323, +0.109]|3.98|≥20|
|1h|entry:range_test|+0.077|[-0.582, +0.752]|9.53|≥20|
|1h|entry:trend_pullback|-0.099|[-0.547, +0.296]|3.44|≥20|
|1h|entry:regime_hybrid|+0.169|[-0.431, +0.817]|12.59|≥20|
|1h|exit:fixed3r|-0.045|[-0.394, +0.338]|5.40|≥20|
|1h|exit:chandelier3atr|+0.012|[-0.349, +0.417]|7.41|≥20|
|1h|exit:net_breakeven|+0.011|[-0.287, +0.326]|7.39|≥20|
|1h|exit:failed_breakout|-0.032|[-0.329, +0.298]|5.86|≥20|
|4h|entry:range_test|+0.773|[-0.137, +1.489]|68.50|<20: ít mẫu|
|4h|entry:trend_pullback|-0.067|[-0.435, +0.576]|1.66|<20: ít mẫu|
|4h|entry:regime_hybrid|+0.642|[-0.194, +1.355]|59.07|<20: ít mẫu|
|4h|exit:fixed3r|+0.126|[-0.462, +0.450]|17.36|<20: ít mẫu|
|4h|exit:chandelier3atr|+0.108|[-0.173, +0.440]|15.14|<20: ít mẫu|
|4h|exit:net_breakeven|+0.240|[-0.126, +0.604]|25.28|<20: ít mẫu|
|4h|exit:failed_breakout|+0.074|[-0.520, +0.649]|13.46|<20: ít mẫu|
|1d|entry:range_test|-1.031|[-1.031, -1.031]|gross không dương|<20: ít mẫu|
|1d|entry:regime_hybrid|-1.031|[-1.031, -1.031]|gross không dương|<20: ít mẫu|
|1d|exit:fixed3r|-0.034|[-0.034, -0.034]|gross không dương|<20: ít mẫu|
|1d|exit:chandelier3atr|-0.239|[-0.239, -0.239]|gross không dương|<20: ít mẫu|
|1d|exit:net_breakeven|-0.257|[-0.257, -0.257]|gross không dương|<20: ít mẫu|
|1d|exit:failed_breakout|+0.215|[+0.215, +0.215]|50.93|<20: ít mẫu|
## Toàn bộ so sánh March-April

E: entry/regime với fixedexit; X: exit policy trên cùng entry baseline breakout20/risk1.5. Mỗi dòng là portfolio liên tục riêng, không cộng tổng R giữa khung/candidate. Paired-entry exit analysis nằm trong agent-exits-report.md và không phải portfolio một slot.

|Frame|Candidate|Closed / open|Net7bps R|Stress15bps R|Std1oz equity1%|Micro equity1% / closed|Micro stress equity1%|
|---|---|---:|---:|---:|---:|---:|---:|
|15m|entry:range_test|34 / 1|+1.16|-12.47|$1000.00|$996.36 / 34|$950.23|
|15m|entry:trend_pullback|34 / 0|-9.21|-22.03|$1000.00|$940.17 / 34|$919.48|
|15m|entry:regime_hybrid|39 / 1|-1.19|-16.36|$1000.00|$981.93 / 39|$934.30|
|15m|exit:fixed3r|55 / 0|-12.88|-33.19|$1000.00|$926.03 / 55|$863.11|
|15m|exit:chandelier3atr|63 / 0|-21.77|-48.30|$1000.00|$870.18 / 63|$813.81|
|15m|exit:net_breakeven|71 / 0|-28.72|-57.52|$1000.00|$831.29 / 71|$782.04|
|15m|exit:failed_breakout|72 / 0|-20.44|-48.84|$1000.00|$884.79 / 72|$802.52|
|30m|entry:range_test|14 / 1|-4.65|-8.28|$1000.00|$965.41 / 14|$963.50|
|30m|entry:trend_pullback|17 / 0|+6.14|+0.62|$1000.00|$1037.25 / 17|$995.60|
|30m|entry:regime_hybrid|15 / 1|-1.86|-5.70|$1000.00|$985.03 / 15|$972.55|
|30m|exit:fixed3r|30 / 0|-6.17|-13.43|$1000.00|$948.26 / 30|$948.61|
|30m|exit:chandelier3atr|33 / 0|-10.55|-20.26|$1000.00|$919.14 / 33|$918.82|
|30m|exit:net_breakeven|35 / 0|-12.37|-22.21|$1000.00|$906.08 / 35|$917.43|
|30m|exit:failed_breakout|37 / 0|-13.82|-24.14|$1000.00|$908.63 / 37|$906.19|
|1h|entry:range_test|10 / 1|-9.05|-11.32|$1000.00|$951.73 / 10|$950.74|
|1h|entry:trend_pullback|6 / 0|+1.16|+0.24|$1000.00|$990.55 / 9|$984.15|
|1h|entry:regime_hybrid|12 / 0|-7.37|-10.02|$1000.00|$954.70 / 12|$948.14|
|1h|exit:fixed3r|16 / 0|+5.32|+2.18|$1000.00|$1018.82 / 16|$1025.97|
|1h|exit:chandelier3atr|17 / 0|+5.31|+1.49|$1000.00|$1021.92 / 17|$1013.77|
|1h|exit:net_breakeven|18 / 0|+4.12|+0.64|$1000.00|$999.63 / 18|$1010.00|
|1h|exit:failed_breakout|22 / 0|+3.93|-0.52|$1000.00|$1007.99 / 22|$998.73|

### Chi phí hòa vốn và độ bất định của cùng cohort

Breakeven bps tính từ grossR và tổng(entry+exit)/risk của chính các lệnh đóng. Đây là mức phí hòa vốn có điều kiện trên cohort cố định, không phải mức phí broker đo được hay kết quả của portfolio được chọn lại. CI mô tả trung bình netR/lệnh bằng circularblocks5trades,1000samples,seed20261209; không điều chỉnh cho việc đã thử nhiều giả thuyết. Dưới20lệnh được đánh dấu ít mẫu; CI dương cũng không đủ để promote trên dữ liệu đã dùng nhiều lần.

|Frame|Candidate|Mean netR|95% descriptive interval|Breakeven bps/side|Sample|
|---|---|---:|---|---:|---|
|15m|entry:range_test|+0.034|[-0.579, +0.797]|7.68|≥20|
|15m|entry:trend_pullback|-0.271|[-0.961, +0.352]|1.26|≥20|
|15m|entry:regime_hybrid|-0.030|[-0.688, +0.630]|6.37|≥20|
|15m|exit:fixed3r|-0.234|[-0.740, +0.360]|1.93|≥20|
|15m|exit:chandelier3atr|-0.346|[-0.810, +0.216]|0.43|≥20|
|15m|exit:net_breakeven|-0.405|[-0.816, +0.015]|gross không dương|≥20|
|15m|exit:failed_breakout|-0.284|[-0.664, +0.118]|1.24|≥20|
|30m|entry:range_test|-0.332|[-0.586, -0.067]|gross không dương|<20: ít mẫu|
|30m|entry:trend_pullback|+0.361|[-0.356, +1.102]|15.90|<20: ít mẫu|
|30m|entry:regime_hybrid|-0.124|[-0.590, +0.215]|3.13|<20: ít mẫu|
|30m|exit:fixed3r|-0.206|[-0.735, +0.394]|0.21|≥20|
|30m|exit:chandelier3atr|-0.320|[-0.754, +0.160]|gross không dương|≥20|
|30m|exit:net_breakeven|-0.354|[-0.759, +0.164]|gross không dương|≥20|
|30m|exit:failed_breakout|-0.374|[-0.888, +0.169]|gross không dương|≥20|
|1h|entry:range_test|-0.905|[-1.222, -0.583]|gross không dương|<20: ít mẫu|
|1h|entry:trend_pullback|+0.194|[-0.492, +0.880]|17.03|<20: ít mẫu|
|1h|entry:regime_hybrid|-0.615|[-1.227, +0.080]|gross không dương|<20: ít mẫu|
|1h|exit:fixed3r|+0.332|[-0.710, +1.602]|20.58|<20: ít mẫu|
|1h|exit:chandelier3atr|+0.312|[-0.916, +2.080]|18.13|<20: ít mẫu|
|1h|exit:net_breakeven|+0.229|[-0.556, +1.292]|16.47|<20: ít mẫu|
|1h|exit:failed_breakout|+0.179|[-0.685, +1.122]|14.07|≥20|

## Kết luận từ so sánh chung

1h hybrid May–Dec:45closed,+7.61R nhưng stress-3.28R; micro1% từ$1000→$1036.47, stress$967.66. March–April cùng candidate-7.37R, micro$954.70. Không ổn định qua thời kỳ.

4h range May–Dec:13closed,+10.05R, stress+8.74R; micro1%$1066.33, stress$1048.18. Đây là tăng khả năng chia lệnh so với standard1oz không vào được lệnh, nhưng vẫn chỉ13mẫu, Sep–Dec cohort âm, March4hthiếucontext. Không đủ gọi là tối ưu hay hiệu quả bền vững.

Các15m/30m entry mới có76–196closed nhưng vẫn thua trong May–Dec. Các exit mới không cứu được lợi thế tổng quát của entry yếu; thậm chí thoát sớm có thể giải phóng slot cho thêm lệnh thua. Không tăng số lệnh bằng cách bỏ phí/rủi ro để báo xanh.

Lợi ích đã có bằng chứng: sửa sai trạng thái pending, tách range reversal/trend confirmation, trailing không nhìn trước, sizing hỗ trợ profile nhỏ hơn có kiểm tra, receipts phân biệt standard/micro/costs, và một bộ nghiên cứu đối chiếu được. Mục tiêu thuật toán sinh lợi đủ tần suất vẫn chưa đạt. Các strategy nghiên cứu không tự trở thành gợi ý trade đang triển khai. Cần profile broker thực tế và forward paper observations mới để kết luận hiệu quả; không tái gọi các cửa sổ này là holdout mới.

## Tài liệu và tái lập

- agent-execution-audit.md: nguồn dữ liệu, hợp đồng/phí, gap bug và coverage.
- agent-entries-research.md/json: mọi giả thuyết entry, branch, coverage và cohort.
- agent-exits-report.md/results.json: paired versus continuous và mọi policy exit.
- multi-agent-comparison.json:55panels, toàn bộ outcomes/open/cancelled/unfilled, account1%/2%standard/micro, funnels/monthlyequity, coverage và uncertainty.
- multi-agent-ledgers.json.gz: fullreference/accountrecords. agent-entries-trades.json.gz vàagent-exits-ledgers.json.gz giữ chi tiết từng agent. Reference exit rows có stop decision timestamps; account rows giữ fills/quantity/P&L gọn hơn.

```powershell
$env:PYTHONPATH='backend'
.venv/Scripts/python -m scripts.research_entries
.venv/Scripts/python -m scripts.research_exits
.venv/Scripts/python -m scripts.compare_agents
.venv/Scripts/python -m scripts.report_agents
.venv/Scripts/python -m pytest -q
```

Cần rawdata/studycapture local đã hash trong manifest; cache không commit và recollect có thể sửa candle. Các script tạo JSON đầy đủ tại local và gzip deterministic để commit ledger, không bỏ bản ghi thua. Báo cáo cũ không bị ghi đè bằng số sửa mới.
