from app.analysis.gold_breakout import analyze_gold_breakout
from app.analysis.smc_forecast import build_smc_forecasts
from app.models import Candle


def _bar(t: int, o: float, h: float, l: float, c: float) -> Candle:
    return Candle(time=t, open=o, high=h, low=l, close=c, closed=True)


def test_bearish_smc_forecast_detects_s_zone_fvg_ote_and_path():
    # Tích lũy đi ngang quanh 3685-3694, tạo đáy 3684, bật đỉnh 3695 rồi xả mạnh xuống 3676 để lại FVG, hồi nhẹ về 3684
    bars = []
    t0 = 1_765_000_000
    base = [
        (3686, 3690, 3685, 3688),
        (3688, 3691, 3686, 3687),
        (3687, 3689, 3684, 3686),  # đáy swing 3684
        (3686, 3690, 3685, 3689),
        (3689, 3692, 3688, 3691),
        (3691, 3695, 3690, 3694),  # nến tăng trước khi xả (Supply origin)
        (3694, 3695, 3688, 3689),
        (3689, 3690, 3682, 3683),  # tạo khoảng trống FVG dưới 3688
        (3683, 3685, 3678, 3679),
        (3679, 3681, 3676, 3677),  # đáy xung lực 3676
        (3677, 3683, 3676, 3682),  # nhịp hồi nhẹ
        (3682, 3685, 3681, 3684),
        (3684, 3685, 3682, 3683.5),
    ]
    # Đệm thêm 16 nến ổn định đầu chuỗi cho đủ cửa sổ ATR >= 25 nến
    prefix = [(3686, 3689, 3685, 3687) for _ in range(16)]
    for k, (o, h, l, c) in enumerate(prefix + base):
        bars.append(_bar(t0 + k * 900, o, h, l, c))

    res = build_smc_forecasts(bars, "XAUUSD", "15m")
    assert len(res) == 1
    f = res[0]
    assert f["direction"] == "SHORT"
    assert f["zone_label"].startswith("S ZONE")
    assert f["stop"] > f["entry"] > 3683.5 > f["tp1"] > f["tp2"]
    assert f["fvg"] is not None
    assert f["ote"]["low"] < f["ote"]["high"]
    assert [p["price"] for p in f["path"]][:3] == [3683.5, f["entry"], f["tp1"]]
    assert any("BOS" in item for item in f["confluence"])

    # Nếu giá đã chạm lại vùng Supply từ trước rồi mới vòng xuống thì không tái sử dụng vùng Supply cũ (S ZONE)
    retested = list(bars)
    retested.append(_bar(t0 + len(retested) * 900, 3683.5, 3692.5, 3683, 3685))
    retested.append(_bar(t0 + len(retested) * 900, 3685, 3686, 3682, 3683))
    assert all(not item["zone_label"].startswith("S ZONE") for item in build_smc_forecasts(retested, "XAUUSD", "15m"))


def test_bullish_smc_forecast_detects_d_zone_and_targets():
    t0 = 1_765_000_000
    prefix = [(3670, 3673, 3668, 3671) for _ in range(16)]
    seq = [
        (3671, 3675, 3670, 3674),
        (3674, 3676, 3671, 3672),
        (3672, 3674, 3665, 3666),  # nến giảm tạo Demand Zone (đáy 3665)
        (3666, 3673, 3666, 3672),
        (3672, 3682, 3671, 3681),  # đẩy mạnh tạo FVG
        (3681, 3689, 3680, 3688),
        (3688, 3692, 3686, 3690),  # đỉnh 3692
        (3690, 3691, 3684, 3685),
        (3685, 3686, 3682, 3683),
    ]
    bars = [_bar(t0 + k * 900, o, h, l, c) for k, (o, h, l, c) in enumerate(prefix + seq)]

    res = build_smc_forecasts(bars, "XAUUSD", "15m")
    assert len(res) == 1
    f = res[0]
    assert f["direction"] == "BUY"
    assert f["zone_label"].startswith("D ZONE")
    assert f["stop"] < f["entry"] < f["tp1"] < f["tp2"]
    assert f["fvg"] is not None
    assert len(f["path"]) >= 4


