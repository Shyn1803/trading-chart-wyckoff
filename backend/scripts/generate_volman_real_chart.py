"""Build a real-candle Volman chart audit from archived XAUUSD 15m data.

Every chart is re-checked against find_signals(). Manual review notes are
explicitly separate from detector acceptance and are not used as trade rules.
"""

from __future__ import annotations

import bisect
from datetime import UTC, datetime
from html import escape
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from app.analysis import gold_breakout as g
from app.models import INTERVALS
from scripts.validate_volman_archive import daily_bars_from, load_csv


ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / ".team/data/xauusd_15m.csv"
OUT = ROOT / "frontend/public"
IMAGES = OUT / "volman-real-chart"
CASES = (
    dict(id="bb_2025_buy", kind="BB", when="2025-10-13 05:00", title="BB · cụm cuối tương đối gọn",
         review="Đọc được trên chart", tone="good",
         note="Giá nằm trên EMA20 đang dốc lên. Bốn nến cuối tạo cụm hẹp sát biên trên; EMA tiến từ dưới lên. Hộp 12 nến là vùng tham chiếu để lấy biên, không nên gọi cả 12 nến là block nén."),
    dict(id="bb_2024_review", kind="BB", when="2024-04-18 10:15", title="BB · code nhận nhưng cần xem lại",
         review="Ứng viên yếu về hình", tone="warn",
         note="Giá/EMA20 thuận hướng, nhưng nến ngay trước cú phá lùi khá sâu về EMA. Cụm bốn nến cuối không giữ sát biên liên tục như một buildup rõ. Đây là nơi hình lý tưởng và detector đang lệch nhau."),
    dict(id="bb_2026_sell", kind="BB", when="2026-03-19 05:30", title="BB SELL · cụm nhỏ gần EMA20",
         review="Đọc được trên chart", tone="good",
         note="EMA20 dốc xuống; các nến cuối lặp lại quanh biên dưới, bị giữ dưới EMA. Cú đóng dưới biên là nến xác nhận của code; open nến sau là entry tham chiếu."),
    dict(id="ps_2024_buy", kind="PS", when="2024-01-15 06:15", title="PS · hồi nhỏ về EMA20",
         review="Biến thể dự án", tone="neutral",
         note="Sau xung lực, cụm ba nến nhỏ quay về vùng EMA20. Đây là nén cục bộ của pullback, không phải BB nguyên bản; mức phá là đỉnh cụm."),
    dict(id="sb_2024_sell", kind="SB", when="2024-01-09 19:30", title="SB · xem đúng thứ tự 1 / F / 2",
         review="Chuỗi sự kiện", tone="neutral",
         note="EMA20 dốc xuống cho bối cảnh SELL. Đánh dấu phá thứ nhất, nến xác nhận thất bại rồi phá thứ hai; hai pivot gần EMA riêng lẻ chưa đủ gọi SB."),
    dict(id="pbp_2024_sell", kind="PB", when="2024-01-09 17:30", title="PBP · đường của nhịp hồi thực",
         review="Biến thể dự án", tone="neutral",
         note="EMA20 dốc xuống; nhịp hồi tiến về EMA. Đường xanh chỉ nối cực trị trong chính nhịp hồi, không kéo từ một đỉnh xa. Cú phá đường và đáy nến trước tạo tín hiệu."),
)


