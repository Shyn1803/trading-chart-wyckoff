"""Generate deterministic educational Volman setup diagrams for the local site.

These are hypothetical candle sequences, never historical trades or detector output.
The HTML deliberately separates BB compression from the project's PS/PBP variants.
"""

from __future__ import annotations

from html import escape
from pathlib import Path


OUT = Path(__file__).resolve().parents[2] / "frontend" / "public"
ASSETS = OUT / "volman-models"
BOOK = "https://itsca-brokers.net/wp-content/uploads/2022/02/Bob-Volman-itsca-brokers-Forex-Price-Action-Scalping-an-in-depth-look-into-the-field-of-professional-scalping-2011.pdf"


def bars_from_closes(closes: list[float]) -> list[dict[str, float]]:
    result = []
    for i, close in enumerate(closes):
        open_ = closes[i - 1] if i else close - 1.6
        result.append(dict(o=open_, h=max(open_, close) + 1.1, l=min(open_, close) - 1.1, c=close))
    return result


SCENARIOS = [
    dict(id="bb_end", setup="BB", title="BB · block ở cuối pullback", tag="Nén thật · bối cảnh 1",
         detail="Sau nhịp hồi về EMA20, nhiều nến đi ngang và chồng lấn trong hộp nhỏ. Biên theo hướng giao dịch được thử nhiều lần; phá biên mới là tín hiệu.",
         closes=[40, 44, 49, 55, 61, 64, 61, 58, 56, 57, 58, 57, 59, 58, 59, 64, 69],
         ema=[42, 43, 44, 46, 48, 50, 52, 54, 55, 55.5, 56, 56.5, 57, 57.4, 57.8, 58.3, 59],
         box=(8, 14, 54, 60.1), barrier=60.1, signal=15, markers=[(8, "hồi"), (12, "chạm 1"), (14, "chạm 2")]),
    dict(id="bb_horizontal", setup="BB", title="BB · block là pullback ngang", tag="Nén thật · bối cảnh 2",
         detail="Sau xung lực, giá không hồi sâu mà dừng theo chiều ngang. Hộp nhỏ là chính nhịp pullback; không cần đường xu hướng chéo.",
         closes=[40, 44, 49, 54, 60, 66, 68, 67, 66, 68, 67, 68, 67, 68, 67, 72, 76],
         ema=[42, 43, 44, 46, 48, 51, 54, 56, 58, 59, 60, 61, 62, 63, 64, 65, 66],
         box=(7, 14, 64, 69.1), barrier=69.1, signal=15, markers=[(9, "chạm 1"), (13, "chạm 2")]),
    dict(id="ps", setup="PS", title="PS · cụm hồi gần EMA20", tag="Biến thể dự án · nén cục bộ",
         detail="Có xung lực trước, rồi cụm hồi ngắn, thân/râu tương đối nhỏ và chồng lấn gần EMA20. Phá cực trị cụm hồi; PS không thuộc bảy tên setup gốc.",
         closes=[40, 44, 49, 55, 61, 66, 68, 65, 62, 60, 59, 60, 64, 69],
         ema=[41, 42, 44, 46, 49, 52, 55, 57, 58, 58.5, 59, 59.4, 60, 61],
         box=(9, 11, 57, 63), barrier=63, signal=12, markers=[(6, "xung lực"), (10, "cụm nhỏ")]),
    dict(id="sb", setup="SB", title="SB · phá đầu thất bại, phá lần hai", tag="Chuỗi sự kiện · không cần hộp",
         detail="Hồi về EMA20 → phá lần 1 → quay lại, không đi tiếp → phá lần 2. Hai pivot gần nhau mà thiếu lần phá thất bại không tạo SB.",
         closes=[40, 44, 49, 55, 61, 65, 62, 59, 57, 60, 63, 60, 58, 60, 64, 68],
         ema=[41, 42, 44, 47, 50, 53, 55, 56, 57, 57.5, 58, 58.5, 59, 59.5, 60, 61],
         box=None, barrier=61.1, signal=14, markers=[(10, "1"), (12, "F"), (14, "2")],
         zone=(8, 13, 55, 65)),
    dict(id="pbp", setup="PBP", title="PBP · phá đường của nhịp hồi", tag="Biến thể từ sách khác · hồi có dốc",
         detail="Sau xung lực, nhịp hồi chéo có các cực trị đi ngược xu hướng. Đường chỉ nối các điểm của chính nhịp hồi; tín hiệu phá đường và cực trị nến trước.",
         closes=[40, 44, 49, 55, 61, 67, 66, 63, 61, 59, 58, 60, 65, 70],
         ema=[41, 42, 44, 47, 50, 53, 55, 57, 58, 59, 59.5, 60, 60.5, 61],
         box=None, barrier=62, signal=12, markers=[(5, "đỉnh"), (10, "hồi")],
         diagonal=(5, 69, 12, 59)),
]

