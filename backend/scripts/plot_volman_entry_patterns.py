"""Plot four archived XAUUSD 15m Volman-branch signals with their actual code geometry.

Requires the local .team/data/xauusd_15m.csv archive and matplotlib. The fixed
timestamps are signals from the 2024–2026 baseline validation report.
"""

from __future__ import annotations

import bisect
from datetime import UTC, datetime
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from app.analysis import gold_breakout as g
from app.models import INTERVALS
from scripts.validate_volman_archive import daily_bars_from, load_csv


ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / ".team/data/xauusd_15m.csv"
OUTPUT = ROOT / "docs/verification/volman-entry-patterns.png"
EXAMPLES = (
    ("BB", 1713435300, "Block Squeeze"),
    ("PS", 1705299300, "Pullback Squeeze (project variant)"),
    ("SB", 1704828600, "Second Break"),
    ("PB", 1704821400, "PBP · Pattern Break Pullback (project variant)"),
)


def main() -> None:
    bars = load_csv(ARCHIVE, 1798761600)
    times = [b.time for b in bars]
    daily_bars = daily_bars_from(bars)
    daily = g.daily_rows(daily_bars)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})
    fig, axes = plt.subplots(2, 2, figsize=(17, 10), dpi=180)
    fig.patch.set_facecolor("#101827")
    for ax, (kind, target, title) in zip(axes.flat, EXAMPLES, strict=True):
        idx = bisect.bisect_left(times, target)
        left = max(0, idx - 700)
        window = bars[left:idx + 80]
        ctx = g.build_stop_context(window, "15m", daily_bars=daily_bars)
        signals = g.find_signals(
            window, INTERVALS["15m"], daily, timeframe="15m",
            daily_bars=daily_bars, ctx=ctx, symbol="XAUUSD",
        )
        matches = [
            s for s in signals if s["sleeve"].key == g.VOLMAN_SLEEVE.key
            and window[s["index"]].time == target
            and s["meta"]["volman_kind"] == kind
        ]
        if len(matches) != 1:
            raise RuntimeError(f"Expected one {kind} signal at {target}; found {len(matches)}")
        signal = matches[0]
        i = signal["index"]
        geom = signal["entry_factors"]["volman"]
        bar, next_bar = window[i], window[i + 1]
        atr = ctx["atr"][i]
        assert (bar.close - geom["barrier"]) * signal["sign"] > 0
        assert abs(next_bar.open - bar.close) <= g.VOLMAN_MAX_OPEN_GAP_ATR * atr
        if kind == "SB":
            assert geom["barrier_start"] == window[i - 1].time
            assert 2 <= geom["gap_bars"] <= 6
            assert geom["first_break_at"] < geom["failure_at"] < geom["second_break_at"]
        if kind == "PB":
            assert (bar.close - geom["line_break_price"]) * signal["sign"] > 0
        ema20 = g._ema_series([b.close for b in window], 20)
        start = i - 17 if kind in ("BB", "PS") else i - 15
        if kind == "SB":
            start = min(start, bisect.bisect_left(times, geom["first_break_at"]) - left - 9)
        start = max(0, start)
        end = i + 3
        view = window[start:end]
        green, red, amber, blue = "#10b981", "#f87171", "#fbbf24", "#60a5fa"
        ax.set_facecolor("#172238")
        ax.axvspan(i - start - 0.45, i - start + 0.45, color=amber, alpha=.13)
        ax.axvspan(i - start + .55, i - start + 1.45, color=green, alpha=.10)
        ax.plot(range(len(view)), ema20[start:end], color=amber, lw=1.8, label="EMA20", zorder=2)
        for x, b in enumerate(view):
            color = green if b.close >= b.open else red
            ax.vlines(x, b.low, b.high, color=color, linewidth=1.2, zorder=3)
            ax.add_patch(Rectangle(
                (x - .32, min(b.open, b.close)), .64,
                max(abs(b.close - b.open), .035),
                facecolor=color, edgecolor=color, zorder=4,
            ))

        def bar_x(ts: int) -> float:
            return bisect.bisect_left([b.time for b in view], ts)

        box_x0 = bar_x(geom["box_start"])
        box_x1 = bar_x(geom["box_end"])
        if kind == "BB":
            full_x0 = bar_x(geom["full_box_start"])
            full_x1 = bar_x(geom["full_box_end"])
            ax.add_patch(Rectangle(
                (full_x0 - .48, geom["full_box_low"]), full_x1 - full_x0 + .96,
                geom["full_box_high"] - geom["full_box_low"],
                facecolor="none", edgecolor=blue, linestyle="--", linewidth=1.3,
                label="Full 12-bar block", zorder=1,
            ))
        ax.add_patch(Rectangle(
            (box_x0 - .48, geom["box_low"]), box_x1 - box_x0 + .96,
            geom["box_high"] - geom["box_low"],
            facecolor=blue, edgecolor=blue, alpha=.13, linewidth=1.4,
            label="Final build-up" if kind == "BB" else "Pattern candles", zorder=1,
        ))
        barrier_start = max(0, bar_x(geom["barrier_start"]))
        ax.hlines(geom["barrier"], barrier_start, i - start + .8,
                  color=blue, linestyle="--", linewidth=1.8,
                  label="Prior-bar extreme" if kind == "PB" else "Break barrier")
        if kind == "PB":
            p1, p2 = geom["leg1"], geom["leg2"]
            x1, x2 = bar_x(p1["time"]), bar_x(p2["time"])
            xi = i - start
            yi = geom["line_break_price"]
            ax.plot([x1, xi], [p1["price"], yi], color=blue, lw=2.2, zorder=5,
                    label="Pullback line")
            ax.scatter([x1, x2], [p1["price"], p2["price"]], color=blue, s=28, zorder=6)
        elif kind == "SB":
            first_x = bar_x(geom["first_break_at"])
            failure_x = bar_x(geom["failure_at"])
            second_x = bar_x(geom["second_break_at"])
            for label, xp, price in (
                ("1 break", first_x, geom["first_break_level"]),
                ("F failed", failure_x, geom["first_break_level"]),
                ("2 break", second_x, geom["barrier"]),
            ):
                ax.scatter([xp], [price], color=blue, s=35, zorder=6)
                ax.annotate(label, (xp, price), xytext=(5, 10),
                            textcoords="offset points", color="white", fontsize=8)

        ax.hlines(signal["stop"], max(0, i - start - 6), len(view) - .25,
                  color=red, linestyle=":", linewidth=1.4, label="Initial SL")

        entry = window[i + 1].open
        ax.hlines(entry, i - start + .6, len(view) - .25, color=green,
                  linestyle=":", linewidth=1.8, label="Next-bar open entry")
        ax.scatter([i - start + 1], [entry], marker="^" if signal["sign"] == 1 else "v",
                   s=90, color=green, edgecolor="white", linewidth=.6, zorder=7)
        ax.text(i - start, ax.get_ylim()[1], " break", va="top", color=amber,
                fontsize=9, fontweight="bold")
        ax.set_title(
            f"{kind}  ·  {title}  ·  {'BUY' if signal['sign'] == 1 else 'SELL'}\n"
            f"{datetime.fromtimestamp(target, UTC):%Y-%m-%d %H:%M} UTC",
            loc="left", color="white", fontsize=11, fontweight="bold", pad=11,
        )
        ax.set_xlim(-.8, len(view) - .2)
        ax.grid(color="#44546e", alpha=.27, linewidth=.5)
        ax.tick_params(colors="#cbd5e1")
        ax.spines[:].set_color("#44546e")
        ax.set_xticks(range(0, len(view), 3),
                      [datetime.fromtimestamp(view[x].time, UTC).strftime("%H:%M")
                       for x in range(0, len(view), 3)])
        ax.legend(loc="lower left" if signal["sign"] == 1 else "upper left",
                  facecolor="#172238", edgecolor="#44546e", labelcolor="white", fontsize=8)
    fig.suptitle("CURRENT CODE · XAUUSD 15m · four real signals (2024)",
                 color="white", fontsize=17, fontweight="bold", y=.99)
    fig.text(.5, .016,
             "Blue = setup geometry  ·  amber = signal candle / EMA20  ·  green dotted = entry at next candle open",
             ha="center", color="#cbd5e1", fontsize=10)
    fig.tight_layout(rect=(0, .035, 1, .96), h_pad=2.5, w_pad=2)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT, facecolor=fig.get_facecolor())
    print(f"Checked four breakout geometries and next-open gaps: {OUTPUT}")


if __name__ == "__main__":
    main()
