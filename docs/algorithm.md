# Quy tắc phân tích có thể tái lập

Phiên bản hiện tại: `wyckoff-rules/1.2.1`. Đây là bộ heuristic để nghiên cứu cấu trúc giá/volume, không mô phỏng toàn bộ phán đoán chủ quan của một chuyên gia Wyckoff.

## Thoát sớm theo cấu trúc (thử nghiệm)

Từ 1.2.1, ngưỡng 65 dùng `structure_score` trước điều chỉnh volume, không dùng điểm tổng đã trừ vì thiếu volume. Điểm/điều kiện Entry không thay đổi. Metadata phân biệt volume khả dụng với volume thực sự xác nhận mẫu; dữ liệu cũ thiếu metadata không được gán volume xác nhận. Trường hợp Gold thật được kiểm chứng trong `docs/verification/gold-real-exit.md`.

- Sự kiện ngược hướng điểm >=65 sau Entry tạo W: BUY theo dõi UT/UTAD/SOW/LPSY, SHORT theo dõi Spring/SOS/LPS.
- BUY gợi ý XL khi UT/UTAD rồi SOW trong tối đa 12 độ dài timeframe, hoặc SOW rồi LPSY liên kết đúng parent. SHORT gợi ý XS với Spring rồi SOS, hoặc SOS rồi LPS đúng parent. Cả hai sự kiện phải xảy ra sau Entry; bằng chứng trước Entry chỉ cho phép hạ xuống cảnh báo, không xác nhận thoát.
- Khi hai sự kiện cùng đóng nến, bằng chứng đủ điều kiện thoát có ưu tiên hiển thị hơn cảnh báo đơn lẻ. Quyết định có timestamp xác nhận; giá thoát lấy open của nến khả dụng kế tiếp đã đóng. Gap tại open vượt SL/TP ưu tiên trước; nếu open chưa chạm SL/TP thì thoát cấu trúc tại open trước các cực trị intrabar.
- Engine live, replay và research dùng cùng simulator; structure_exit tham gia R sau phí, equity, thống kê và giải phóng slot. Không dời SL động hoặc chốt từng phần. Vùng kế hoạch kết thúc tại nến thoát mới. Kế hoạch cũ chưa có exit_policy giữ kết quả chính sách cũ.
- Nhãn chart: B/S vào; XL/XS thoát sớm; W cảnh báo; TP1/SL chốt/cắt; ? thứ tự chưa rõ; E Entry; SP Spring; T Test. Đọc panel để xem đầy đủ bằng chứng và giá/giờ.

## Thời gian và tính nhân quả

- Chỉ nến đóng được dùng để xác nhận sự kiện. Nến đang chạy vẫn hiển thị trên chart.
- `time` là thời điểm mở nến sự kiện. `confirmed_at = time + độ dài khung` là thời điểm có thể biết sự kiện.
- Swing tại i−2 cần đủ năm nến từ i−4 tới i; chỉ xuất hiện khi nến i đóng. Đáy/đỉnh phải duy nhất trong cửa sổ.
- Mọi range và baseline dùng tối đa 48 nến trước nến đang phân loại. Không dùng phần bên phải tương lai.
- Replay nhận bộ nến đóng băng và chỉ phân tích prefix. Khi tua lùi, các sự kiện chưa được xác nhận bị loại khỏi kết quả.
- Nhật ký lưu revision, không ghi đè bản gốc trong bảng revision. Kế hoạch mới dùng ID source/symbol/timeframe/setup/time.

## Đặc trưng

- ATR: trung bình true range 14 nến; có xét gap so với giá đóng trước.
- Range: phân vị 12% của đáy và 88% của đỉnh trong cửa sổ trước đó, hạn chế ảnh hưởng một wick cực trị.
- Chất lượng range: tỷ lệ giá đóng nằm trong biên range; điều kiện Spring/UT tối thiểu 55%.
- RVOL: volume nến / trung vị volume 20 nến trước, cần ít nhất 15 volume hợp lệ.
- Không có volume không được coi là volume bằng 0. Các sự kiện cần volume không được tạo khi đầu vào không đủ.

## Sự kiện

| Sự kiện | Quy tắc cấu trúc chính |
|---|---|
| Spring | Low xuyên hỗ trợ hơn 0.08 ATR; close nằm lại trong range; close nằm ít nhất 55% chiều cao nến |
| UT / UTAD | High xuyên kháng cự hơn 0.08 ATR; close nằm lại trong range; close nằm dưới 45% chiều cao nến. Nhãn UTAD cần bối cảnh xu hướng trước tăng hơn 1 ATR |
| SOS | Close vượt kháng cự hơn 0.12 ATR, close trước chưa vượt, nến tăng |
| SOW | Close xuyên hỗ trợ hơn 0.12 ATR, close trước chưa xuyên, nến giảm |
| SC / BC | RVOL ≥ 1.8; biên nến ≥ 1.3 ATR; có nhịp trước cùng chiều và đóng rời cực trị |
| Test | Sau Spring/UT/UTAD 2–18 nến, kiểm tra biên trong 0.5 ATR, giữ cực trị và có nến phản ứng phù hợp |
| LPS / LPSY | Sau SOS/SOW 2–18 nến, retest biên đã phá, giữ cực trị sự kiện trước |
| AR | Sau SC/BC 2–18 nến, hồi/ngược chiều vượt 1 ATR tính từ cực trị sự kiện |

Điểm cơ sở tùy setup; cộng bằng chứng volume phù hợp cho Test/LPS/LPSY có RVOL < 0.9 hoặc SOS/SOW có RVOL > 1.2. Trừ 10 điểm khi thiếu RVOL. Tối đa 95 điểm. Điểm không phải xác suất thắng.

