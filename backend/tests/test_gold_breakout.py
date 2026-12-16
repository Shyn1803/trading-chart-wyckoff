import random

from app.analysis import gold_breakout as g
from app.analysis.engine import analyze
from app.models import Candle

STEP = 1800
MONDAY = 20_457  # 2026-01-05, London = UTC


def candle(time, open_, close, high=None, low=None):
    return Candle(
        time=time,
        open=open_,
        close=close,
        high=max(open_, close) + .5 if high is None else high,
        low=min(open_, close) - .5 if low is None else low,
    )


def rising_daily(day, days=90):
    """Đủ lịch sử ngày với xu hướng tăng; không đặt vùng cản ngay sát giá hiện tại."""
    rows = [(day - n, 1800.0 + (days - n) * 2.0, 1805.0 + (days - n) * 2.0, 1795.0 + (days - n) * 2.0)
            for n in range(days, 0, -1)]
    return [row for row in rows if g.weekday(row[0])]


def random_bars(days=140, seed=11):
    """Giữ hàm dùng chung cho test_trendlines, test_zones, test_candle_patterns."""
    rng, price, bars = random.Random(seed), 2000.0, []
    for day in range(MONDAY, MONDAY + days):
        if not g.weekday(day):
            continue
        for slot in range(42):  # nghỉ 21:00-24:00 UTC
            close = price + rng.gauss(0, 3)
            bars.append(candle(
                day * g.DAY + slot * STEP,
                price,
                close,
                max(price, close) + rng.random(),
                min(price, close) - rng.random(),
            ))
            price = close
    return bars


def descending_tl_break_bars(*, fomo_spike: bool = False):
    """Dựng chuỗi nến 30m có trendline kháng cự giảm rõ (2 đỉnh pivot),
    cụm nến đảo chiều tăng, rồi nến phá lên dứt khoát (hoặc nến FOMO quá lớn)."""
    start = MONDAY * g.DAY + 6 * 3600
    # Các đỉnh giảm dần ở index 10 (high=2020) và index 20 (high=2014) -> slope = -0.6/nến
    # Tới index 28 đường kháng cự ở ~2009.2; sau đó phá lên!
    prices = [
        # 0..10: đi lên đỉnh 1 tại idx 10 (2020)
        (2005, 2006), (2006, 2007), (2007, 2008), (2008, 2010), (2010, 2012),
        (2012, 2014), (2014, 2015), (2015, 2016), (2016, 2018), (2018, 2019),
        (2019, 2019.5),  # idx 10: pivot high 1 (high=2020)
        # 11..15: giảm nhẹ
        (2019.5, 2017), (2017, 2015), (2015, 2013), (2013, 2011), (2011, 2010),
        # 16..20: hồi lên đỉnh 2 thấp hơn tại idx 20 (high=2014)
        (2010, 2011), (2011, 2012), (2012, 2012.5), (2012.5, 2013),
        (2013, 2013.5),  # idx 20: pivot high 2 (high=2014)
        # 21..26: lùi xuống đáy tích lũy rồi tạo engulfing tăng tại idx 27
        (2013.5, 2012), (2012, 2010), (2010, 2008), (2008, 2007), (2007, 2006),
        (2006, 2005.5),  # idx 26: đỏ nhẹ
        (2005.4, 2007.5),  # idx 27: nhấn chìm tăng (bullish engulfing)
    ]
    bars = [candle(start + i * STEP, o, c) for i, (o, c) in enumerate(prices)]
    # idx 28: nến phá trendline kháng cự (~2009.2)
    if fomo_spike:
        # Biên độ quá lớn (> 2.4 ATR) -> bị loại vì FOMO
        bars.append(candle(start + 28 * STEP, 2007.5, 2026.0, high=2027.0, low=2006.0))
    else:
        # Nến phá dứt khoát (~1.2 ATR, đóng sát đỉnh)
        bars.append(candle(start + 28 * STEP, 2007.5, 2011.2, high=2011.4, low=2007.0))
    # Thêm vài nến chạy tiếp sau khi vào lệnh
    for k in range(29, 36):
        prev = bars[-1].close
        bars.append(candle(start + k * STEP, prev, prev + 1.5))
    return bars


def test_decisive_tl_break_enters_next_open_with_wick_sl_and_3r_tp():
    bars = descending_tl_break_bars(fomo_spike=False)
    plans = [p for p in g.build_plans(bars, "XAUUSD", "30m", "test", rising_daily(MONDAY))
             if p["setup"] == g.CONFLUENCE_SLEEVE.label]
    assert len(plans) == 1
    plan = plans[0]
    assert plan["direction"] == "BUY"
    assert plan["time"] == bars[28].time
    assert plan["entry"] == bars[29].open
    # SL phải nằm dưới râu nến phá (low=2007.0)
    assert plan["stop"] < bars[28].low
    risk = bars[28].close - plan["stop"]
    assert abs((plan["targets"][0] - bars[28].close) - 3.0 * risk) < 1e-6


def test_fomo_oversized_break_candle_is_rejected():
    bars = descending_tl_break_bars(fomo_spike=True)
    plans = [p for p in g.build_plans(bars, "XAUUSD", "30m", "test", rising_daily(MONDAY))
             if p["setup"] == g.CONFLUENCE_SLEEVE.label]
    assert plans == []


