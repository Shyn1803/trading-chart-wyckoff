# Wyckoff Desk

Trạm phân tích **Gold (XAU/USD) và Bitcoin (BTCUSDT Spot)**, dùng **OpenAlgo Charts 2.7.5**. Chart là trung tâm: tự vẽ sự kiện Wyckoff, range và kế hoạch Entry / SL / TP; chọn tín hiệu để đọc bằng chứng. Không đặt lệnh, không kết nối tài khoản giao dịch.

![Wyckoff Desk](docs/screenshots/desktop-btc.png)

**Kết quả kiểm định đa dữ liệu:** chưa có cấu hình nào đủ điều kiện công nhận lợi thế giao dịch. Bản mặc định trên tập cuối BTC/Gold ×15m/1h/4h có116 giao dịch tham chiếu, tổng−26.34R sau phí (các khung tương quan). Giữ trạng thái thử nghiệm; xem [báo cáo đầy đủ](docs/verification/multi-data-study.md). Strategy Lab hiển thị kết quả này ngay trong UI.

**Mô phỏng tài khoản Gold1.000 USD từ tháng5:** bản15m cả ngày, rủi ro1% và tối thiểu0,01lot kết thúc986,14 USD (chỉ5 lệnh, loại7 nến Entry chưa rõ thứ tự); rủi ro2% còn533,74 USD. Đây là kết quả theo giả định phí/khối lượng, chưa gồm swap lịch sử, không phải khuyến nghị chọn giờ giao dịch. [Bảng theo giờ, vốn từng tháng, cách chia lệnh và CSV](docs/verification/gold-account-study.md).

**So sánh đúng theo timeframe15m/30m/1h/4h/1d:** [bảng vốn và phân rã tín hiệu → lệnh](docs/verification/gold-timeframe-account.md).15m có2.697 setup,405 đạt điều kiện; ở rủi ro1%,391 bị bỏ bởi khối lượng tối thiểu, không phải thuật toán chỉ có5 tín hiệu.30m rủi ro2% kết thúc756,65 USD equity (còn1 lệnh mở).1d dùng nến ngày native,99 nến khởi động do giới hạn lịch sử; kết quả được ghi riêng. Phân tích theo giờ trước đó không phải phạm vi người dùng muốn so sánh.

## Chiến lược Gold mặc định

Chiến lược `gold-breakout/3.5.3` có năm nguồn tín hiệu độc lập: phá trendline, hồi EMA 1D, retest S/R, mô hình nến đủ điều kiện và Bob Volman. Nhánh lấy ý tưởng từ Volman dùng BB/SB lượng hóa và PS/PBP biến thể cùng EMA20 trên mọi khung 1m–1d của XAUUSD. SB giờ yêu cầu chuỗi phá lần đầu, thất bại, rồi phá lần hai sau 2–6 nến. Entry tham chiếu là open nến kế sau khi nến phá đóng xác nhận; chart cho thấy giá open so với biên phá và gap mở nến. SL chỉ dời theo tipping point của cấu trúc giá, không theo ngưỡng lợi nhuận R. Tín hiệu cần nến đúng độ dài khung và gap mở nến hợp lệ. Đây là nguồn **thử nghiệm**; xem [nghiên cứu điểm vào](docs/verification/volman-entry.md), [kết quả bản hiện tại](docs/verification/volman-3.5.3.md), [kết quả bản trước](docs/verification/volman-unified.md) cùng [goal các chỉ số](docs/verification/volman-goals.md). [Báo cáo Crown-3 cũ](docs/verification/volman-crown3.md), [báo cáo gold-breakout cũ](docs/verification/gold-breakout.md) và [hướng dẫn Vàng cũ](docs/HUONG-DAN-VANG.md) được giữ để tham khảo các phiên bản trước.

[Atlas HTML các mô hình Volman giả định](frontend/public/volman-models.html) vẽ BUY/SELL cho BB, PS, SB, PBP và các trường hợp dễ nhận nhầm. Các ảnh SVG riêng nằm trong [thư mục mô hình](frontend/public/volman-models/).

[Đối chiếu trên chart XAUUSD 15m thật](frontend/public/volman-real-chart.html) kiểm tra lại sáu tín hiệu bằng `find_signals()`, vẽ EMA20 từ nến lưu trữ và chỉ ra một BB code nhận nhưng cấu trúc buildup chưa rõ.

## Chạy bằng Docker

Yêu cầu Docker Engine/Desktop và Docker Compose, kết nối Internet tới Binance và Deriv.

```sh
git clone git@github.com:Shyn1803/trading-chart-wyckoff.git
cd trading-chart-wyckoff
docker compose up -d --build
```

Mở **http://localhost:4180**. Không cần API key cho cấu hình mặc định.