def chart(case: dict, bars, times, daily_bars, daily) -> dict:
    target = int(datetime.strptime(case["when"], "%Y-%m-%d %H:%M").replace(tzinfo=UTC).timestamp())
    idx = bisect.bisect_left(times, target)
    if idx >= len(bars) or bars[idx].time != target:
        raise ValueError(f"Missing exact archived 15m bar: {case['when']}")
    left = max(0, idx - 700)
    window = bars[left:idx + 80]
    ctx = g.build_stop_context(window, "15m", daily_bars=daily_bars)
    signals = g.find_signals(window, INTERVALS["15m"], daily, timeframe="15m",
                             daily_bars=daily_bars, ctx=ctx, symbol="XAUUSD")
    found = [s for s in signals if s["sleeve"].key == g.VOLMAN_SLEEVE.key
             and window[s["index"]].time == target and s["meta"]["volman_kind"] == case["kind"]]
    if len(found) != 1:
        raise RuntimeError(f"Expected one {case['kind']} at {case['when']}; found {len(found)}")
    signal = found[0]
    i = signal["index"]
    geom = signal["entry_factors"]["volman"]
    ema = g._ema_series([b.close for b in window], 20)
    atr = ctx["atr"][i]
    sign = signal["sign"]
    start, end = i - 29, i + 3
    view = window[start:end]
    chart_times = [b.time for b in view]

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "svg.fonttype": "none"})
    fig, ax = plt.subplots(figsize=(13, 5.4))
    fig.patch.set_facecolor("#101827")
    ax.set_facecolor("#172238")
    xsignal = i - start
    ax.axvspan(xsignal - .46, xsignal + .46, color="#fbbf24", alpha=.14, zorder=0)
    ax.axvspan(xsignal + .54, xsignal + 1.46, color="#34d399", alpha=.11, zorder=0)
    for x, b in enumerate(view):
        color = "#10b981" if b.close >= b.open else "#f87171"
        ax.vlines(x, b.low, b.high, color=color, lw=1.1, zorder=3)
        ax.add_patch(Rectangle((x - .29, min(b.open, b.close)), .58,
                               max(.035, abs(b.close - b.open)), fc=color, ec=color, zorder=4))
    ax.plot(range(len(view)), ema[start:end], color="#fbbf24", lw=2.1, label="EMA20 thực", zorder=5)

    def x_at(ts: int) -> int:
        pos = bisect.bisect_left(chart_times, ts)
        if pos >= len(chart_times) or chart_times[pos] != ts:
            raise ValueError(f"Pattern point not inside chart: {ts}")
        return pos

    if case["kind"] == "BB":
        a, b = x_at(geom["full_box_start"]), x_at(geom["full_box_end"])
        ax.add_patch(Rectangle((a - .45, geom["full_box_low"]), b - a + .9,
                               geom["full_box_high"] - geom["full_box_low"],
                               fill=False, ec="#7891b3", ls="--", lw=1.2,
                               label="12 nến tham chiếu", zorder=1))
    a, b = x_at(geom["box_start"]), x_at(geom["box_end"])
    ax.add_patch(Rectangle((a - .45, geom["box_low"]), b - a + .9,
                           geom["box_high"] - geom["box_low"],
                           fc="#2b91b8", ec="#56c4ed", alpha=.22, lw=1.5,
                           label="Cụm được xét", zorder=1))
    ax.hlines(geom["barrier"], max(0, x_at(geom["barrier_start"])), xsignal + .65,
              color="#65a8ff", ls="--", lw=1.8, label="Biên phá", zorder=2)
    if case["kind"] == "SB":
        for key, label, level in (("first_break_at", "1", geom["first_break_level"]),
                                  ("failure_at", "F", geom["first_break_level"]),
                                  ("second_break_at", "2", geom["barrier"])):
            xx = x_at(geom[key])
            ax.scatter([xx], [level], s=48, color="#65a8ff", zorder=7)
            ax.annotate(label, (xx, level), xytext=(5, 11), textcoords="offset points",
                        color="white", fontweight="bold", fontsize=10)
    if case["kind"] == "PB":
        p = geom["leg1"]
        ax.plot([x_at(p["time"]), xsignal], [p["price"], geom["line_break_price"]],
                color="#93b5ff", lw=2.3, label="Đường hồi của mẫu", zorder=6)
    entry = window[i + 1].open
    ax.scatter([xsignal + 1], [entry], marker="^" if sign == 1 else "v",
               s=90, color="#34d399", edgecolor="white", lw=.7, zorder=8, label="Open nến sau")
    ax.hlines(signal["stop"], max(0, xsignal - 8), len(view) - .3,
              color="#fb7185", ls=":", lw=1.5, label="SL ban đầu")
    ax.set_xlim(-.7, len(view) - .3)
    ax.set_xticks(range(0, len(view), 4),
                  [datetime.fromtimestamp(view[j].time, UTC).strftime("%d/%m %H:%M")
                   for j in range(0, len(view), 4)])
    ax.tick_params(colors="#cbd5e1", labelsize=9)
    ax.grid(color="#44546e", alpha=.23, lw=.5)
    for spine in ax.spines.values():
        spine.set_color("#44546e")
    ax.set_title(f"XAUUSD 15m  ·  {case['when']} UTC  ·  {'BUY' if sign == 1 else 'SELL'}",
                 loc="left", color="white", fontsize=14, fontweight="bold", pad=13)
    ax.legend(loc="lower center", bbox_to_anchor=(.5, -.25), ncol=4,
              facecolor="#172238", edgecolor="#44546e", labelcolor="white", fontsize=9)
    fig.subplots_adjust(left=.085, right=.96, top=.90, bottom=.26)
    asset = IMAGES / f"{case['id']}.svg"
    fig.savefig(asset, format="svg", facecolor=fig.get_facecolor())
    plt.close(fig)
    asset.write_text("\n".join(line.rstrip() for line in asset.read_text().splitlines()) + "\n",
                     encoding="utf-8")
    result = dict(sign=sign, atr=atr, entry=entry, stop=signal["stop"], barrier=geom["barrier"],
                  ema=ema[i], slope=(ema[i] - ema[i - 5]) * sign / atr,
                  dist=(window[i].close - ema[i]) * sign / atr)
    if case["kind"] == "BB":
        result["local_width"] = (geom["box_high"] - geom["box_low"]) / atr
        result["context_width"] = (geom["full_box_high"] - geom["full_box_low"]) / atr
    return result