def test_break_candle_closing_beyond_tl_start_is_rejected():
    """Nến phá đóng vượt quá điểm bắt đầu (start_price = 2020.0) của trendline -> loại (FOMO)."""
    bars = descending_tl_break_bars(fomo_spike=False)
    # Điểm bắt đầu trendline kháng cự ở idx 10 có high = 2020.0; đẩy giá đóng idx 28 vượt 2020.0
    # nhưng vẫn giữ biên nhỏ bằng cách nâng nhẹ 2 nến trước không vượt TL, hoặc nâng close vượt 2020.1
    # Ở chuỗi mẫu ATR ~ 2.0 -> kéo trendline thấp hơn (high idx 10 = 2012.0, idx 20 = 2010.0) để nến phá ~1.5 ATR vượt 2012.0
    start = MONDAY * g.DAY + 6 * 3600
    bars2 = []
    # Tạo 2 đỉnh nông 2011.5 (idx 10) và 2010.2 (idx 20) -> slope = -0.13/nến, tại idx 28 đường TL ở ~2009.16
    vals = [
        (2008, 2008.5), (2008.5, 2009), (2009, 2009.5), (2009.5, 2010), (2010, 2010.2),
        (2010.2, 2010.4), (2010.4, 2010.6), (2010.6, 2010.8), (2010.8, 2010.9), (2010.9, 2011.0),
        (2011.0, 2011.0),  # idx 10: high=2011.5 (điểm bắt đầu TL)
        (2011.0, 2010.0), (2010.0, 2009.2), (2009.2, 2008.5), (2008.5, 2008.0), (2008.0, 2007.8),
        (2007.8, 2008.2), (2008.2, 2008.6), (2008.6, 2009.0), (2009.0, 2009.4),
        (2009.4, 2009.7),  # idx 20: high=2010.2
        (2009.7, 2009.0), (2009.0, 2008.2), (2008.2, 2007.5), (2007.5, 2007.2), (2007.2, 2007.0),
        (2007.0, 2006.8),
        (2006.7, 2008.8),  # idx 27: engulfing tăng
    ]
    for i, (o, c) in enumerate(vals):
        bars2.append(candle(start + i * STEP, o, c))
    # idx 28: phá TL (~2009.16) và đóng tận 2012.2 (> điểm đầu TL 2011.5) với biên vừa phải
    bars2.append(candle(start + 28 * STEP, 2008.8, 2012.2, high=2012.3, low=2008.6))
    for k in range(29, 34):
        prev = bars2[-1].close
        bars2.append(candle(start + k * STEP, prev, prev + 0.5))
    assert g.build_plans(bars2, "XAUUSD", "30m", "test", rising_daily(MONDAY)) == []


def test_manual_reversal_stop_applies_from_next_bar_and_only_tightens():
    start = MONDAY * g.DAY + 6 * 3600
    closes = [100.0, 102.0, 104.0, 104.0, 90.0]
    bars = [candle(start + i * STEP, closes[i - 1] if i else 100.0, c) for i, c in enumerate(closes)]
    signal = dict(index=1, sign=1, stop=95.0, target=200.0, end=start + 10 * STEP)
    loose, _ = g.simulate(bars, STEP, signal, {2: {1: 90.0}})
    assert loose["outcome"] == "sl" and loose["stop_moves"] == [] and loose["exit_price"] < 95.01
    moved, at = g.simulate(bars, STEP, signal, {3: {1: 101.0}})
    assert moved["outcome"] == "trail" and moved["exit_price"] == 101.0 and at == 4
    assert moved["stop_moves"] == [{"time": bars[3].time, "price": 101.0, "reason": "reversal"}]


def test_volman_tipping_point_waits_for_confirmed_swing_and_prior_break():
    start = MONDAY * g.DAY + 6 * 3600
    rows = [
        (100, 100, 101, 99), (100, 108, 109, 99), (108, 105, 108, 104),
        (105, 106, 107, 105), (106, 104, 106, 103), (104, 107, 108, 104),
        (107, 111, 112, 106), (111, 102, 111, 102),
    ]
    for sign in (1, -1):
        values = rows if sign == 1 else [(200-o, 200-c, 200-lo, 200-hi) for o, c, hi, lo in rows]
        bars = [Candle(time=start+i*STEP, open=o, close=c, high=hi, low=lo)
                for i, (o, c, hi, lo) in enumerate(values)]
        n = len(bars)
        ctx = dict(
            atr=[1.0]*n, pat_up=[None]*n, pat_dn=[None]*n,
            rev6={1: [()]*n, -1: [()]*n},
            broke_tl={1: set(), -1: set()},
            piv_lo=[None]*n, piv_hi=[None]*n,
        )
        signal = dict(index=0, sign=sign, stop=95 if sign == 1 else 105,
                      target=120 if sign == 1 else 80, end=start+10*STEP,
                      sleeve=g.VOLMAN_SLEEVE)
        early, _ = g.simulate(bars[:2], STEP, signal, stop_ctx={
            key: (value[:2] if isinstance(value, list) else
                  {side: xs[:2] if isinstance(xs, list) else xs for side, xs in value.items()})
            for key, value in ctx.items()
        }, spread=0)
        # Entry 100→108 on an initial 5-point risk is already +1.6R.
        # Profit alone must not trigger a stop move.
        assert early["outcome"] == "open" and early["stop_moves"] == []
        outcome, exit_idx = g.simulate(bars, STEP, signal, stop_ctx=ctx, spread=0)
        assert outcome["outcome"] == "trail" and exit_idx == 7
        assert outcome["stop_moves"] == [{
            "time": bars[6].time,
            "price": 102.88 if sign == 1 else 97.12,
            "reason": "swing hồi xác nhận + phá cực trị cũ",
        }]