```sh
docker compose ps
docker compose logs -f backend
docker compose down
```

Database SQLite nằm trong volume `market-data` của Compose, được giữ lại khi `down` hoặc rebuild. Không thêm `--volumes` nếu muốn giữ lịch sử/cảnh báo. Workspace, drawings và các bản chỉnh Entry/SL/TP được lưu riêng trong trình duyệt.

Tùy chọn: sao chép `.env.example` thành `.env` để đổi `PORT`, endpoint hoặc đặt `TWELVE_DATA_API_KEY` có quyền XAU/USD. Nếu có key, Gold dùng Twelve Data; không âm thầm đổi nhà cung cấp khi key bị từ chối. Không commit `.env`.

Ứng dụng mặc định chỉ publish trên `127.0.0.1`. Đây là workspace cá nhân, chưa có đăng nhập hoặc phân quyền nhiều người. Nếu triển khai ra Internet, cần bổ sung lớp xác thực/reverse proxy phù hợp trước khi đổi địa chỉ bind.

## Chức năng

- **Terminal:** Gold/BTC, 1m/5m/15m/30m/1h/4h/1d, zoom/pan, tải thêm lịch sử khi kéo trái, bộ drawing/indicator của OpenAlgo, chế độ sáng/tối, xuất PNG/CSV.
- **Phân tích:** range, swing xác nhận trễ hai nến, Spring, Test, UT/UTAD, SOS, SOW, LPS, LPSY; SC/BC và phản ứng AR khi có đầu vào phù hợp. Nhãn pha là giả thuyết theo quy tắc, không phải phân loại chắc chắn toàn bộ chu kỳ.
- **Đa khung:** bối cảnh 15m/1h/4h; hai chart đồng bộ crosshair, khung lớn được giữ độc lập. Tắt lớp range/sự kiện/swing/kế hoạch riêng biệt.
- **Kế hoạch trên chart:** Vùng Entry, mức Entry tham chiếu, SL, TP1 và R:R. Kế hoạch legacy hiển thị thêm TP2–TP3. Chọn tín hiệu để đưa nến xác nhận vào vùng xem. Kéo đường giá tạo bản chỉnh tay riêng, giữ bản gốc để khôi phục. Quy đổi khối lượng theo vốn/rủi ro giả định.
- **Điểm vào / chốt trên lịch sử:** B/S tại nến vào, TP1/SL tại nến chốt/cắt, XL/XS tại điểm thoát sớm theo cấu trúc; bấm nhãn để chọn kế hoạch. W cảnh báo chỉ hiện cho kế hoạch đang chọn, chưa phải điểm thoát. Panel và CSV có giá/giờ vào, thoát, hủy, lý do và ID bằng chứng. Nút xem nến chỉ focus timestamp có thật trong dữ liệu đã tải.
- **Vùng kế hoạch theo vòng đời:** khi kết thúc, vùng tô và đoạn Entry/SL/TP dừng tại cột thoát thực tế, kể cả khi TP/SL tới trước mốc hết hạn chờ Entry. Không kéo đường giá của lệnh đã đóng sang hiện tại. Kéo chuột trong vùng trống để di chuyển cả hai trục; nút “Về vùng giá mới nhất” đưa giá về auto-fit.
- **Trạng thái hiện tại:** số kịch bản đang mở/chờ vào trong cửa sổ đã đánh giá, độc lập với bộ lọc điểm của bảng. Đây là các kịch bản được đánh giá riêng, không phải danh mục nhiều vị thế. Quy tắc tham chiếu là thoát toàn bộ tại TP1, SL hoặc xác nhận cấu trúc ngược; TP2/TP3 chỉ là phương án mở rộng. Setup chỉ theo dõi và bản chỉnh tay không được gán kết quả giao dịch.
- **Replay:** đóng băng bộ nến, bước từng nến, chạy 1×/2×/4×, kéo vị trí. Phân tích chỉ nhìn prefix đã phát. Bối cảnh live bị ẩn để tránh lộ tương lai.
- **Strategy Lab:** phí/trượt giá hai chiều, đường vốn theo R, TP1, drawdown, expectancy, profit factor; holdout 70/30 theo thời gian, ba cửa sổ walk-forward và so sánh ngưỡng điểm.
- **Kiểm định nhiều dữ liệu:** bộ nghiên cứu riêng với20.105 nến lõi thật và13.413 nến khởi động, chung mốc UTC cho6 chuỗi,4 cấu hình khai báo trước, validation và tập cuối riêng, kiểm tra phí bất lợi. Cấu hình được chọn chỉ từ train; chưa có phương án được nâng thành mặc định đã kiểm chứng. Chính sách chuẩn hóa tại `backend/app/analysis/policy.py`; `/api/algorithm` trả chính sách và receipt.
- **Nhật ký:** lưu kế hoạch và các revision trạng thái theo source/symbol/timeframe/version; xuất CSV.
- **Cảnh báo giá:** backend theo dõi kể cả khi đóng trình duyệt; khi mở app, toast thông báo và danh sách lưu bền vững. Không có email/Telegram tự gửi.
- **Chất lượng feed:** hiển thị nhà cung cấp, transport, thời gian nhận, tình trạng stale/unavailable và volume; không có dữ liệu giả dự phòng.

