# Nghiên cứu Entry XAUUSD trong hai năm

## Tiêu chí đánh giá

Mỗi khung 1m, 5m, 15m, 1h và 4h được đánh giá riêng. Mục tiêu là ít nhất 45% giao dịch đóng có lợi nhuận sau chi phí và trung bình tối đa hai ngày lịch mỗi giao dịch. Báo cáo cũng ghi khoảng trống dài nhất, số tháng không có lệnh và tổng R sau chi phí. Phép sàng lọc dùng giới hạn thận trọng 21 ngày để phát hiện phương án siết quá mức. 1R là rủi ro của lệnh theo khoảng cách Entry–SL trước chi phí.

## Kiểm tra hai lệnh SELL, giờ Việt Nam

| Lệnh | Cấu trúc đã có khi quyết định | Vấn đề Entry |
| --- | --- | --- |
| 22:42 ngày 09/12/2026 | SOW 22:39 phá hỗ trợ 3.791,79. Nến hồi 22:41 lên 3.790,53 rồi giảm. | Khoảng cách 1,26 USD được bộ lọc cũ chấp nhận vì nằm trong 0,5 ATR. Giá chưa kiểm tra sát hỗ trợ cũ và chỉ có một nến trung gian đóng dưới vùng. Chưa đủ cơ sở coi hỗ trợ cũ đã đổi thành kháng cự. |
| 00:13 ngày 10/12/2026 | Nến 00:07 và 00:08 giảm nhưng vẫn đóng trên ngưỡng phá biên. SOW xuất hiện ở 00:09. Nến 00:11 đóng 3.783,72, lấy lại hỗ trợ 3.783,55. | Entry 3.782,49 nằm ngay trên đáy gần 3.781,77. Sau 0,26 USD/oz chi phí, khoảng trống tới đáy chỉ còn 0,17R dù TP chiếu xa cho 2,14R. Nến 00:12 chưa cho thấy râu từ chối hoặc phá đáy nến trước. |

Gold Entry thử nghiệm đưa cả hai kịch bản về theo dõi. Phép chạy lại dùng nến Deriv đúng thời điểm để giải thích hai ví dụ. Cả hai nằm sau mốc đóng mẫu chính. [Dữ liệu kiểm tra Deriv](gold-entry-deriv-audit.json)

## Căn cứ chọn giả thuyết