def test_rising_channel_forecast_follows_channel_not_breakdown():
    # Kênh tăng liên tục: đỉnh sau cao hơn đỉnh trước, đáy sau cao hơn đáy trước, giá nằm trên EMA21
    t0 = 1_765_000_000
    bars = []
    # Tạo chuỗi sóng tăng có đỉnh/đáy rõ ràng cho pivots(k=6) của trendlines.shape
    wave = [
        0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 10.5, 9.0, 7.5, 6.0, 5.0,
        6.5, 8.5, 11.0, 13.5, 16.0, 18.0, 16.0, 14.0, 12.0, 10.5, 12.0, 14.5,
        17.0, 19.5, 22.0, 24.0, 21.5, 19.0, 17.5, 16.5, 18.0, 20.5, 23.0, 25.0, 23.5, 22.5,
    ]
    for k, dv in enumerate(wave):
        o = 3660.0 + dv
        prev_dv = wave[k - 1] if k > 0 else dv
        bull = dv >= prev_dv
        c = o + (1.4 if bull else -1.1)
        h = max(o, c) + 0.8
        l = min(o, c) - 0.8
        bars.append(_bar(t0 + k * 900, o, h, l, c))

    res = build_smc_forecasts(bars, "XAUUSD", "15m")
    assert len(res) == 1
    f = res[0]
    assert f["direction"] == "BUY"
    assert "Kênh tăng" in f["confluence"] or "Tam giác tăng" in f["confluence"]
    assert f["stop"] < f["entry"] < f["tp1"] < f["tp2"]
    assert f["tp1"] > bars[-1].close


def test_gold_breakout_includes_forecasts_without_changing_plans():
    t0 = 1_765_000_000
    bars = [
        _bar(t0 + k * 900, 3680 + (k % 3), 3684 + (k % 3), 3678 + (k % 3), 3681 + (k % 3))
        for k in range(30)
    ]
    out = analyze_gold_breakout(bars, "XAUUSD", "15m", "deriv", False)
    assert "forecasts" in out
    assert isinstance(out["forecasts"], list)


def test_daily_trend_blocks_counter_trend_and_clamps_live_targets():
    t0 = 1_765_000_000
    # Chuỗi nến 15m tạo kênh tăng trong ngày cuối
    day0 = (t0 // 86400 + 25) * 86400
    wave = [
        0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 10.5, 9.0, 7.5, 6.0, 5.0,
        6.5, 8.5, 11.0, 13.5, 16.0, 18.0, 16.0, 14.0, 12.0, 10.5, 12.0, 14.5,
        17.0, 19.5, 22.0, 24.0, 21.5, 19.0, 17.5, 16.5, 18.0, 20.5, 23.0, 25.0, 23.5, 22.5,
    ]
    bars = []
    for k, dv in enumerate(wave):
        o = 3660.0 + dv
        prev_dv = wave[k - 1] if k > 0 else dv
        bull = dv >= prev_dv
        c = o + (1.4 if bull else -1.1)
        bars.append(_bar(day0 + k * 900, o, max(o, c) + 0.8, min(o, c) - 0.8, c))

    # D1 giảm rõ (EMA5 <= EMA10 và đóng giảm) -> chặn dự báo BUY ngược ngày
    bearish_daily = [
        _bar(day0 - (15 - j) * 86400, 3800 - j * 10, 3805 - j * 10, 3785 - j * 10, 3790 - j * 10)
        for j in range(15)
    ]
    assert build_smc_forecasts(bars, "XAUUSD", "15m", daily=bearish_daily) == []

    # D1 tăng rõ -> cho phép dự báo BUY và giới hạn TP1/SL hợp lý
    bullish_daily = [
        _bar(day0 - (15 - j) * 86400, 3550 + j * 10, 3565 + j * 10, 3545 + j * 10, 3560 + j * 10)
        for j in range(15)
    ]
    res = build_smc_forecasts(bars, "XAUUSD", "15m", daily=bullish_daily)
    assert len(res) == 1
    f = res[0]
    assert f["direction"] == "BUY"
    assert 1.55 <= f["rr_tp1"] <= 2.0
    assert 2.5 <= f["rr_tp2"] <= 3.25