## Nguồn giá và realtime

| Mã | Nguồn mặc định | Lịch sử | Cập nhật | Volume |
|---|---|---|---|---|
| BTCUSDT | Binance Spot | Public REST klines | Public WebSocket kline | Giao dịch tại Binance, không đại diện mọi sàn |
| XAUUSD | Deriv, mã `frxXAUUSD` | Public WebSocket candle history | Public WebSocket OHLC | Không có volume giao dịch |
| XAUUSD khi cấu hình key | Twelve Data | REST time series | REST refresh 60 giây | Không sử dụng volume chưa được xác minh |

Backend phát snapshot tới trình duyệt mỗi giây; cadence upstream tùy nguồn. Khi stream rớt, thử reconnect có backoff và dùng lịch sử làm nguồn bù gap. Binance có REST dự phòng. Không gọi dữ liệu lưu cục bộ là live khi upstream lỗi.

Giá Gold là giá tham chiếu của nhà cung cấp, có thể khác giá bid/ask của broker. Gap Gold có thể là đóng phiên. Giá vào vùng Entry hoặc chạm SL/TP là **diễn biến giá tham chiếu**, không phải xác nhận một giao dịch đã khớp.

## Kiến trúc và tổ chức mã

```text
frontend/
  src/app/            shell, header, dialogs, preferences, theme
  src/chart/          OpenAlgo lifecycle, canvas overlays, stream client
  src/features/       analysis, signals, alerts, research/validation
  src/lib/            contracts, API, formatting, local storage
  e2e/                Playwright trên bản Docker và nguồn thật
backend/
  app/market/         provider adapters, upstream streams, cache/reconnect
  app/analysis/       causal engine, reference simulator, research
  app/storage.py      SQLite: candles, signals, revisions, alerts
  app/main.py         REST/WebSocket và lifecycle
  tests/              deterministic regression tests
  scripts/            read-only connectivity diagnostics
docs/                 thiết kế, kế hoạch, kiểm chứng và screenshots
compose.yaml          nginx frontend + backend + persistent volume
```

```mermaid
flowchart LR
    B[Binance REST + WS] --> M[Market service]
    G[Deriv public WS / Twelve Data] --> M
    M --> D[(SQLite)]
    M --> E[Causal Wyckoff engine]
    E --> P[Events + Entry / SL / TP]
    P --> A[FastAPI REST / WebSocket]
    A --> N[Nginx]
    N --> U[React + OpenAlgo Charts]
    U --> R[Frozen replay prefix]
    R --> E
    E --> T[Backtest / holdout / walk-forward]
    D --> H[Backend price-alert monitor]
```

Frontend không giữ API key nhà cung cấp. Cùng engine tạo kết quả cho live, replay và backtest. Database không gộp các nguồn cùng tên mã.

## Quy tắc và giới hạn phân tích

Xem [quy tắc thuật toán](docs/algorithm.md) và [thiết kế sản phẩm](docs/product-design.md).

Các ngưỡng hiện tại là heuristic có phiên bản `wyckoff-rules/1.2.1`, chưa phải mô hình được chứng minh có lợi thế giao dịch. Thoát cấu trúc dựa vào cặp bằng chứng ngược hướng sau Entry, quyết định lúc đóng nến và thoát tham chiếu tại open nến tiếp theo. Với feed Gold hiện tại, không suy ra volume từ OHLC. Gold hiển thị bằng chứng cấu trúc giá và R:R sau spread. Giá trị 66 trong dữ liệu cũ là điểm quy tắc retest trừ phạt thiếu volume. Kiểm định Gold giữ cố định quy tắc đã chốt giữa các cửa sổ thời gian.

Nến lịch sử tải ban đầu tối đa 1.000; chart có thể tải thêm tới 6.000 nến để xem, nhưng Strategy Lab đánh giá cửa sổ tối đa 1.000 nến do backend cung cấp. Backtest chưa có tick/bid/ask hoặc mô hình order book: mô phỏng TP1, một vị thế tham chiếu, SL trước nếu cùng nến chạm cả hai mức. Holdout/walk-forward mẫu nhỏ chỉ là công cụ nghiên cứu.