INVALID = [
    dict(id="tiny_far", title="Nến nhỏ nhưng xa EMA / thiếu bối cảnh",
         detail="Vài nến nhỏ một mình không chứng minh có block tốt. Cần xem vùng giá chồng lấn, biên rõ và vị trí trong xu hướng/range.",
         closes=[40, 44, 49, 55, 62, 69, 72, 73, 72, 73, 72, 76],
         ema=[40, 41, 43, 45, 47, 49, 51, 53, 55, 57, 59, 61],
         box=(7, 10, 70, 75), barrier=75, signal=11, markers=[(9, "xa EMA")]),
    dict(id="false_break", title="Phá thẳng từ đáy range, thiếu buildup",
         detail="Giá lao từ biên đối diện tới biên trên rồi phá ngay. Đó không phải cụm nén áp sát biên; sách mô tả đây là bối cảnh dễ thành false break.",
         closes=[50, 55, 49, 54, 48, 55, 49, 48, 54, 65, 51, 47],
         ema=[50, 50, 50, 50, 50, 50, 50, 50, 51, 52, 52, 51],
         box=(1, 8, 46, 56.1), barrier=56.1, signal=9, markers=[(7, "từ đáy"), (10, "quay lại")]),
    dict(id="tease", title="Cụm nhỏ ở giữa range, chưa áp sát biên",
         detail="Giá phá mép cụm nhỏ nhưng còn cách biên range lớn. Đây chỉ là tease của biên, chưa phải phá range có buildup tại biên.",
         closes=[49, 52, 55, 59, 62, 58, 56, 57, 56, 57, 60, 61, 58],
         ema=[51, 52, 53, 54, 55, 56, 56, 56.2, 56.4, 56.6, 57, 57.5, 58],
         box=(6, 9, 54, 59), barrier=65, signal=10, markers=[(8, "cụm giữa"), (10, "chưa qua biên")]),
    dict(id="two_pivots", title="Hai pivot nhưng không có break 1 thất bại",
         detail="Hai đáy hồi cao dần có thể là cấu trúc tăng, nhưng chưa đủ để gọi SB nếu không xác định được break lần đầu rồi thất bại.",
         closes=[40, 45, 50, 56, 62, 65, 61, 58, 59, 60, 59, 61, 60, 64, 68],
         ema=[42, 43, 45, 48, 51, 54, 56, 57, 58, 58.5, 59, 59.5, 60, 60.5, 61],
         box=None, barrier=63, signal=13, markers=[(7, "pivot 1"), (10, "pivot 2")]),
]


def mirrored(values: list[dict[str, float]], sell: bool) -> list[dict[str, float]]:
    if not sell:
        return values
    return [dict(o=120 - b["o"], h=120 - b["l"], l=120 - b["h"], c=120 - b["c"]) for b in values]


