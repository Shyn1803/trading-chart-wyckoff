# Thiết kế sản phẩm: Chart phân tích Wyckoff cho Gold và BTC

## Mục tiêu và phạm vi

Ứng dụng phân tích nâng cao, lấy chart làm trung tâm. Giao diện và thao tác theo bố cục quen thuộc của TradingView; tự vẽ cấu trúc Wyckoff, phân tích đa khung và gợi ý kế hoạch Entry/SL/TP trực tiếp trên chart.

Không kết nối tài khoản giao dịch, gửi lệnh, quản lý tiền hoặc yêu cầu API key có quyền giao dịch. Các kế hoạch là gợi ý phân tích; trạng thái khớp/chạm SL/TP chỉ là theo dõi giá tham chiếu, không phải xác nhận giao dịch thực tế.

## Bố cục và thao tác

- Thanh trên: mã, nguồn dữ liệu, khung thời gian, kiểu chart, indicator, bố cục và chế độ replay.
- Thanh trái: crosshair, trendline, đường ngang, rectangle, Fibonacci, công cụ đo và ghi chú.
- Trung tâm: chart nến lớn, volume, trục giá/thời gian; zoom/pan, tải thêm lịch sử khi kéo về trước, theo dõi giá realtime.
- Bên phải: watchlist Gold/BTC và panel phân tích có thể thu gọn. Chọn sự kiện hoặc kế hoạch trên chart để mở đúng bằng chứng liên quan.
- Thanh dưới: danh sách tín hiệu, lịch sử phân tích, replay và kết quả đánh giá chiến lược trong các tab có thể thu gọn.
- Cho phép chart đơn hoặc nhiều chart đồng bộ symbol/crosshair; cấu hình riêng khung thời gian.
- Lưu workspace, drawings và lựa chọn hiển thị; giao diện tối mặc định, có giao diện sáng.

Ưu tiên diện tích và độ đọc của chart. Phân tích chi tiết nằm trong panel/tooltip; chỉ nhãn ngắn, vùng giá và dấu hiệu cần thiết xuất hiện trên chart.

## Các lớp vẽ tự động

1. Trading range, hỗ trợ/kháng cự và swing đã xác nhận.
2. Giả thuyết tích lũy/phân phối, tái tích lũy/tái phân phối; pha A–E khi đủ bằng chứng.
3. Sự kiện SC, BC, AR, ST, Spring, Test, SOS, LPS, UT/UTAD, SOW và LPSY khi có ngữ cảnh phù hợp.
4. Vùng cung/cầu, volume bất thường và quan hệ effort/result theo cấu hình.
5. Kế hoạch giao dịch: vùng Entry, đường SL, TP1–TP3 và vùng lời/lỗ dự kiến.

Mỗi lớp bật/tắt độc lập. Mặc định ưu tiên cấu trúc hiện hành và kế hoạch được chọn; gộp hoặc ẩn nhãn khi quá gần nhau. Không ép mọi đoạn giá thành một pha Wyckoff.

## Phân tích và tín hiệu

- Phân tích đa khung, mặc định H4/H1 cho bối cảnh và M15 cho setup; cho phép đổi cấu hình.
- Giữ kịch bản chính và đối lập khi chưa đủ bằng chứng; chỉ ra xung đột giữa các khung.
- Setup bao gồm Spring/Test, SOS/LPS, Upthrust/UTAD/Test và SOW/LPSY.
- Phân biệt dấu hiệu đang hình thành với sự kiện đã xác nhận bằng kiểu nét/nhãn.
- Điểm chất lượng là điểm theo bộ quy tắc, không trình bày như xác suất thắng nếu chưa được hiệu chỉnh.
- Phân tích số liệu bằng quy tắc có phiên bản. AI diễn giải là phần bổ trợ, không tự tạo giá hay thay thế tính toán cấu trúc.

Mỗi sự kiện lưu thời điểm nến sự kiện, thời điểm đủ dữ liệu xác nhận, bằng chứng đầu vào và phiên bản thuật toán. Swing cần nến xác nhận bên phải chỉ được công bố sau khi các nến đó đã xuất hiện. Lịch sử ghi nhận giữ nguyên, thay đổi giả thuyết tạo revision mới.

## Kế hoạch Entry / SL / TP trên chart

Kế hoạch có mã, nguồn, loại sản phẩm, khung, hướng, setup, vùng Entry, điều kiện kích hoạt, SL, TP1–TP3, tỷ lệ reward/risk, thời hạn, điều kiện vô hiệu và bằng chứng.