Trong mô phỏng, một kế hoạch chờ/đang mở giữ chỗ từ lúc xác nhận; kế hoạch khác bị bỏ qua tới khi hủy/hết hạn/thoát. Nếu entry và thoát cùng nến nhưng thứ tự không biết được, kết quả `ambiguous_entry` bị loại khỏi chỉ số đã đóng. Replay chỉ dùng nến vốn đã đóng, không hiển thị kết quả live từ Nhật ký/Strategy Lab, và tách drawings khỏi workspace live.

Các quyết định kỹ thuật, lỗi review đã sửa và hai giới hạn nhỏ còn lại được ghi trong [biên bản review](docs/review.md). Hạn chờ Entry tính theo thời gian UTC; quản lý dưới 200 cảnh báo trong workspace cá nhân.

## Phát triển và kiểm tra

Backend, từ thư mục gốc:

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements.txt
python -m pytest -q
python backend/scripts/check_sources.py
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend, trong terminal khác:

```sh
cd frontend
npm ci
npm run dev
```

Vite chạy ở http://localhost:5173 và proxy `/api` tới backend. Production build: `npm run build`.

Playwright, sau khi bản Docker đã chạy:

```sh
cd frontend
npm ci
npx playwright install chromium
npm run test:e2e
npx playwright show-report
```

Tests UI gồm luồng dùng dữ liệu thật và fixtures xác định cho vòng đời tín hiệu; cần truy cập được cả Binance và Deriv cho các bài live. Nếu đổi port, đặt `BASE_URL` cho Playwright. Trace/screenshot lỗi nằm trong `frontend/test-results`, báo cáo HTML trong `frontend/playwright-report` (không commit). Screenshots được chọn để review nằm trong `docs/screenshots`. Các ảnh `lifecycle-*` dùng fixtures để minh họa trạng thái, không phải giá thị trường thật.

## API chính

Chọn **Thuật toán → V2 · retest thử nghiệm** để xem bản retest cùng xu hướng, Entry tại open nến tiếp theo và kiểm tra R:R sau phí. Chart, WebSocket, context, lịch sử, replay và backtest dùng cùng lựa chọn (`strategy=retest-v2` ở query hoặc body). V1 là mặc định để tái lập báo cáo cũ; V2 chưa được nâng làm bản có lợi nhuận được kiểm chứng. [So sánh đầy đủ V1/V2, cả khung âm và tài khoản không vào được lệnh](docs/verification/algorithm-v2.md).

**V2 chưa đạt mục tiêu lợi nhuận/tần suất.** +2,89R trên 11 lệnh không phải kết quả tối ưu. [Kiểm tra tiếp 4 biến thể breakout × 5 khung và kiểm toán phí/lot](docs/verification/breakout-research.md): tần suất tăng nhưng chưa có bản đạt các điều kiện kết hợp; không thay strategy đang triển khai. Phí 7bps/chiều là kịch bản nghiên cứu, chưa phải phí Gold lịch sử đã đo tại broker.

[Đợt phân tích nhiều agent](docs/verification/multi-agent-comparison.md) bổ sung 3 giả thuyết entry/regime, 3 giả thuyết exit, audit nguồn giá/contract, 55 panel so sánh May–Dec và March–April, profile micro riêng và kiểm tra độ bất định. Đã sửa pending touch-entry khi open xuyên SL trước retouch; execution model `reference-fill/1.1.0`. Account research hỗ trợ `min_quantity_oz`, `quantity_step_oz`, `contract_oz`; mặc định 1 oz giữ nguyên. Profile micro là sensitivity với step/eligibility chưa xác minh, không tự đổi contract trên chart. Chưa promote thuật toán nghiên cứu thành bản có lợi nhuận được kiểm chứng.

| Route | Chức năng |
|---|---|
| `GET /api/health` | Health, phiên bản, execution luôn disabled |
| `GET /api/markets` | Mã và khung hỗ trợ |
| `GET /api/chart?symbol=BTCUSDT&timeframe=15m` | Nến, nguồn, chất lượng, phân tích |
| `WS /api/stream?symbol=BTCUSDT&timeframe=15m` | Snapshot realtime |
| `GET /api/context?symbol=BTCUSDT` | Bối cảnh đa khung |
| `POST /api/replay` | Phân tích prefix bộ nến đóng băng |
| `POST /api/backtest` | Backtest và kiểm định ngoài mẫu |
| `GET /api/signals` | Nhật ký kế hoạch |
| `GET/POST /api/alerts`, `DELETE /api/alerts/{id}` | Cảnh báo giá |

## Attribution

Chart engine: [OpenAlgo Charts](https://github.com/marketcalls/openalgo-charts), Apache-2.0. Không phải TradingView Advanced Charts và không liên kết với TradingView. Giao diện ứng dụng và engine Wyckoff là mã của dự án này. Thông tin phụ thuộc và giấy phép nằm trong [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) và `/licenses/` của web app.