def test_volman_stop_does_not_follow_unrelated_trendline_break():
    start = MONDAY * g.DAY + 6 * 3600
    bars = [Candle(time=start+i*STEP, open=o, close=c, high=h, low=l)
            for i, (o, c, h, l) in enumerate([
                (100, 100, 101, 99), (100, 101, 102, 99),
                (101, 103, 104, 100), (103, 103, 104, 100),
            ])]
    n = len(bars)
    ctx = dict(
        atr=[1.0]*n, pat_up=[None]*n, pat_dn=[None]*n,
        rev6={1: [()]*n, -1: [()]*n},
        broke_tl={1: {2}, -1: set()},
        piv_lo=[None, None, 99.0, None], piv_hi=[None]*n,
    )
    signal = dict(index=0, sign=1, stop=95.0, target=120.0,
                  end=start+10*STEP, sleeve=g.VOLMAN_SLEEVE)
    volman, _ = g.simulate(bars, STEP, signal, stop_ctx=ctx, spread=0)
    generic, _ = g.simulate(bars, STEP, {k:v for k,v in signal.items() if k != "sleeve"},
                            stop_ctx=ctx, spread=0)
    assert volman["stop_moves"] == []
    assert generic["stop_moves"] and "trendline" in generic["stop_moves"][0]["reason"]


def test_volman_4h_accepts_daily_market_break_but_rejects_weekend_gap():
    step = g.INTERVALS["4h"]
    times = [MONDAY * g.DAY + (day * 24 + hour) * 3600
             for day in range(4) for hour in (0, 4, 8, 12, 16)]
    bars = [candle(t, 100, 101) for t in times]
    assert g._volman_regular_context(bars, 17, step)
    weekend = bars.copy()
    weekend[18] = weekend[18].model_copy(update={"time": weekend[18].time + 48 * 3600})
    assert not g._volman_regular_context(weekend, 17, step)


def test_p6_structure_stop_moves_without_r_threshold():
    """Dời SL P6 thuần cấu trúc: kích hoạt khi có cụm đảo chiều hoặc gãy TL mà không cần mốc +R."""
    start = MONDAY * g.DAY + 6 * 3600
    # Dựng 25 nến đủ cho build_stop_context: tạo swing low xác nhận ở idx 15, sau đó vào lệnh ở idx 16
    # rồi tạo cụm 2 nến đảo chiều giảm ở idx 19, 20 trong khi giá vẫn đang lỗ nhẹ so với entry.
    bars = []
    p = 2000.0
    for i in range(15):
        bars.append(candle(start + i * STEP, p, p + 0.5, high=p + 1.0, low=p - 0.5))
        p += 0.3
    # idx 15: đáy swing thấp cục bộ rõ (2002.0), sau đó idx 16..18 cao hơn để xác nhận tại idx 18
    bars.append(candle(start + 15 * STEP, 2004.0, 2003.5, high=2004.5, low=2002.0))
    bars.append(candle(start + 16 * STEP, 2003.5, 2006.0, high=2006.5, low=2003.0))  # tín hiệu
    bars.append(candle(start + 17 * STEP, 2006.0, 2006.2, high=2006.6, low=2004.5))  # entry = 2006.0
    bars.append(candle(start + 18 * STEP, 2006.2, 2006.6, high=2007.0, low=2005.0))  # xác nhận swing 2002.0
    # idx 19: nến đỏ nhấn chìm giảm (bearish engulfing), giá đang dưới entry (lỗ nhẹ -> 0 phụ thuộc +R!)
    bars.append(candle(start + 19 * STEP, 2006.7, 2005.5, high=2007.0, low=2005.2))
    # idx 20: sao băng / pinbar đỉnh ngược lệnh -> cụm >= 2 nến đảo chiều trong 5 nến!
    bars.append(candle(start + 20 * STEP, 2005.5, 2005.4, high=2008.2, low=2005.2))
    # idx 21: xuyên xuống dưới swing SL mới (~2001.8) nhưng vẫn trên SL ban đầu (1995.0)
    bars.append(candle(start + 21 * STEP, 2005.4, 2000.5, high=2005.5, low=2000.0))

    ctx = g.build_stop_context(bars, "30m")
    signal = dict(index=16, sign=1, stop=1995.0, target=2040.0, end=start + 30 * STEP)
    outcome, exit_idx = g.simulate(bars, STEP, signal, stop_ctx=ctx)
    assert outcome["stop_moves"], "P6 phải dời SL theo cụm đảo chiều ngay cả khi chưa đạt mốc +R"
    assert outcome["outcome"] == "trail"
    assert exit_idx == 21
    assert outcome["exit_price"] > 1995.0


