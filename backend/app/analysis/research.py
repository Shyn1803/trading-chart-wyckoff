"""Chronological holdout and expanding-window walk-forward evaluation."""

from app.analysis.backtest import run_backtest
from app.models import Candle


def evaluate(
    plans: list[dict], bars: list[Candle], fee: float, slippage: float, min_score: int,
    *, tune_score: bool = True,
) -> dict:
    full = run_backtest(plans, bars, fee, slippage, min_score)
    if len(bars) < 100:
        return {**full, "holdout": None, "walk_forward": [], "sensitivity": []}
    split = int(len(bars) * 0.7)
    boundary = bars[split].time
    training = run_backtest(
        [p for p in plans if p["confirmed_at"] < boundary],
        bars[:split],
        fee,
        slippage,
        min_score,
    )
    testing = run_backtest(
        [p for p in plans if p["confirmed_at"] >= boundary],
        bars[split:],
        fee,
        slippage,
        min_score,
    )
    folds = []
    thresholds = (50, 60, 70, 80) if tune_score else ()
    for fraction in (0.4, 0.6, 0.8):
        cutoff = int(len(bars) * fraction)
        end = min(len(bars), cutoff + int(len(bars) * 0.2))
        start_time = bars[cutoff].time
        end_time = bars[end - 1].time
        train_plans = [p for p in plans if p["confirmed_at"] < start_time]
        choices = []
        for threshold in thresholds:
            metrics = run_backtest(
                train_plans, bars[:cutoff], fee, slippage, threshold
            )["metrics"]
            if metrics["trades"] >= 3:
                choices.append(
                    (
                        metrics["net_r"] - 0.5 * metrics["max_drawdown_r"],
                        threshold,
                        metrics["trades"],
                    )
                )
        choice = max(choices, key=lambda c: (c[0], c[1])) if choices else None
        threshold = choice[1] if choice else min_score
        test_plans = [p for p in plans if start_time <= p["confirmed_at"] <= end_time]
        metrics = run_backtest(test_plans, bars[cutoff:end], fee, slippage, threshold)[
            "metrics"
        ]
        folds.append(
            {
                "from": start_time,
                "to": end_time,
                "training_bars": cutoff,
                "test_bars": end - cutoff,
                "selected_score": threshold,
                "sufficient_training": choice is not None,
                "metrics": metrics,
            }
        )
    sensitivity = []
    for threshold in thresholds:
        metrics = run_backtest(plans, bars, fee, slippage, threshold)["metrics"]
        sensitivity.append({"min_score": threshold, "metrics": metrics})
    return {
        **full,
        "holdout": {
            "split_time": boundary,
            "training_bars": split,
            "test_bars": len(bars) - split,
            "training": training["metrics"],
            "testing": testing["metrics"],
        },
        "walk_forward": folds,
        "sensitivity": sensitivity,
        "research_note": (
            "Holdout 70/30 theo thời gian, cùng ngưỡng điểm do người dùng chọn. Walk-forward chọn ngưỡng 50/60/70/80 trên tập train bằng Net R − 0.5 × drawdown (cần ít nhất 3 lệnh), rồi đánh giá đoạn tương lai; mỗi fold bắt đầu không có vị thế. Mẫu ít không đủ kết luận lợi thế."
            if tune_score else
            "Holdout 70/30 và các cửa sổ walk-forward dùng cùng bộ quy tắc Gold đã chốt. Mỗi cửa sổ bắt đầu khi chưa có vị thế."
        ),
    }