- **Wyckoff và chuỗi nến.** Phân biệt phá biên với giá được chấp nhận ngoài vùng. Kiểm tra nhịp hồi, tối thiểu hai nến trung gian ngoài biên trong biến thể cấu trúc, rồi đo nến phản ứng ở lần retest. Test sau Spring hoặc UTAD là giả thuyết quay lại range. LPS hoặc LPSY sau SOS hoặc SOW là giả thuyết tiếp diễn. [StockCharts Wyckoff Tutorial](https://chartschool.stockcharts.com/table-of-contents/market-analysis/wyckoff-analysis-articles/the-wyckoff-method-a-tutorial)
- **Hỗ trợ, kháng cự và phản ứng giá.** Dùng các đỉnh đáy đã xác nhận để đo vùng cản đầu tiên. So sánh khoảng trống sau chi phí với rủi ro tới SL. Giữ nguyên TP của setup khi bật riêng bộ lọc này. Chênh lệch tới một swing chỉ là khoảng cách tham chiếu. [CME Group về hỗ trợ và kháng cự](https://www.cmegroup.com/education/courses/technical-analysis/support-and-resistance.hideHeader.hideFooter.hideSubnav.hideCourseNav.hideAddThisExt.educationIframe.html) · [New York Fed về hành vi giá ở các mức kỹ thuật](https://www.newyorkfed.org/research/staff_reports/sr125)
- **Nến Nhật và xu hướng.** Mã hóa vị trí đóng cửa, thân/râu theo ATR, mức từ chối tại vùng và đóng qua cực trị nến trước. Đối chiếu cả EMA cùng khung lẫn khung lớn trên nến đã đóng. Nghiên cứu mô hình nến trên cổ phiếu cho kết quả phụ thuộc cách đặt quy tắc và chi phí. Điều đó là lý do cần kiểm định trên Vàng. [Lu, Chen và Hsu](https://www.sciencedirect.com/science/article/pii/S0378426615002678) · [Marshall, Young và Rose](https://www.sciencedirect.com/science/article/pii/S0378426605002116)
- **Giờ giao dịch và chi phí.** Thanh khoản, biến động và spread của Vàng thay đổi theo giờ. Mô hình thử thêm giờ UTC và biến động chuẩn hóa. Hai mức chi phí dùng chung là 0,26 và 0,50 USD/oz khứ hồi. [Iwatsubo, Watkins và Xu](https://www.rieti.go.jp/jp/publications/dp/17e120.pdf)

## Dữ liệu và mô phỏng

- XAUUSD Dukascopy BID 1m. Dữ liệu tải từ 01/11/2024 để làm ấm các chỉ báo. Kỳ chấm từ 00:00 ngày 09/12/2024 đến sát 00:00 ngày 09/12/2026 UTC+7. Loại 173.640/925.288 nến ngoài phiên thông thường trước khi gộp khung lớn. Mỗi nến 5m, 15m, 1h, 4h cần đủ các nến 1m trong khoảng. Ngày lễ đặc biệt và spread theo từng tick chưa có trong mô phỏng. [Dukascopy Historical Data Export](https://www.dukascopy.com/swiss/english/marketwatch/historical/) · [Lịch phiên XAU của Dukascopy](https://wiki.dukascopy.com/en/manuals/jforex4-desktop/trading-sessions/)
- Chọn quy tắc trên 12 tháng đầu và kiểm tra trên 6 tháng tiếp theo. Chỉ chấm quy tắc đã chọn và baseline trên 6 tháng cuối, từ 09/06/2026 đến 09/12/2026. Dùng một kịch bản chờ hoặc đang mở cho mỗi mô phỏng, bắt đầu cửa sổ trong trạng thái chưa có vị thế. Nến giao cắt cả TP/SL được tính theo hướng bất lợi. Đặt limit trong nến thì TP cùng nến chỉ được tính khi Entry đã có tại open. [Sullivan, Timmermann và White về thiên lệch khi thử nhiều quy tắc](https://onlinelibrary.wiley.com/doi/abs/10.1111/0022-1082.00163)
- Các biến thể so sánh vào tại open, giá vùng retest, hồi 25%, 45% hoặc 60% đoạn từ giá xác nhận đến SL. Thử thêm vào sớm sau SOS/SOW, thử quét biên rồi đóng lại trong range và pullback theo xu hướng sau nhịp đẩy. Với setup hiện có, SL, TP và thoát cấu trúc lấy từ chiến lược gốc. Setup bổ sung gắn SL với cực trị trước Entry và TP với mép range hoặc swing đã hình thành, cùng R:R tối thiểu 2 sau chi phí và cùng quy tắc thoát. Mô hình xếp hạng xác suất được huấn luyện trên 12 tháng đầu, chọn ngưỡng trên 6 tháng kế tiếp rồi kiểm tra 6 tháng cuối.
- Feed Deriv trên chart có `volume=None`. Kết quả hai năm dùng giá BID Dukascopy và chi phí giả lập. Chưa kiểm chứng 45% trên bid/ask thực thi của broker, khối lượng COMEX, dữ liệu tin kinh tế hoặc thời gian trượt khớp lệnh thực tế.

## Kết quả kiểm tra sáu tháng cuối

129 cấu hình mỗi khung, gồm baseline. Bảng ghi phương án thuộc nhóm quy tắc được chọn trước khi đọc kết quả sáu tháng cuối. Tổng R đã trừ chi phí. Số lệnh dùng để tính tỷ lệ thắng chỉ gồm lệnh đã đóng.

| Khung | Bản hiện tại, thắng / số lệnh | Phương án đã chọn | Thắng / số lệnh | Ngày/lệnh | Khoảng trống dài nhất | Tổng R ở $0,26 | Tổng R ở $0,50 |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1m | 23,1% / 1.743 | Pullback, hồi 25%, lọc cản | 25,9% / 452 | 0,40 | 4,00 ngày | −46,22R | −28,21R |
| 5m | 23,3% / 365 | Pullback, hồi 25%, cùng chiều khung lớn | 24,4% / 131 | 1,40 | 6,78 ngày | −19,09R | −35,02R |
| 15m | 27,4% / 135 | Retest, open, cùng chiều khung lớn | 26,9% / 93 | 1,97 | 8,68 ngày | +20,09R | +16,99R |
| 1h | 17,9% / 28 | Kết hợp retest và setup sớm | 24,8% / 125 | 1,46 | 7,38 ngày | +30,86R | +27,30R |
| 4h | 22,2% / 9 | Kết hợp retest và setup sớm | 19,2% / 26 | 7,04 | 34,33 ngày | −3,95R | −4,09R |

Mô hình xếp hạng cho kết quả lần lượt 25,3%, 27,8%, 24,3%, 26,0% và 23,1%. Ở 1h, ngưỡng được chọn bằng 0 nên +33,91R trên 127 lệnh đến từ tập setup mở rộng. Chưa có bằng chứng bộ xếp hạng cải thiện khung này. Ở 4h, một quy tắc đạt 50% trong giai đoạn chọn với 12 lệnh, trung bình 15,17 ngày/lệnh. Sàng lọc riêng theo tỷ lệ thắng sẽ bỏ qua độ thưa này. [Chi tiết quy tắc](gold-entry-two-year-rules.json) · [Chi tiết mô hình xếp hạng](gold-entry-two-year-score.json)

**Trạng thái: Chưa đạt 45% và mật độ yêu cầu.** Gold Entry được đưa vào Cài đặt workspace dưới dạng thử nghiệm để xem lý do vào hoặc bỏ qua trên chart, Replay và Strategy Lab. Thuật toán mặc định vẫn là `gold-retest/1.0.0`.

## Tái lập

```text
npx dukascopy-node -i xauusd -t m1 -from 2024-11-01 -to 2026-12-09 -p bid -f csv -dir data/study
python backend/scripts/search_gold_entries.py --price-action --bid-csv data/study/xauusd-m1-bid-2024-11-01-2026-12-09.csv --output docs/verification/gold-entry-two-year-rules.json
python backend/scripts/score_gold_entries.py --bid-csv data/study/xauusd-m1-bid-2024-11-01-2026-12-09.csv --output docs/verification/gold-entry-two-year-score.json
```

Chạy với `backend` trong `PYTHONPATH` và các phụ thuộc backend. Máy thiếu dữ liệu múi giờ hệ thống cần `tzdata`. Phép xếp hạng cần `scikit-learn`. Mã SHA-256 của CSV và số nến theo khung nằm trong biên bản quy tắc.