def test_p6_armed_reversal_moves_sl_when_new_swing_confirms_later():
    """Nếu cụm đảo chiều xuất hiện trước khi swing mới xác nhận, SL vẫn tự kéo ngay khi swing xác nhận."""
    start = MONDAY * g.DAY + 6 * 3600
    bars = []
    # 0..15: tạo một đỉnh swing cũ cao hơn SL (2023.5 ở idx 5), rồi đi xuống vùng 2015
    highs_pre = [2020, 2021, 2021.5, 2022, 2022.5, 2023.5, 2022, 2021, 2020, 2019, 2018.5, 2018, 2017.5, 2017, 2016.5, 2016]
    for i, hi in enumerate(highs_pre):
        bars.append(candle(start + i * STEP, hi - 0.5, hi - 0.8, high=hi, low=hi - 1.0))
    # idx 16: nến tín hiệu SELL, idx 17: vào lệnh SELL @ 2015.0, SL = 2022.0 (< đỉnh cũ 2023.5), TP = 1990.0
    bars.append(candle(start + 16 * STEP, 2015.5, 2015.0, high=2016.0, low=2014.5))
    bars.append(candle(start + 17 * STEP, 2015.0, 2012.0, high=2015.2, low=2011.8))  # entry
    # idx 18..19: tạo cụm đảo chiều tăng (đáy nhíp + marubozu tăng) -> bật armed_reason (nhưng piv_hi vẫn là 2023.5 > SL)
    bars.append(candle(start + 18 * STEP, 2012.0, 2012.8, high=2013.0, low=2011.8))
    bars.append(candle(start + 19 * STEP, 2012.8, 2016.5, high=2016.6, low=2012.8))
    # idx 20: tạo đỉnh hồi cục bộ (high = 2017.0 < SL 2022.0), cần 3 nến phải (21, 22, 23) mới xác nhận!
    bars.append(candle(start + 20 * STEP, 2016.5, 2015.5, high=2017.0, low=2015.2))
    bars.append(candle(start + 21 * STEP, 2015.5, 2014.5, high=2015.6, low=2014.2))
    bars.append(candle(start + 22 * STEP, 2014.5, 2013.8, high=2014.7, low=2013.5))
    bars.append(candle(start + 23 * STEP, 2013.8, 2013.0, high=2014.0, low=2012.8))  # xác nhận swing 2017.0 -> dời SL!
    # idx 24: giật ngược lên 2018.5 -> phải chạm SL đã dời (~2017.2) thay vì giữ tới SL cũ (2022.0)
    bars.append(candle(start + 24 * STEP, 2013.0, 2018.5, high=2019.0, low=2012.9))

    ctx = g.build_stop_context(bars, "30m")
    signal = dict(index=16, sign=-1, stop=2022.0, target=1990.0, end=start + 40 * STEP)
    outcome, exit_idx = g.simulate(bars, STEP, signal, stop_ctx=ctx)
    assert outcome["stop_moves"], "Phải kéo SL xuống dưới swing 2017.0 ngay khi xác nhận tại idx 23"
    assert outcome["stop_moves"][-1]["time"] == bars[23].time
    assert outcome["outcome"] == "trail"
    assert exit_idx == 24
    assert outcome["exit_price"] < 2018.5


def test_c2_continuation_cluster_trails_stop_to_last_two_bars():
    """Cụm mô hình tiếp diễn thuận chiều (nhấn chìm + marubozu cùng hướng) tự kéo SL sát 2 nến cuối."""
    start = MONDAY * g.DAY + 6 * 3600
    bars = [candle(start + i * STEP, 2020.0, 2019.8, high=2020.3, low=2019.5) for i in range(16)]
    # idx 16: tín hiệu SELL, idx 17: entry SELL @ 2019.5, SL = 2024.0, TP = 2000.0
    bars.append(candle(start + 16 * STEP, 2019.8, 2019.5, high=2020.0, low=2019.3))
    bars.append(candle(start + 17 * STEP, 2019.5, 2020.1, high=2020.2, low=2019.4))  # xanh nhẹ trước nhấn chìm
    # idx 18: nhấn chìm giảm (bearish engulfing)
    bars.append(candle(start + 18 * STEP, 2020.2, 2018.8, high=2020.3, low=2018.7))
    # idx 19: nến nghỉ nhẹ
    bars.append(candle(start + 19 * STEP, 2018.8, 2018.5, high=2019.0, low=2018.4))
    # idx 20: marubozu giảm mạnh -> đủ 2 nến tiếp diễn mạnh (idx 18 & 20) -> kéo SL xuống sát đỉnh idx 19..20 (~2019.1)
    bars.append(candle(start + 20 * STEP, 2018.5, 2016.5, high=2018.5, low=2016.5))
    # idx 21: giật ngược lên 2020.0 -> phải thoát lãi ở SL đã dời (~2019.1) thay vì giữ tới SL cũ 2024.0
    bars.append(candle(start + 21 * STEP, 2016.5, 2020.0, high=2020.2, low=2016.4))

    ctx = g.build_stop_context(bars, "30m")
    signal = dict(index=16, sign=-1, stop=2024.0, target=2000.0, end=start + 40 * STEP)
    outcome, exit_idx = g.simulate(bars, STEP, signal, stop_ctx=ctx)
    assert any(m["reason"] == "cụm tiếp diễn thuận chiều" for m in outcome["stop_moves"])
    assert outcome["outcome"] == "trail"
    assert exit_idx == 21
    assert outcome["exit_price"] < 2019.5  # đã khóa lãi dưới entry 2019.5!


def test_doji_base_with_same_direction_patterns_trails_stop_under_dojis():
    """Đang BUY gặp cụm nến Doji/thân nhỏ liên tiếp kèm ≥2 tín hiệu mô hình tăng → kéo SL sát dưới cụm Doji."""
    start = MONDAY * g.DAY + 6 * 3600
    bars = [candle(start + i * STEP, 3704.0, 3704.5, high=3705.2, low=3703.5) for i in range(15)]
    # idx 15: tín hiệu BUY; idx 16: entry BUY @ 3706.9, SL = 3703.0, TP = 3718.0
    bars.append(candle(start + 15 * STEP, 3704.2, 3706.8, high=3706.9, low=3703.5))
    bars.append(candle(start + 16 * STEP, 3706.9, 3709.5, high=3709.8, low=3706.3))  # entry
    bars.append(candle(start + 17 * STEP, 3709.5, 3712.0, high=3712.5, low=3709.4))  # tăng mạnh
    # idx 18..20: đi ngang tạo cụm nến Doji/thân nhỏ quanh đáy phẳng 3709.4 kèm 2 đáy nhíp (tweezer tăng)
    bars.append(candle(start + 18 * STEP, 3710.8, 3709.9, high=3711.1, low=3709.5))  # đỏ nhẹ
    bars.append(candle(start + 19 * STEP, 3709.9, 3710.3, high=3710.7, low=3709.48))  # thân nhỏ + tweezer tăng #1
    bars.append(candle(start + 20 * STEP, 3710.2, 3709.8, high=3710.7, low=3709.40))  # thân nhỏ đỏ
    bars.append(candle(start + 21 * STEP, 3709.8, 3709.95, high=3710.2, low=3709.41))  # Doji + tweezer tăng #2 -> dời SL!
    # idx 22: rơi thủng đáy cụm Doji (3709.40) xuống 3707.5 -> phải chốt lãi trên entry 3706.9!
    bars.append(candle(start + 22 * STEP, 3709.9, 3707.5, high=3710.0, low=3707.4))

    ctx = g.build_stop_context(bars, "30m")
    signal = dict(index=15, sign=1, stop=3703.0, target=3718.0, end=start + 40 * STEP)
    outcome, exit_idx = g.simulate(bars, STEP, signal, stop_ctx=ctx)
    assert any(m["reason"] == "nền doji + tín hiệu thuận chiều" for m in outcome["stop_moves"])
    assert outcome["outcome"] == "trail"
    assert exit_idx == 22
    assert outcome["exit_price"] > 3708.5  # chốt lãi sạch trên entry 3706.9!