- Vùng Entry hiển thị thành dải giá; SL là đường đỏ; TP là các đường xanh có nhãn giá.
- Hiển thị reward/risk theo giá Entry tham chiếu rõ ràng; với vùng Entry phải thể hiện biến thiên reward/risk trong vùng.
- SL dựa trên mức vô hiệu hóa cấu trúc và khoảng đệm theo biến động; TP dựa trên vùng cản/cấu trúc trước khi kiểm tra reward/risk.
- Phân biệt BUY, SELL để thoát Spot và SHORT trên sản phẩm cho phép short.
- Chọn kế hoạch để focus chart, xem lý do và điều kiện còn thiếu.
- Cho phép sao chép giá. Nếu người dùng kéo Entry/SL/TP, tạo bản chỉnh tay riêng và tính lại reward/risk; giữ nguyên kế hoạch gốc.
- Không tạo kế hoạch mới khi dữ liệu trễ/lỗi hoặc reward/risk không đạt cấu hình. Kế hoạch cũ phải có trạng thái dữ liệu hiện tại.

Vòng đời: đang hình thành → chờ xác nhận → đã xác nhận → giá vào vùng Entry → giá chạm các mức mục tiêu/dừng lỗ. Nhánh khác: vô hiệu hoặc hết hạn. Giá vào vùng Entry không có nghĩa người dùng đã giao dịch.

Nếu nhiều mức cùng bị chạm trong một nến và thiếu dữ liệu để biết thứ tự, đánh dấu không xác định; không mặc định tính TP trước SL.

## Dữ liệu

- BTC khởi đầu bằng Binance BTCUSDT Spot, lịch sử qua REST và cập nhật qua WebSocket.
- Gold là XAU/USD, adapter Twelve Data; có adapter MT5 nếu cần theo feed broker cụ thể.
- Không gộp symbol giống tên nhưng khác sàn, nguồn hoặc loại sản phẩm.
- Lưu UTC, trạng thái nến đóng, thời gian nhà cung cấp, thời gian nhận, loại volume và chất lượng dữ liệu.
- Reconnect có backoff, phát hiện gap, bù lịch sử, khử trùng và sắp thứ tự trước khi phân tích.
- Stream giá có thể cập nhật chart intrabar; tín hiệu xác nhận mặc định chỉ dùng nến đã đóng.
- Tick volume, volume giao dịch và volume không có dữ liệu là các trạng thái khác nhau. Không dùng volume thiếu như số 0 và không chạy quy tắc volume khi đầu vào không phù hợp.
- Gold cần API key và quyền dữ liệu phù hợp để kiểm chứng thực tế; chưa được coi là đã kết nối.

## Kiến trúc đề xuất

- Frontend React/TypeScript, chart engine sau một adapter để thay thư viện mà không thay đổi mô hình dữ liệu overlay.
- Lightweight Charts là ứng viên chính; KLineChart là lựa chọn thay thế nếu thử nghiệm công cụ vẽ cho thấy giảm đáng kể khối lượng triển khai.
- Backend Python/FastAPI cho dữ liệu lịch sử, phân tích, cấu hình, nhật ký và stream kết quả.
- Worker độc lập trình duyệt thu thập dữ liệu và chạy phân tích; cùng logic chiến lược phục vụ live/replay/backtest.
- PostgreSQL lưu nến, cấu hình, workspace, sự kiện và kế hoạch có phiên bản. Parquet phục vụ bộ dữ liệu nghiên cứu lớn khi cần.
- API key nhà cung cấp chỉ ở backend. Không có khóa thực thi giao dịch.

## Chức năng nâng cao hỗ trợ chart

- Replay từng nến, nhiều tốc độ; không hiển thị sự kiện trước thời điểm xác nhận.
- Backtest và đánh giá ngoài mẫu với chi phí, spread, trượt giá, báo cáo riêng theo mã/khung/setup.
- Lịch sử tín hiệu có ảnh/bằng chứng và diễn biến giá sau khi công bố.
- Cảnh báo trong app; Telegram/webhook là tích hợp tùy chọn được người dùng cấu hình.
- Bộ lọc phiên giao dịch, biến động và lịch tin khi có nguồn dữ liệu phù hợp.
- Theo dõi chất lượng feed, độ trễ, khoảng thiếu và lỗi phân tích.

## Tiêu chí nghiệm thu

1. Gold/BTC tải được lịch sử và cập nhật realtime từ nguồn thật; trạng thái nguồn thể hiện đúng.
2. Chart zoom/pan, tải lịch sử, drawings và overlays hoạt động thống nhất; giá và thời gian không lệch khi đổi khung hoặc resize.
3. Chọn tín hiệu thấy trực tiếp Entry/SL/TP cùng bằng chứng và trạng thái.
4. Khi replay tới một thời điểm, kết quả chỉ sử dụng dữ liệu đã biết tới thời điểm đó.
5. Live và replay dùng cùng dữ liệu, phiên bản, cấu hình phải cho cùng tín hiệu xác nhận.
6. Mất kết nối không tạo nến trùng hoặc tiếp tục phát tín hiệu như dữ liệu đang bình thường.
7. Thiếu volume không tạo các kết luận phụ thuộc volume.
8. Tất cả trạng thái theo dõi là trạng thái giá tham chiếu; không có thao tác đặt lệnh hoặc khẳng định khớp lệnh thực.