def svg_for(data: dict, sell: bool = False, invalid: bool = False) -> str:
    base = bars_from_closes(data["closes"])
    bars = mirrored(base, sell)
    transform = (lambda v: 120 - v) if sell else (lambda v: v)
    ema = [transform(v) for v in data["ema"]]
    values = [v for b in bars for v in (b["h"], b["l"])] + ema
    if data.get("barrier") is not None:
        values.append(transform(data["barrier"]))
    if data.get("box"):
        values.extend([transform(data["box"][2]), transform(data["box"][3])])
    low, high = min(values) - 4, max(values) + 4
    top, bottom = 37, 259
    n = len(bars)
    left, step = 56, 37
    x = lambda i: left + i * step
    y = lambda v: top + (high - v) / (high - low) * (bottom - top)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="780" height="318" viewBox="0 0 780 318" role="img" aria-label="{escape(data["title"])} {"SELL" if sell else "BUY"}">',
           '<rect width="780" height="318" rx="16" fill="#101827"/>',
           '<rect x="38" y="28" width="680" height="240" rx="12" fill="#111e30" stroke="#29384d"/>']
    for j in range(1, 4):
        gy = 28 + j * 60
        out.append(f'<line x1="38" x2="718" y1="{gy}" y2="{gy}" stroke="#2a3749" stroke-dasharray="3 6"/>')
    if data.get("box"):
        a, b, p, q = data["box"]
        upper, lower = sorted((y(transform(p)), y(transform(q))))
        out.append(f'<rect x="{x(a)-15}" y="{upper:.1f}" width="{x(b)-x(a)+30}" height="{lower-upper:.1f}" fill="{"#66493a" if invalid else "#165b69"}" fill-opacity=".34" stroke="{"#db8e69" if invalid else "#54bfd0"}" stroke-width="1.5" stroke-dasharray="5 4"/>')
    if data.get("zone"):
        a, b, p, q = data["zone"]
        upper, lower = sorted((y(transform(p)), y(transform(q))))
        out.append(f'<rect x="{x(a)-15}" y="{upper:.1f}" width="{x(b)-x(a)+30}" height="{lower-upper:.1f}" fill="#6b4c2b" fill-opacity=".26" stroke="#b78b55" stroke-dasharray="4 4"/>')
    if data.get("barrier") is not None:
        yy = y(transform(data["barrier"]))
        out.append(f'<line x1="{x(5)-17}" x2="{x(min(n-1,data["signal"]))+25}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#f5bb5b" stroke-width="2" stroke-dasharray="8 5"/>')
        out.append(f'<text x="724" y="{yy+4:.1f}" fill="#f5bb5b" font-size="11" font-family="Arial">BIÊN</text>')
    pts = " ".join(f"{x(i)},{y(v):.1f}" for i, v in enumerate(ema))
    out.append(f'<polyline points="{pts}" fill="none" stroke="#f59e0b" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>')
    if data.get("diagonal"):
        a, p, b, q = data["diagonal"]
        out.append(f'<line x1="{x(a)}" y1="{y(transform(p)):.1f}" x2="{x(b)}" y2="{y(transform(q)):.1f}" stroke="#86a7ff" stroke-width="2.3" stroke-dasharray="6 4"/>')
    for i, bar in enumerate(bars):
        color = "#2ac7a1" if bar["c"] >= bar["o"] else "#f06775"
        xx = x(i)
        out.append(f'<line x1="{xx}" x2="{xx}" y1="{y(bar["h"]):.1f}" y2="{y(bar["l"]):.1f}" stroke="{color}" stroke-width="2"/>')
        by = min(y(bar["o"]), y(bar["c"]))
        bh = max(3, abs(y(bar["o"]) - y(bar["c"])))
        out.append(f'<rect x="{xx-8}" y="{by:.1f}" width="16" height="{bh:.1f}" rx="1.5" fill="{color}"/>')
        if i == data["signal"]:
            out.append(f'<rect x="{xx-13}" y="{y(bar["h"])-5:.1f}" width="26" height="{y(bar["l"])-y(bar["h"])+10:.1f}" rx="4" fill="none" stroke="{"#ef9b83" if invalid else "#f5d98a"}" stroke-width="1.8"/>')
    for i, label in data.get("markers", []):
        b = bars[i]
        yy = y(b["h"]) - 17 if not sell else y(b["l"]) + 24
        yy = max(27, min(283, yy))
        out.append(f'<text x="{x(i)}" y="{yy:.1f}" text-anchor="middle" fill="#d9e5f5" font-size="11" font-weight="700" font-family="Arial">{escape(label)}</text>')
    sig = bars[data["signal"]]
    sy = y(sig["h"]) - 28 if not sell else y(sig["l"]) + 37
    out.append(f'<text x="{x(data["signal"])}" y="{max(23,min(297,sy)):.1f}" text-anchor="middle" fill="{"#ef9b83" if invalid else "#f5d98a"}" font-size="12" font-weight="700" font-family="Arial">{"KHÔNG VÀO" if invalid else "PHÁ MẪU"}</text>')
    out.append('<text x="48" y="298" fill="#8fa1ba" font-size="12" font-family="Arial">NẾN GIẢ ĐỊNH · EMA20 MÀU CAM · KHÔNG PHẢI DỮ LIỆU BACKTEST</text>')
    out.append('</svg>')
    return "\n".join(out)