def test_no_lookahead_and_no_duplicate_entries():
    bars = random_bars(days=200, seed=11)
    full = g.build_plans(bars, "XAUUSD", "30m", "test")
    assert len(full) >= 3
    keys = [(p["setup"], p["time"], p["direction"]) for p in full if p["status"] != "cancelled"]
    assert len(keys) == len(set(keys))
    for cut in (len(bars) - 600, len(bars) - 200, len(bars) - 10):
        prefix = {p["id"]: p for p in g.build_plans(bars[:cut], "XAUUSD", "30m", "test")}
        last = bars[cut - 1].time
        # Bỏ 1 nến sát mép cắt vì find_signals cần br + 1 < len(bars) để có thể vào ở nến kế
        safe_last = bars[cut - 2].time
        assert {pid for pid in prefix if prefix[pid]["time"] <= safe_last} == {
            p["id"] for p in full if p["time"] <= safe_last
        }
        for plan in full:
            outcome = plan["reference_outcome"]
            if outcome["exit_time"] is not None and outcome["exit_time"] < safe_last:
                assert prefix[plan["id"]]["reference_outcome"] == outcome


def test_ema_pullback_entry_triggers_with_ema_factors():
    """Hồi EMA-1D (EMA48 trên 30m) + D1 3/3 + mô hình nến mạnh bật dứt khoát → vào lệnh ema-pb."""
    start = MONDAY * g.DAY + 6 * 3600
    bars = []
    # 0..55: xu hướng tăng nhẹ nhàng để EMA48 dốc lên và giá nằm trên EMA48 (~2-3 ATR)
    p = 2000.0
    for i in range(56):
        step_up = 0.55 if i % 2 == 0 else -0.15
        o, c = p, p + step_up
        bars.append(candle(start + i * STEP, o, c, high=max(o, c) + 0.5, low=min(o, c) - 0.5))
        p = c
    # 56..63: kéo hồi nhẹ nhàng (nến nhỏ xen kẽ, không xả mạnh tạo cụm bán) về sát EMA48
    ema_ref = g._ema_series([b.close for b in bars], 48)[-1]
    for k in range(8):
        idx = 56 + k
        target_c = p - (p - (ema_ref + 0.35)) * (k + 1) / 8
        o = bars[-1].close
        c = target_c if k % 2 == 0 else o + 0.1
        bars.append(candle(start + idx * STEP, o, c, high=max(o, c) + 0.45, low=min(o, c) - 0.45))
    # 64: chạm nhẹ sát EMA48 với râu dưới rồi rút lên nhẹ
    ema_64 = g._ema_series([b.close for b in bars], 48)[-1]
    bars.append(candle(start + 64 * STEP, ema_64 + 0.25, ema_64 + 0.05, high=ema_64 + 0.4, low=ema_64 - 0.15))
    # 65: nến bật Marubozu + Nhấn chìm tăng mạnh ngay trên EMA48 (không FOMO, đóng sát đỉnh)
    ema_65 = g._ema_series([b.close for b in bars], 48)[-1]
    bars.append(candle(start + 65 * STEP, ema_65 + 0.0, ema_65 + 2.2, high=ema_65 + 2.22, low=ema_65 - 0.05))
    # Các nến sau để vào lệnh tại open idx 66
    for k in range(66, 73):
        prev = bars[-1].close
        bars.append(candle(start + k * STEP, prev, prev + 1.0))

    plans = g.build_plans(bars, "XAUUSD", "30m", "test", rising_daily(MONDAY))
    ema_plans = [pl for pl in plans if pl["setup"] == g.EMA_PB_SLEEVE.label]
    assert ema_plans, f"Kỳ vọng có lệnh Hồi EMA 1D, thực tế: {[pl['setup'] for pl in plans]}"
    pl = ema_plans[0]
    assert pl["direction"] == "BUY"
    assert pl["entry_factors"]["kind"] == "ema_pb"
    assert pl["entry_factors"]["ema"]["period"] == 48
    assert len(pl["entry_factors"]["ema"]["points"]) >= 10
    sig_bar = next(b for b in bars if b.time == pl["time"])
    assert pl["stop"] < sig_bar.low


