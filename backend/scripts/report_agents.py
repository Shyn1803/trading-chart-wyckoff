"""Coordinator report: complete comparison, cost/contract assumptions and failures."""
import json
from scripts.evaluate_v2 import ROOT


def main():
    folder=ROOT/"docs/verification"
    d=json.loads((folder/"multi-agent-comparison.json").read_text())
    lines=["# Kết quả phân tích và cải tiến bằng nhiều agent", "",
           "Đã chạy ba nhóm nghiên cứu độc lập và một agent review cuối. Chưa có thuật toán đạt đồng thời mục tiêu lợi nhuận sau phí, tần suất, drawdown, vốn $1000 và tính ổn định qua giai đoạn khác. Không promote một ứng viên chỉ vì khung hoặc giai đoạn thắng. Đã tích hợp sửa lỗi thực thi, version hóa mô hình khớp giá và hỗ trợ profile hợp đồng rõ ràng; các thuật toán nghiên cứu vẫn tách khỏi strategy trên chart.", "",
           "## Phân công và thay đổi thực tế", "",
           "|Nhóm|Phạm vi|Kết quả|", "|---|---|---|",
           "|Execution/data audit|Gap, phí, contract, nguồn giá, coverage|Tìm lỗi pending open xuyên SL rồi retouch Entry; tìm thông số công bố Gold micro; chỉ rõ options reference không phải MT5 bid/ask|",
           "|Entry/regime|3giả thuyết đã freeze: range_test, trend_pullback, regime_hybrid|Range có biên cố định và Spring/UT→Test; trend dùng HTF đã đóng; không ép đảo chiều range phải cùng EMA|",
           "|Exit management|3giả thuyết đã freeze và fixed3Rbaseline|Chandelier3ATR, breakeven sau phí, thoát khi breakout thất bại; stop chỉ đổi sau close và hiệu lực nến kế|",
           "|Final review|Core, causal HTF/stop, sizing, phí, receipt|Không còn lỗi chặn;55panel đối chiếu khớp số lệnh và netR|", "",
           "Lỗi khớp lệnh đã được tái hiện bằng test BUY/SHORT fail rồi sửa: nếu open đã xuyên SL của lệnh chờ touch-entry, hủy trước khi xét retouch Entry. Không tạo một lệnh vào/thoát không rõ thứ tự từ setup đã bị vô hiệu. Phiên bản thực thi mới reference-fill/1.1.0 được gắn trong outcome/backtest/analysis/health/account; version phân loại tín hiệu giữ nguyên. Audit tìm0trường hợp lỗi này trong cohort ambiguous V1 May–Dec đã được admit, nên không quy nguyên nhân thua lịch sử cho lỗi này. Các báo cáo cũ giữ nguyên snapshot.", "",
           "## Dữ liệu và giả định chung", "",
           "Nguồn:18,052nến15m Deriv được xác minh SHA,201khoảng trống được giữ lại (phần lớn lịch đóng cửa), một revision close được ghi rõ trong coverage. Đây là public options reference OHLC, chưa phải lịch sử MT5 bid/ask thực thi. Không bịa volume hoặc lấp gap. Intraday dùng200nến context; native daily có99prior, ngoại lệ được giữ trong JSON.", "",
           "Mức phí7bps/chiều và stress15bps/chiều là kịch bản nghiên cứu chưa hiệu chỉnh theo tài khoản broker của người dùng. Tất cả entry gates vẫn dùng7bps để so sánh đường đi của cùng strategy; stress không âm thầm thay threshold. Không dùng minimumspread được công bố thay cho spread lịch sử.", "",
           "Profile standard mặc định giữ nguyên100oz/lot, minimum/step1oz. Profile micro được mô phỏng riêng:1oz/lot, minimum0.1oz, step0.1oz là giả định chưa xác minh. [Bảng Deriv primary đã index](https://deriv.com/ar/markets/commodities) công bố XAUUSDmicro1XAU/lot và minimum0.1lot; bản index không xác nhận availability/step hoặc điều kiện tài khoản hiện tại. Các mức leverage100vàmargin cap30% giữ nguyên giữa hai profile để cô lập ảnh hưởng sizing. Không khẳng định đây là tài khoản MT5 của người dùng.", "",
           "Mọi tài khoản khởi điểm$1000; risk1%chính và2%sensitivity, không phải khuyến nghị tăng rủi ro. Sizing tại open thật của nến kế tiếp, làm tròn xuống theo step, tính phí hai chiều. Không swaps trong kịch bản gốc. Drawdown tài khoản là mark-to-market tại close nến; không phải intrabarmaximum. Dynamic-account receipts dùng cùng giả định, dù không lặp lại trường drawdown_basis/version trong từng row. Account stress có thể đổi tập lệnh do sizing, nên equity stress không buộc giảm đơn điệu so với base.", "",
           "May–Dec đã được quan sát nhiều lần: kết quả exploratory. Root đã đo thêm March15–Apr30 sau khi các agent freeze quy tắc; đây là historical cross-period panel mới đo, không phải prospective/pristineholdout. Panel bắt đầu March15 00:00UTC và kết thúc đúng May1 00:00UTC+7 (April30 17:00UTC), không chồng7giờ với study cũ. Câu 'March–April reserved/untouched' trong báo cáo từng agent mô tả thời điểm bàn giao cho root; báo cáo tổng hợp này thay thế trạng thái đó. March chỉ15m/30m/1h có200prior;4h46prior vàdailykhông đủ, loại rõ ràng. Không chạy grid kết hợp3entry×3exit sau khi thấy kết quả.", ""]
    for period,frames in d["results"].items():
        lines += [f"## Toàn bộ so sánh {period}", "",
                  "E: entry/regime với fixedexit; X: exit policy trên cùng entry baseline breakout20/risk1.5. Mỗi dòng là portfolio liên tục riêng, không cộng tổng R giữa khung/candidate. Paired-entry exit analysis nằm trong agent-exits-report.md và không phải portfolio một slot.", "",
                  "|Frame|Candidate|Closed / open|Net7bps R|Stress15bps R|Std1oz equity1%|Micro equity1% / closed|Micro stress equity1%|",
                  "|---|---|---:|---:|---:|---:|---:|---:|"]
        for tf,variants in frames.items():
            for name,r in variants.items():
                a=r["accounts"];m=a["micro_assumed_step:risk0.01:cost7"]
                opened=r.get("outcomes",{}).get("open",r["cost_and_uncertainty"]["unresolved"])
                lines.append(f"|{tf}|{name}|{r['base']['trades']} / {opened}|{r['base']['net_r']:+.2f}|{r['stress']['net_r']:+.2f}|${a['standard1oz:risk0.01:cost7']['liquidation_equity']:.2f}|${m['liquidation_equity']:.2f} / {m['closed_trades']}|${a['micro_assumed_step:risk0.01:cost15']['liquidation_equity']:.2f}|")
        lines += ["", "### Chi phí hòa vốn và độ bất định của cùng cohort", "",
                  "Breakeven bps tính từ grossR và tổng(entry+exit)/risk của chính các lệnh đóng. Đây là mức phí hòa vốn có điều kiện trên cohort cố định, không phải mức phí broker đo được hay kết quả của portfolio được chọn lại. CI mô tả trung bình netR/lệnh bằng circularblocks5trades,1000samples,seed20261209; không điều chỉnh cho việc đã thử nhiều giả thuyết. Dưới20lệnh được đánh dấu ít mẫu; CI dương cũng không đủ để promote trên dữ liệu đã dùng nhiều lần.", "",
                  "|Frame|Candidate|Mean netR|95% descriptive interval|Breakeven bps/side|Sample|", "|---|---|---:|---|---:|---|"]
        for tf,variants in frames.items():
            for name,r in variants.items():
                s=r["cost_and_uncertainty"];ci=s["mean_net_r_interval95"]
                interval=f"[{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else "none"
                be=f"{s['break_even_bps_per_side']:.2f}" if s["break_even_bps_per_side"] is not None else "gross không dương"
                mean=f"{s['mean_net_r']:+.3f}" if s["mean_net_r"] is not None else "none"
                lines.append(f"|{tf}|{name}|{mean}|{interval}|{be}|{'≥20' if s['sample_sufficient_for_interval'] else '<20: ít mẫu'}|")
    h=d["results"]["May-Dec"]["1h"]["entry:regime_hybrid"]
    m=d["results"]["March-April"]["1h"]["entry:regime_hybrid"]
    q=d["results"]["May-Dec"]["4h"]["entry:range_test"]
    def equity(r,cost):return r["accounts"][f"micro_assumed_step:risk0.01:cost{cost}"]["liquidation_equity"]
    lines += ["", "## Kết luận từ so sánh chung", "",
              f"1h hybrid May–Dec:{h['base']['trades']}closed,{h['base']['net_r']:+.2f}R nhưng stress{h['stress']['net_r']:+.2f}R; micro1% từ$1000→${equity(h,7):.2f}, stress${equity(h,15):.2f}. March–April cùng candidate{m['base']['net_r']:+.2f}R, micro${equity(m,7):.2f}. Không ổn định qua thời kỳ.", "",
              f"4h range May–Dec:{q['base']['trades']}closed,{q['base']['net_r']:+.2f}R, stress{q['stress']['net_r']:+.2f}R; micro1%${equity(q,7):.2f}, stress${equity(q,15):.2f}. Đây là tăng khả năng chia lệnh so với standard1oz không vào được lệnh, nhưng vẫn chỉ{q['base']['trades']}mẫu, Sep–Dec cohort âm, March4hthiếucontext. Không đủ gọi là tối ưu hay hiệu quả bền vững.", "",
              "Các15m/30m entry mới có76–196closed nhưng vẫn thua trong May–Dec. Các exit mới không cứu được lợi thế tổng quát của entry yếu; thậm chí thoát sớm có thể giải phóng slot cho thêm lệnh thua. Không tăng số lệnh bằng cách bỏ phí/rủi ro để báo xanh.", "",
              "Lợi ích đã có bằng chứng: sửa sai trạng thái pending, tách range reversal/trend confirmation, trailing không nhìn trước, sizing hỗ trợ profile nhỏ hơn có kiểm tra, receipts phân biệt standard/micro/costs, và một bộ nghiên cứu đối chiếu được. Mục tiêu thuật toán sinh lợi đủ tần suất vẫn chưa đạt. Các strategy nghiên cứu không tự trở thành gợi ý trade đang triển khai. Cần profile broker thực tế và forward paper observations mới để kết luận hiệu quả; không tái gọi các cửa sổ này là holdout mới.", "",
              "## Tài liệu và tái lập", "",
              "- agent-execution-audit.md: nguồn dữ liệu, hợp đồng/phí, gap bug và coverage.",
              "- agent-entries-research.md/json: mọi giả thuyết entry, branch, coverage và cohort.",
              "- agent-exits-report.md/results.json: paired versus continuous và mọi policy exit.",
              "- multi-agent-comparison.json:55panels, toàn bộ outcomes/open/cancelled/unfilled, account1%/2%standard/micro, funnels/monthlyequity, coverage và uncertainty.",
              "- multi-agent-ledgers.json.gz: fullreference/accountrecords. agent-entries-trades.json.gz vàagent-exits-ledgers.json.gz giữ chi tiết từng agent. Reference exit rows có stop decision timestamps; account rows giữ fills/quantity/P&L gọn hơn.", "",
              "```powershell", "$env:PYTHONPATH='backend'", ".venv/Scripts/python -m scripts.research_entries", ".venv/Scripts/python -m scripts.research_exits", ".venv/Scripts/python -m scripts.compare_agents", ".venv/Scripts/python -m scripts.report_agents", ".venv/Scripts/python -m pytest -q", "```", "",
              "Cần rawdata/studycapture local đã hash trong manifest; cache không commit và recollect có thể sửa candle. Các script tạo JSON đầy đủ tại local và gzip deterministic để commit ledger, không bỏ bản ghi thua. Báo cáo cũ không bị ghi đè bằng số sửa mới.", ""]
    (folder/"multi-agent-comparison.md").write_text("\n".join(lines),encoding="utf-8")


if __name__=="__main__":main()