def main() -> None:
    IMAGES.mkdir(parents=True, exist_ok=True)
    bars = load_csv(ARCHIVE, 1798761600)
    times = [b.time for b in bars]
    daily_bars = daily_bars_from(bars)
    daily = g.daily_rows(daily_bars)
    cards = []
    for case in CASES:
        m = chart(case, bars, times, daily_bars, daily)
        kind = "PBP" if case["kind"] == "PB" else case["kind"]
        slope_text = "dốc lên" if m["sign"] == 1 else "dốc xuống"
        side_text = "trên" if m["sign"] == 1 else "dưới"
        metrics = (f"EMA20 {m['ema']:.2f} · {slope_text} {m['slope']:.2f} ATR / 5 nến"
                   f" · close ở {side_text} EMA {m['dist']:.2f} ATR")
        if case["kind"] == "BB":
            metrics += f" · cụm cuối rộng {m['local_width']:.2f} ATR · 12 nến tham chiếu {m['context_width']:.2f} ATR"
        cards.append(f'''<article class="card {case['tone']}">
          <div class="card-top"><span>{kind} · {escape(case['when'])} UTC</span><span class="badge">{escape(case['review'])}</span></div>
          <h2>{escape(case['title'])}</h2>
          <a href="volman-real-chart/{case['id']}.svg" target="_blank"><img src="volman-real-chart/{case['id']}.svg" alt="Chart nến thật {escape(case['title'])}" loading="lazy"></a>
          <p class="metrics">{escape(metrics)}</p>
          <p><b>Đọc tại thời điểm tín hiệu:</b> {escape(case['note'])}</p>
          <p class="prices">Biên {m['barrier']:.2f} · open nến sau {m['entry']:.2f} · SL {m['stop']:.2f}</p>
        </article>''')
    html = '''<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Volman trên chart XAUUSD thật</title><style>
:root{color-scheme:dark;font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:#0b1220;color:#e7effa}*{box-sizing:border-box}body{margin:0}a{color:#7cdeee}a:hover{color:#b6f1f5}
header{padding:58px max(22px,calc((100vw - 1300px)/2));background:linear-gradient(125deg,#19334a,#0b1220 70%);border-bottom:1px solid #314259}h1{font-size:clamp(2.2rem,4.8vw,4rem);line-height:1.07;letter-spacing:-.04em;max-width:1000px;margin:8px 0 20px}.eyebrow{font-size:12px;letter-spacing:.18em;text-transform:uppercase;color:#f4c87f;font-weight:800}.lead{max-width:930px;color:#bfd0e2;line-height:1.65;font-size:1.08rem}.callout{border-left:4px solid #f5bb68;background:#2b2730;padding:16px 20px;border-radius:0 10px 10px 0;max-width:1050px;line-height:1.6;margin:24px 0}.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;max-width:1100px;margin:20px 0}.steps span{border:1px solid #486178;background:#15273b;padding:12px;border-radius:10px;font-size:13px;line-height:1.45;color:#d3e2ee}.steps b{color:#f4c87f}main{max-width:1340px;margin:auto;padding:30px 20px 80px}.card{background:#142239;border:1px solid #344c62;border-radius:18px;padding:22px;margin:25px 0}.card.warn{border-color:#9b6859}.card.good{border-color:#39796e}.card-top{display:flex;justify-content:space-between;gap:12px;color:#7bd7e3;font-size:12px;letter-spacing:.08em;text-transform:uppercase;font-weight:800}.badge{background:#283d53;color:#e6f1fb;padding:6px 9px;border-radius:8px;letter-spacing:0}.warn .badge{background:#54372f;color:#ffccad}.good .badge{background:#245045;color:#b9f5d5}.card h2{font-size:1.6rem;margin:9px 0 16px}.card img{width:100%;height:auto;display:block;border-radius:11px;background:#101827}.card p{line-height:1.6;color:#cbd8e8}.metrics{color:#f9d493!important;background:#282b37;border:1px solid #69543a;border-radius:10px;padding:12px 14px;font-family:ui-monospace,SFMono-Regular,monospace;font-size:13px}.prices{color:#a9d9ce!important;font-family:ui-monospace,SFMono-Regular,monospace;font-size:13px}.method{color:#adbed1;line-height:1.7;margin:38px 0 0;border-top:1px solid #344c62;padding-top:24px}@media(max-width:850px){.steps{grid-template-columns:repeat(2,1fr)}}@media(max-width:650px){header{padding:40px 18px}main{padding:16px 10px 60px}.card{padding:12px}.card-top{display:block}.badge{display:inline-block;margin-top:8px}.card h2{font-size:1.3rem}.steps{grid-template-columns:1fr}}
</style></head><body><header><div class="eyebrow">Kiểm tra chart thực tế · XAUUSD 15m</div><h1>Từ setup giả định sang nến thật</h1>
<p class="lead">Mỗi ảnh lấy từ archive XAUUSD 15m và được kiểm tra lại bằng <code>find_signals()</code> của bản 3.5.3. EMA20 tính từ close của nến thật. Đường và hộp thể hiện đúng tọa độ code trả về; trục dọc là giá vàng trong archive.</p>
<div class="steps"><span><b>1 · Bối cảnh</b><br>Đọc hướng EMA20 và đỉnh/đáy đã hình thành.</span><span><b>2 · Cụm hiện tại</b><br>Vẽ chỉ các nến tạo mẫu; 12 nến BB là vùng tham chiếu.</span><span><b>3 · Biên phá</b><br>Xác định mức trước nến tín hiệu, xem giá có buildup sát biên.</span><span><b>4 · Khớp &amp; SL</b><br>Code xác nhận close phá biên, dùng open nến sau; SL từ cấu trúc mẫu.</span></div>
<div class="callout"><b>Điều cần sửa trong cách đọc BB:</b> hộp nét đứt 12 nến hiện là vùng tham chiếu để tính biên; cụm xanh cuối mới là nơi tìm buildup gần EMA và biên. Ví dụ 18/04/2024 cho thấy code vẫn nhận một cụm có nến cuối lùi khỏi biên. Vì vậy ảnh được ghi “cần xem lại”, không dùng nó làm mẫu BB đẹp. EMA20 chỉ cho bối cảnh; entry vẫn phải qua biên của chính mẫu.</div>
<a href="/volman-models.html">Xem lại sơ đồ khái niệm →</a></header><main>'''+"\n".join(cards)+f'''<div class="method"><b>Cách dựng:</b> nến và timestamp gốc từ <code>.team/data/xauusd_15m.csv</code>; mỗi ảnh chỉ có 29 nến trước, nến tín hiệu và hai nến sau. Vùng vàng là nến xác nhận; nền xanh là nến sau. Nhận xét “đọc được” và “cần xem lại” là kiểm tra hình học bằng mắt, tách khỏi điều kiện <code>find_signals()</code>; không dùng nến tương lai để chấm mẫu. Đây là bản chuyển thể XAUUSD 15m; sách gốc minh họa chủ yếu EURUSD 70 tick. Số liệu không phải backtest thực thi. <a href="https://moecapital.com/fx/%5BBob_Volman%5D_Forex_Price_Action_Scalping(rasabourse.com).pdf#page=118" target="_blank" rel="noopener noreferrer">Đối chiếu chương Block Break của Volman</a>.</div></main></body></html>'''
    (OUT / "volman-real-chart.html").write_text(html, encoding="utf-8")
    print(f"Wrote {len(cards)} real charts and volman-real-chart.html")


if __name__ == "__main__":
    main()