def test_entry_sleeves_independent_and_causal():
    """5 nguồn entry chạy độc lập:
    khi cùng setup đang có lệnh mở vẫn cho mở thêm nếu cách ≥3 nến cùng chiều,
    chặn trùng <3 nến trên cùng 1 nhịp, và 100% nhân quả."""
    bars = random_bars(days=260, seed=11)
    plans = g.build_plans(bars, "XAUUSD", "30m", "test")
    assert len(plans) >= 8
    setups = {p["setup"] for p in plans}
    assert len(setups) >= 2, f"Kỳ vọng có nhiều hơn 1 nguồn entry hoạt động, thực tế: {setups}"

    # Khi đang có lệnh mở cùng nguồn + cùng chiều, các entry cách nhau tối thiểu 3 nến (90m trên 30m)
    min_gap_sec = g.SAME_SETUP_COOLDOWN_BARS * STEP
    prev_open_end: dict[tuple[str, str], int] = {}
    prev_sig_time: dict[tuple[str, str], int] = {}
    overlap_count = 0
    for p in plans:
        sleeve_key = p["id"].split(":")[5]
        key = (sleeve_key, p["direction"])
        out = p["reference_outcome"]
        if out["entry_time"] is not None:
            if out["entry_time"] < prev_open_end.get(key, -1):
                overlap_count += 1
                assert p["time"] - prev_sig_time[key] >= min_gap_sec
            prev_sig_time[key] = p["time"]
            end_ts = out["exit_time"] if out["exit_time"] is not None else 10**18
            prev_open_end[key] = max(prev_open_end.get(key, -1), end_ts)
        ef = p["entry_factors"]
        assert ef and ef["kind"] in ("tl_break", "ema_pb", "sr_retest", "candle_qualified", "volman_crown")
        if ef["kind"] == "tl_break":
            assert ef["trendline"]["touch_count"] >= 2
        elif ef["kind"] == "ema_pb":
            assert ef["ema"]["period"] == 48 and len(ef["ema"]["points"]) >= 2
        elif ef["kind"] == "sr_retest":
            assert ef["sr_retest"]["touches"] >= 3 and ef["sr_retest"]["wait_bars"] >= 2
            assert ef["cluster"]["with_count"] >= 2
        elif ef["kind"] == "candle_qualified":
            assert ef["candle_pattern"]["passed"] >= ef["candle_pattern"]["total"] - 1 > 0
            assert ef["candle_pattern"].get("skipped") in (None, "session", "confirm")
            if ef["candle_pattern"].get("skipped") == "confirm":
                assert ef["d1_vote"] * (1 if p["direction"] == "BUY" else -1) > 0
        elif ef["kind"] == "volman_crown":
            assert ef["volman"]["pattern"] in ("BB", "PS", "SB", "PB")
            assert ef["volman"]["ema20_value"] > 0
            assert ef["volman"]["box_high"] >= ef["volman"]["box_low"]
    assert overlap_count >= 1, "Kỳ vọng có lệnh cùng setup mở gối đầu khi có tín hiệu mới tốt"

    # Đảm bảo toàn bộ lệnh Phá TL khi chạy riêng đều có mặt khi ghép 4 nguồn
    ctx = g.build_stop_context(bars, "30m")
    tl_only_sigs = [
        s for s in g.find_signals(bars, STEP, timeframe="30m", ctx=ctx)
        if s["sleeve"].key == g.CONFLUENCE_SLEEVE.key
    ]
    prod_tl_times = {p["time"] for p in plans if p["setup"] == g.CONFLUENCE_SLEEVE.label}
    assert all(bars[s["index"]].time in prod_tl_times for s in tl_only_sigs)


def test_engine_report_and_unsupported_inputs():
    bars = random_bars(days=200, seed=11)
    result = analyze(bars, "XAUUSD", "30m", "test", True, "gold-breakout")
    assert result["version"] == g.VERSION and result["plans"]
    report = g.report(result["plans"])
    closed = [t for t in report["trades"] if t["outcome"] in g.CLOSED]
    assert report["metrics"]["trades"] == len(closed)
    assert report["equity"][-1]["r"] == round(sum(t["r"] for t in closed), 4)
    assert analyze(bars, "BTCUSDT", "30m", "test", True, "gold-breakout")["plans"]
    assert not analyze(bars, "UNKNOWN", "30m", "test", True, "gold-breakout")["plans"]
    daily_bars = [
        candle(MONDAY * g.DAY + i * g.DAY, 2000.0 + i * 2.0, 2001.5 + i * 2.0, high=2002.5 + i * 2.0, low=1999.0 + i * 2.0)
        for i in range(120)
    ]
    res_1d = analyze(daily_bars, "XAUUSD", "1d", "test", True, "gold-breakout")
    assert res_1d["version"] == g.VERSION
    assert "không phát lệnh" not in res_1d["summary"].get("alternative", "")