Pha A/B/C/D và bias đa khung là diễn giải quy tắc từ các sự kiện gần đây. Chưa khẳng định nhận diện đầy đủ pha E hoặc phân biệt chắc chắn tích lũy với tái tích lũy. Không ép dữ liệu vào một schematic có sẵn.

## Kế hoạch

- Entry tham chiếu: close của nến xác nhận. Vùng quan sát: ±0.12 ATR quanh Entry.
- SL: cực trị cấu trúc và nến sự kiện, cộng khoảng đệm 0.2 ATR.
- TP1: biên đối diện của range. Với breakout đã vượt biên cũ và không còn biên đối diện thuận hướng, dùng dự phóng 2R, ghi nhận đây là mục tiêu theo R.
- TP2/TP3 là dự phóng theo R/khoảng cách TP1, luôn xếp thứ tự nghiêm ngặt theo hướng lệnh; không được coi là ba mức cản thị trường đã xác minh.
- Kế hoạch đủ điều kiện khi R:R tới TP1 ≥ 1.5, risk không quá 5 ATR và điểm ≥ 60. Kế hoạch chưa đạt được giữ ở trạng thái theo dõi với lý do.
- Chờ vào tối đa 12 độ dài timeframe theo thời gian UTC sau xác nhận, kể cả giờ nghỉ thị trường; UI hiển thị timestamp hết hạn. Nếu cấu trúc vỡ trước khi Entry giao dịch thì hủy. Dữ liệu stale/delayed/unavailable chặn trạng thái tín hiệu mới.
- Kéo đường giá chỉ tạo bản chỉnh tay trong browser; không sửa kết quả nghiên cứu hoặc kế hoạch gốc.
- Vòng đời trên chart đánh giá từng kế hoạch đủ điều kiện độc lập, nên có thể có nhiều kịch bản đang mở/ngược hướng đồng thời. Backtest danh mục bên dưới áp dụng một kế hoạch tại một thời điểm. Nhãn BUY/SELL và TP1/SL là các điểm chạm tham chiếu từ nến đã đóng, không phải fill thực.
- UI thoát toàn bộ tại TP1/SL hoặc cấu trúc ngược trong mô phỏng, TP2/TP3 là các phương án mở rộng. `ambiguous_entry` chỉ hiện chú thích tại thời gian nến, không đặt điểm thoát ở một giá suy đoán. Hủy trước Entry có timestamp hủy riêng, không có thời gian thoát giao dịch.
- Vùng lịch sử kết thúc ở mép phải cột nến chứa `reference_outcome.exit_time`, không ở `expires_at`. Hết hạn chỉ chặn một Entry chưa xảy ra, không trì hoãn thoát TP/SL và không đóng một kế hoạch đã vào. Các đoạn giá đóng không có nhãn kéo tới trục giá hiện tại; chỉ tham gia auto-fit khi khoảng thời gian của chúng đang được xem.
- BTC Spot không cung cấp short: các nhãn SHORT là kịch bản phân tích giảm, không tuyên bố có thể thực thi trên tài khoản Spot.

## Backtest và kiểm định

- Backtest dùng cùng các kế hoạch nhân quả của engine, toàn bộ cửa sổ 1.000 nến, chỉ mô phỏng TP1.
- Chỉ xem xét entry từ nến kế tiếp sau xác nhận; giá phải thật sự giao mức Entry tham chiếu.
- Một kế hoạch chờ/đang mở tại một thời điểm, giữ chỗ từ lúc xác nhận và bỏ qua kế hoạch khác cho tới khi hủy/hết hạn/thoát. Quy tắc này tránh chọn giao dịch quá khứ bằng cách nhìn việc khớp ở tương lai. Kế hoạch đồng thời ưu tiên thứ tự ID ổn định. Lệnh mở được giữ đến SL/TP hoặc hết cửa sổ; lệnh mở không được tính là thắng/thua đã đóng.
- Sau khi đã vào: SL và TP trong cùng nến được đánh dấu ambiguous và dùng SL. Nếu ngay nến Entry có open khác Entry và chạm SL/TP, thứ tự không xác định: đánh dấu `ambiguous_entry`, loại khỏi closed metrics, không nhận TP hoặc dùng giá open trước Entry để tính SL. Nến mở đúng Entry mới có thể mô phỏng diễn biến sau open.
- Gap vượt SL sau entry dùng giá mở cửa xấu hơn mức SL, có thể mất quá 1R.
- Phí và trượt giá là bps của notional, tính cả vào/ra. Không mô phỏng bid/ask, funding, margin hay thanh lý.
- Holdout: 70% nến đầu là train, 30% cuối là test; ngưỡng do người dùng chọn không được tối ưu bằng test.
- Walk-forward: train mở rộng 40%/60%/80%, test 20% tiếp theo. Chọn ngưỡng trong 50/60/70/80 trên train bằng Net R − 0.5 × max drawdown, cần ≥3 giao dịch. Thiếu mẫu dùng ngưỡng người dùng và ghi rõ.
- Train/test/fold bắt đầu độc lập, không chuyển vị thế qua ranh giới. Các giao dịch còn mở ở cuối đoạn không tính vào closed metrics; cần đọc số lượng mẫu trước khi diễn giải.

Không có tuyên bố về hiệu quả sinh lời của các quy tắc này. Cần dữ liệu dài hơn, đúng sản phẩm/nguồn, và đánh giá ngoài mẫu đủ lớn trước khi dựa vào kết quả giao dịch.