def card(data: dict, sell: bool | None = None, invalid: bool = False) -> str:
    suffix = "sell" if sell else "buy"
    asset = f"{data['id']}-{suffix}.svg" if not invalid else f"{data['id']}.svg"
    title = data["title"] + (" · SELL" if sell else " · BUY") if not invalid else data["title"]
    tag = "Ví dụ loại bỏ" if invalid else data["tag"]
    return f'''<article class="card {'invalid' if invalid else ''}">
      <div class="card-head"><span class="tag">{escape(tag)}</span><span class="direction">{'SELL' if sell else 'BUY' if not invalid else 'LOẠI'}</span></div>
      <h3>{escape(title)}</h3>
      <a href="volman-models/{asset}" target="_blank" title="Mở ảnh SVG riêng"><img src="volman-models/{asset}" alt="Sơ đồ {escape(title)}" loading="lazy"></a>
      <p>{escape(data['detail'])}</p>
      <a class="asset-link" href="volman-models/{asset}" download>Tải ảnh SVG ↗</a>
    </article>'''


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    for scenario in SCENARIOS:
        for sell in (False, True):
            (ASSETS / f"{scenario['id']}-{'sell' if sell else 'buy'}.svg").write_text(svg_for(scenario, sell), encoding="utf-8")
    for scenario in INVALID:
        (ASSETS / f"{scenario['id']}.svg").write_text(svg_for(scenario, invalid=True), encoding="utf-8")
    active_cards = "\n".join(card(s, sell) for s in SCENARIOS for sell in (False, True))
    invalid_cards = "\n".join(card(s, invalid=True) for s in INVALID)
    html = f'''<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bob Volman · Atlas mô hình nến giả định</title>
<style>
  :root {{ color-scheme:dark; font-family:system-ui,-apple-system,Segoe UI,sans-serif; background:#0b1220; color:#e8eef8; }}
  * {{box-sizing:border-box}} body {{margin:0}} a {{color:#77d7e5}} a:hover {{color:#b6f1f5}}
  header {{padding:64px max(24px,calc((100vw - 1370px)/2)); background:radial-gradient(circle at 20% 0%,#203c54 0,#101d2f 40%,#0b1220 85%); border-bottom:1px solid #26374b}}
  .eyebrow {{color:#eabf75; font-size:12px; font-weight:800; letter-spacing:.2em; text-transform:uppercase}}
  h1 {{font-size:clamp(2.2rem,5vw,4.4rem); line-height:1.06; margin:.35em 0; max-width:900px; letter-spacing:-.05em}}
  .intro {{max-width:890px; font-size:1.12rem; line-height:1.7; color:#b9c9dc}}
  .pillrow {{display:flex; gap:10px; flex-wrap:wrap; margin-top:24px}} .pill {{padding:8px 12px; border:1px solid #426177; border-radius:999px; color:#a9c5d8; font-size:13px}}
  main {{max-width:1420px; padding:30px 24px 90px; margin:auto}}
  .definition {{display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin:8px 0 40px}}
  .definition div {{background:#142235; border:1px solid #30445a; border-radius:16px; padding:20px}}
  .definition strong {{color:#f1ce90; display:block; margin-bottom:8px}} .definition span {{line-height:1.55; color:#c4d2e3; font-size:14px}}
  .note {{border-left:4px solid #f3bc68; background:#2b2630; padding:18px 22px; border-radius:0 12px 12px 0; color:#e9d8b9; line-height:1.6; margin-bottom:44px}}
  .section-head {{display:flex; justify-content:space-between; align-items:end; gap:15px; margin:45px 0 18px; border-bottom:1px solid #33475c; padding-bottom:14px}}
  h2 {{font-size:clamp(1.5rem,3vw,2.3rem); margin:0; letter-spacing:-.035em}} .section-head p {{margin:0;color:#95abc1;max-width:520px;line-height:1.5}}
  .grid {{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}}
  .card {{background:#152236;border:1px solid #344b61;border-radius:18px;padding:20px;box-shadow:0 10px 30px #0002}}
  .card.invalid {{border-color:#73504b;background:#251e29}} .card-head {{display:flex;justify-content:space-between;gap:8px;align-items:center}}
  .tag {{color:#65d3d9;font-size:12px;font-weight:750;text-transform:uppercase;letter-spacing:.08em}} .invalid .tag {{color:#f4a899}}
  .direction {{border-radius:8px;padding:5px 8px;background:#273b4f;color:#d2e7f5;font-weight:800;font-size:11px;letter-spacing:.1em}}
  .card h3 {{font-size:1.24rem;margin:11px 0 15px}} .card img {{width:100%;height:auto;border-radius:10px;display:block;background:#101827}}
  .card p {{min-height:3.2em;line-height:1.55;color:#bdcce0;margin:16px 0 8px;font-size:14px}} .asset-link {{font-size:13px;text-decoration:none}}
  .source {{line-height:1.7;color:#aebfd3;margin-top:45px;padding:20px 0;border-top:1px solid #344b61}}
  @media(max-width:900px) {{.definition {{grid-template-columns:repeat(2,1fr)}} .grid {{grid-template-columns:1fr}} .section-head {{display:block}} .section-head p {{margin-top:10px}}}}
  @media(max-width:550px) {{header {{padding:42px 20px}} main {{padding:22px 12px 65px}} .definition {{grid-template-columns:1fr}} .card {{padding:12px}}}}
</style></head><body>
<header><div class="eyebrow">Atlas nghiên cứu · 17/12/2026</div><h1>Block nén là cụm nến chồng lấn có biên rõ</h1>
<p class="intro">Những hình dưới đây là <b>nến giả định</b> để kiểm tra cách đọc mẫu. Với BB, hãy tìm một cụm nến chồng lấn trong biên hẹp, biên được thử nhiều lần và vị trí có ý nghĩa. Một vài nến nhỏ hoặc chỉ nằm gần EMA20 chưa đủ để gọi là block nén. SB là chuỗi phá–thất bại–phá lại; PBP là phá đường của nhịp hồi.</p>
<div class="pillrow"><span class="pill">10 ảnh mô hình · BUY và SELL</span><span class="pill">4 ảnh dễ nhận nhầm</span><span class="pill">Mỗi ảnh tải SVG riêng</span></div></header>
<main>
<div class="definition">
  <div><strong>BB · block</strong><span>Nhiều nến cùng mắc trong một khoảng giá tương đối hẹp; phần thân và râu chồng lấn. Cả hai biên nên có các lần chạm rõ. Không cần hai trendline hội tụ hay nến nhỏ dần đều đặn.</span></div>
  <div><strong>PS · biến thể</strong><span>Cụm hồi ngắn và nhỏ gần EMA20 sau xung lực. Nén ở đây là cục bộ của pullback; không biến ba nến nhỏ thành một BB nguyên bản.</span></div>
  <div><strong>SB · lần phá hai</strong><span>Phá lần đầu không chạy, giá quay lại, rồi phá lần hai. Chữ “nén” không phải điều kiện định nghĩa; phải thấy đúng thứ tự sự kiện.</span></div>
  <div><strong>PBP · biến thể</strong><span>Nhịp hồi có dốc và đường nối ngay chính nhịp đó. Phá đường hồi; đường trendline kéo từ xa không phải một phần của mẫu.</span></div>
</div>
<div class="note"><b>Điểm tôi sửa trong cách diễn giải:</b> code hiện xét hộp BB 12 nến, phần cuối 4 nến, PS 3 nến và một số ngưỡng ATR. Đây là phép lượng hóa của dự án, chưa tự kiểm tra đầy đủ độ chồng lấn, độ rõ của cả hai biên hoặc buildup sát biên range theo cách đọc bằng mắt. Hình giả định này mô tả <em>cấu trúc cần thấy</em>, không xác nhận mọi tín hiệu hiện có đều đạt.</div>
<div class="section-head"><h2>01 · Mô hình đang xét trong dự án</h2><p>BB có hai bối cảnh hay gặp, mỗi bối cảnh vẽ cả BUY và SELL. PS, SB, PBP cũng được vẽ hai chiều.</p></div>
<div class="grid">{active_cards}</div>
<div class="section-head"><h2>02 · Trường hợp không được gọi là nén hợp lệ</h2><p>Các hình này cho thấy điều kiện bị thiếu. Một cú phá vẫn có thể đi tiếp, nhưng tên setup không nên được gán sai.</p></div>
<div class="grid">{invalid_cards}</div>
<div class="source"><b>Nguồn đối chiếu:</b> <a href="{BOOK}#page=120" target="_blank" rel="noopener noreferrer">Bob Volman, chương Block Break</a>, <a href="{BOOK}#page=90" target="_blank" rel="noopener noreferrer">Second Break</a>, <a href="{BOOK}#page=145" target="_blank" rel="noopener noreferrer">Range Break và bẫy false/tease</a>. PS và PBP là nhãn biến thể trong dự án; PBP lấy ý tưởng từ <i>Understanding Price Action</i> và không nằm trong bảy setup của <i>Forex Price Action Scalping</i>. Hình chỉ minh họa cấu trúc, không phải tín hiệu giao dịch hoặc kết quả backtest.</div>
</main></body></html>'''
    (OUT / "volman-models.html").write_text(html, encoding="utf-8")
    print(f"Wrote {len(SCENARIOS) * 2 + len(INVALID)} SVG diagrams and volman-models.html")


if __name__ == "__main__":
    main()