def test_apply_live_bar_transitions_and_floating_r():
    """Nến live (closed=False) phải cập nhật tức thời SL/TP, mở lệnh chờ ở open, và tính R tạm tính."""
    live_bar = Candle(time=MONDAY * g.DAY + 10 * STEP, open=2000.0, high=2002.0, low=1998.0, close=2001.5, closed=False)

    # 1. Lệnh SHORT đang mở và râu nến live quét vượt SL -> đóng SL tức thì
    sig_short = {"index": 5, "sign": -1, "stop": 2001.0, "target": 1995.0, "end": live_bar.time + STEP * 10}
    open_short = {"outcome": "open", "r": 0.0, "entry_time": live_bar.time - STEP, "exit_time": None, "entry_price": 2000.0, "stop_moves": []}
    hit_sl = g._apply_live_bar(open_short, sig_short, live_bar, closed_len=10, spread=0.0)
    assert hit_sl["outcome"] == "sl"
    assert hit_sl["exit_time"] == live_bar.time
    assert hit_sl["exit_price"] == 2001.0
    assert hit_sl["r"] == -1.0

    # 2. Lệnh đã dời SL mà bị chạm trên nến live -> trả về outcome='trail'
    trailed_short = {**open_short, "stop_moves": [{"time": live_bar.time - STEP, "price": 2000.5}]}
    hit_trail = g._apply_live_bar(trailed_short, sig_short, live_bar, closed_len=10, spread=0.0)
    assert hit_trail["outcome"] == "trail"
    assert hit_trail["exit_price"] == 2000.5
    assert hit_trail["r"] == -0.5

    # 3. Lệnh BUY đang mở chưa chạm SL/TP -> giữ outcome='open' và cập nhật R tạm tính theo live_bar.close
    sig_buy = {"index": 5, "sign": 1, "stop": 1997.0, "target": 2006.0, "end": live_bar.time + STEP * 10}
    open_buy = {"outcome": "open", "r": 0.0, "entry_time": live_bar.time - STEP, "exit_time": None, "entry_price": 2000.0, "stop_moves": []}
    running = g._apply_live_bar(open_buy, sig_buy, live_bar, closed_len=10, spread=0.0)
    assert running["outcome"] == "open"
    assert running["exit_time"] is None
    assert running["r"] == 0.5  # (2001.5 - 2000.0) / (2000.0 - 1997.0) = +0.5R

    # 4. Lệnh vừa xác nhận ở nến đóng cuối (unfilled) -> vào tại live_bar.open và chốt TP1 nếu live_bar chạm TP1
    unfilled_buy = {"outcome": "unfilled", "r": 0.0, "entry_time": None, "exit_time": None, "entry_price": None, "stop_moves": []}
    opened_unfilled = g._apply_live_bar(unfilled_buy, {**sig_buy, "index": 9}, live_bar, closed_len=10, spread=0.0)
    assert opened_unfilled["outcome"] == "open"
    assert opened_unfilled["entry_time"] == live_bar.time
    assert opened_unfilled["entry_price"] == 2000.0

    # 5. Qua analyze(..., strategy='gold-breakout'), nến unclosed cập nhật lệnh mở (floating R & SL) nhưng không tự sinh signal mới
    bars = random_bars(days=200, seed=11)
    base_res = analyze(bars, "XAUUSD", "30m", "test", True, "gold-breakout")
    sample = next(
        p for p in reversed(base_res["plans"])
        if p["reference_outcome"]["entry_time"] and p["reference_outcome"]["exit_time"]
        and p["reference_outcome"]["exit_time"] > p["reference_outcome"]["entry_time"]
    )
    entry_t = sample["reference_outcome"]["entry_time"]
    prefix = [b for b in bars if b.time <= entry_t]
    prefix_res = analyze(prefix, "XAUUSD", "30m", "test", False, "gold-breakout")
    tracking = next(p for p in prefix_res["plans"] if p["id"] == sample["id"])
    assert tracking["status"] == "tracking"

    mid_price = (tracking["entry"] + tracking["stop"]) / 2
    live_float = Candle(
        time=entry_t + STEP,
        open=prefix[-1].close,
        high=max(prefix[-1].close, mid_price),
        low=min(prefix[-1].close, mid_price),
        close=mid_price,
        closed=False,
    )
    float_res = analyze(prefix + [live_float], "XAUUSD", "30m", "test", False, "gold-breakout")
    still_open = next(p for p in float_res["plans"] if p["id"] == sample["id"])
    assert still_open["status"] == "tracking"
    assert still_open["reference_outcome"]["exit_time"] is None
    assert still_open["reference_outcome"]["r"] < 0
    assert all(p["time"] < live_float.time for p in float_res["plans"])

    spike_price = tracking["stop"] - 1.0 if tracking["direction"] == "BUY" else tracking["stop"] + 1.0
    live = Candle(
        time=entry_t + STEP,
        open=prefix[-1].close,
        high=max(prefix[-1].close, spike_price),
        low=min(prefix[-1].close, spike_price),
        close=spike_price,
        closed=False,
    )
    live_res = analyze(prefix + [live], "XAUUSD", "30m", "test", False, "gold-breakout")
    updated = next(p for p in live_res["plans"] if p["id"] == sample["id"])
    assert updated["status"] in ("invalidated", "trailing_stop")
    assert updated["reference_outcome"]["exit_time"] == live.time
    assert all(p["time"] < live.time for p in live_res["plans"])


def test_bob_volman_unified_timeframe_rules_and_adaptive_rr():
    """Bob Volman uses the same setup suite on each timeframe; symbol category still sets TP."""
    bars = random_bars(days=260, seed=11)
    gold_plans = g.build_plans(bars, "XAUUSD", "30m", "test")
    volman_gold = [p for p in gold_plans if p["entry_factors"]["kind"] == "volman_crown"]
    assert volman_gold, "Kỳ vọng phát hiện tín hiệu Bob Volman Crown-3 trên chuỗi 260 ngày"
    first_idx = next(i for i, bar in enumerate(bars) if bar.time == volman_gold[0]["time"])
    assert g._volman_regular_context(bars, first_idx, STEP)
    irregular = bars.copy()
    irregular[first_idx + 1] = irregular[first_idx + 1].model_copy(
        update={"time": irregular[first_idx + 1].time - 60}
    )
    assert not g._volman_regular_context(irregular, first_idx, STEP)
    prefix = bars[:first_idx + 1]
    live = bars[first_idx + 1].model_copy(update={"closed": False})
    prior_ids = {p["id"] for p in g.build_plans(prefix, "XAUUSD", "30m", "test")}
    live_plans = g.build_plans(prefix, "XAUUSD", "30m", "test", live_bar=live)
    assert volman_gold[0]["id"] not in prior_ids
    current = next(p for p in live_plans if p["id"] == volman_gold[0]["id"])
    assert current["entry"] == live.open
    assert current["time"] == prefix[-1].time
    for p in volman_gold:
        assert p["setup"].startswith("Volman · ")
        assert p["entry_factors"]["volman"]["target_rr"] == 3.0
        assert p["entry_factors"]["volman"]["entry_gap_atr"] <= 0.5
        assert p["entry_factors"]["volman"]["entry_from_barrier_atr"] > 0
        assert p["entry_factors"]["volman"]["entry_risk_atr"] > 0

    near = next(p for p in volman_gold if p["entry_factors"]["volman"]["entry_from_barrier_atr"] < 0.4)
    near_i = next(i for i, bar in enumerate(bars) if bar.time == near["time"])
    near_sign = 1 if near["direction"] == "BUY" else -1
    barrier = near["entry_factors"]["volman"]["barrier"]
    retest_open = bars.copy()
    next_bar = retest_open[near_i + 1]
    inside_price = barrier - near_sign * 0.05
    retest_open[near_i + 1] = next_bar.model_copy(
        update={"open": inside_price, "low": min(next_bar.low, inside_price),
                "high": max(next_bar.high, inside_price)}
    )
    changed = g.find_signals(retest_open, STEP, g.daily_rows(bars), timeframe="30m", symbol="XAUUSD")
    retest_signal = next(s for s in changed if s["index"] == near_i and s["sleeve"].key == g.VOLMAN_SLEEVE.key)
    assert retest_signal["entry_factors"]["volman"]["entry_from_barrier_atr"] < 0

    fx_plans = g.build_plans(bars, "EURUSD", "30m", "test")
    volman_fx = [p for p in fx_plans if p["entry_factors"]["kind"] == "volman_crown"]
    assert volman_fx
    for p in volman_fx:
        assert p["entry_factors"]["volman"]["target_rr"] == 1.8

    # Nhánh Volman được xét trên 1m; spread/ATR có thể loại tín hiệu.
    bars_1m = [
        candle(MONDAY * g.DAY + k * 60, 2000.0 + k * 0.05, 2000.04 + k * 0.05, high=2000.5 + k * 0.05, low=1999.7 + k * 0.05)
        for k in range(300)
    ]
    d1_rows = rising_daily(MONDAY)
    plans_1m = g.build_plans(bars_1m, "XAUUSD", "1m", "test", daily=d1_rows)
    assert all(p["entry_factors"]["kind"] != "volman_crown" for p in plans_1m)
    diagnostics = {}
    g.find_signals(bars_1m, 60, d1_rows, timeframe="1m", symbol="XAUUSD",
                   volman_diagnostics=diagnostics)
    assert diagnostics["bars"] > 0 and diagnostics["spread"] > 0


def _second_break_bars(gap: int, *, sign: int = 1):
    """A first break, a lower candle that invalidates it, then a second break."""
    signal_i = 23
    first_i = signal_i - gap
    start = MONDAY * g.DAY
    bars = [
        candle(start + k * STEP, 101.0, 101.2, high=101.5, low=100.8)
        for k in range(signal_i + 1)
    ]
    bars[first_i - 1] = candle(bars[first_i - 1].time, 101.2, 101.0, high=101.7, low=100.2)
    bars[first_i] = candle(bars[first_i].time, 101.0, 101.9, high=102.4, low=101.0)
    bars[first_i + 1] = candle(bars[first_i + 1].time, 101.9, 101.0, high=101.9, low=100.3)
    for k in range(first_i + 2, signal_i):
        bars[k] = candle(bars[k].time, 101.0, 101.1, high=101.7, low=100.4)
    bars[signal_i] = candle(bars[signal_i].time, 101.0, 102.1, high=102.2, low=100.9)
    if sign == -1:
        bars = [b.model_copy(update={
            "open": 200 - b.open, "close": 200 - b.close,
            "high": 200 - b.low, "low": 200 - b.high,
        }) for b in bars]
    return bars, signal_i, first_i


def test_volman_second_break_requires_first_break_then_failure_within_six_bars():
    for gap in (2, 6):
        for sign in (1, -1):
            bars, i, first = _second_break_bars(gap, sign=sign)
            result = g._volman_second_break_geometry(bars, [100.0] * len(bars), i, sign, 2.0, gap)
            assert result is not None
            stop, geometry = result
            assert (stop - bars[i].close) * sign < 0
            assert geometry["first_break_at"] == bars[first].time
            assert geometry["failure_at"] == bars[first + 1].time
            assert geometry["second_break_at"] == bars[i].time
            assert geometry["gap_bars"] == gap
            assert geometry["barrier"] == (bars[i - 1].high if sign == 1 else bars[i - 1].low)

            no_failure = bars.copy()
            no_failure[first + 1] = no_failure[first + 1].model_copy(update={
                "close": 101.8 if sign == 1 else 98.2,
                "high": max(no_failure[first + 1].high, 101.8) if sign == 1 else no_failure[first + 1].high,
                "low": min(no_failure[first + 1].low, 98.2) if sign == -1 else no_failure[first + 1].low,
            })
            assert g._volman_second_break_geometry(no_failure, [100.0] * len(bars), i, sign, 2.0, gap) is None

    bars, i, _ = _second_break_bars(7)
    assert g._volman_second_break_geometry(bars, [100.0] * len(bars), i, 1, 2.0, 7) is None


def test_volman_pattern_break_pullback_label_is_a_project_variant():
    assert "PBP" in g.VOLMAN_LABELS["PB"]
    assert "biến thể" in g.VOLMAN_LABELS["PB"]
