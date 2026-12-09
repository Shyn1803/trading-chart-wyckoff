"""Render transparent complete comparison, including failed frames and no-trade accounts."""
import json
from scripts.evaluate_v2 import ROOT


def main():
    folder=ROOT/"docs/verification"
    r=json.loads((folder/"v2-comparison.json").read_text())
    early=json.loads((folder/"v2-earlier-comparison.json").read_text())
    diagnosis=json.loads((folder/"v2-diagnosis.json").read_text())
    lines=["# V2 retest: implementation and measured limits", "",
           "V2 is shipped as a selectable preview, not promoted as profitable or optimal. V1 remains available to reproduce old reports. Neither strategy is validated for real-money use. No automatic orders.", "",
           "## Why V1 lost", "",
           "The15m Test BUY group lost before costs, so fees alone cannot explain the problem. Test SHORT had positive gross R but a large cost/risk burden erased it. Direction, stop geometry and realistic execution must improve together.", "",
           "|15m V1 group|Closed|Gross R|Net R (5+2bps/side)|", "|---|---:|---:|---:|"]
    for name,x in diagnosis["15m"].items():
        lines.append(f"|{name}|{x['n']}|{x['gross_r']:+.2f}|{x['net_r']:+.2f}|")
    lines += ["", "## Changed rules", "",
              "Only confirmed linked Test/LPS/LPSY retests. EMA20/50 direction and5bar EMA50 slope must agree. SL uses retest/parent invalidation plus0.2ATR; TP uses the known range boundary or range-width measured move. No arbitrary target chosen to manufacture a desired R ratio.", "",
              "Require score>=60, netR:R>=1.5 at modeled7bps/side, roundtrip cost<=25% of price risk, SL<=5ATR. Entry is next available closed candle's open with the same gap checks. Expiry3bars. Fixed SL/TP plus the existing optional structural exit; no partial fills or trailing changes. Simultaneous SL/TP stays SL-first/ambiguous. Rules were frozen before evaluation; no subsequent parameter tuning.", "",
              "Actual open drives R, fees, quantity, margin and chart Entry. Planned Entry/netRR are kept separately. Missing Gold volume remains missing, never fabricated. Chart/history/replay/backtest share the selected strategy; V2 IDs cannot inherit V1 outcomes.", "",
              "## May1–Dec9 exploratory results", "",
              "Same frozen Deriv candles as the prior account study; exact coverage/capture SHA values are in v2-comparison.json.15m/30m/1h/4h use200prior complete bars. Native daily has only99prior candles, explicitly an exception. This period was already observed before design, so this is exploratory, not a fresh holdout.", "",
              "Risk-normalized one-slot reference simulation below ignores minimum lot. Closed trades only contribute to netR; nonclosed/cancelled outcomes are retained in JSON and ledgers. Different timeframes overlap and their R totals must not be added into a portfolio.", "",
              "|Frame|Variant|Closed|Net R|Stress R (10+5bps/side)|Expectancy R|Max DD R|", "|---|---|---:|---:|---:|---:|---:|"]
    for tf,variants in r["results"].items():
        for name,x in variants.items():
            b=x["base"]
            lines.append(f"|{tf}|{name}|{b['trades']}|{b['net_r']:+.2f}|{x['stress']['net_r']:+.2f}|{b['expectancy']:+.3f}|{b['max_drawdown_r']:.2f}|")
    lines += ["", "15m V2 structure improves from −127.13R/245closed to +2.89R/11closed, stress +0.21R. This is a large reduction in exposure, not evidence of robust profitability.30m/1h remain negative;4h/daily become worse than V1. Filtering lowers total loss without universally improving expectancy.", "",
              "## $1,000 account reality", "",
              "Min0.01lot=1oz, lot step1oz, leverage100 and margin cap30%, the same5bps fee+2bps slippage per side, no swaps in this base scenario. Broker-specific real spreads/financing still need calibration. These are declared research assumptions, not an assertion about a particular live broker.", "",
              "|Frame|Variant|1% equity / closed|2% equity / closed|", "|---|---|---:|---:|"]
    for tf,variants in r["results"].items():
        for name in ("legacy","v2_structure"):
            a,b=variants[name]["account1pct"],variants[name]["account2pct"]
            lines.append(f"|{tf}|{name}|${a['liquidation_equity']:.2f} / {a['closed_trades']}|${b['liquidation_equity']:.2f} / {b['closed_trades']}|")
    lines += ["", "V2 makes zero account trades at both1% and2%: every eligible plan fails the minimum-lot risk budget. $1,000 unchanged means no orders, not investment profit or a successful strategy. Do not convert +2.89R into a dollar return for this account. A broker with fractional ounce sizing would be a different scenario requiring its own declared contract and costs; no risk increase or invented micro-lot was used here.", "",
              "## Separate earlier historical panel", "",
              "5,108raw15m bars captured from Deriv; partial unaligned edges discarded, source gaps retained, only complete aggregates used.200prior bars for15m/30m/1h.4h/daily excluded for insufficient context. SHA/capture pages in v2-earlier-manifest.json. Frozen UTC splits: development Jan1–25, validation Jan25–Feb10, final Feb10–Mar1 2026. Each window admits only plans confirmed inside it, stops observation at window end and does not carry earlier positions. Open outcomes are not booked as wins/losses. Earlier data were newly evaluated after rule freeze, but still historical, not prospective.", "",
              "|Frame|Split|Variant|Closed|Net R|Stress R|", "|---|---|---|---:|---:|---:|"]
    for tf,splits in early["results"].items():
        for split,variants in splits.items():
            for name,x in variants.items():
                lines.append(f"|{tf}|{split}|{name}|{x['base']['trades']}|{x['base']['net_r']:+.2f}|{x['stress']['net_r']:+.2f}|")
    lines += ["", "All three V2 final frames lose and have only1/3/2closed trades. Positive validation therefore does not justify promotion. No timeframe was selected after seeing this result. Default was not replaced with a claimed winner. A useful next experiment requires a separately frozen rule change, sufficient independent history and broker-calibrated sizing/costs; repeatedly tuning these same windows would overfit.", "",
              "## Reproduce and inspect", "", "From repository root with the previously captured data/study files:", "", "```powershell", "$env:PYTHONPATH='backend'", ".venv/Scripts/python -m scripts.evaluate_v2", ".venv/Scripts/python -m scripts.evaluate_v2_earlier", ".venv/Scripts/python -m scripts.report_v2", "```", "",
              "Raw provider caches are ignored by git; manifests verify their exact SHA before use. Provider recollection may revise candles and is not an exact reproduction. Full metrics/account funnels: v2-comparison.json; individual reference trades: v2-reference-trades.json; earlier metrics/trades: v2-earlier-comparison.json and v2-earlier-trades.json. Old V1 receipts are unchanged.", "",
              "UI: toolbar → Thuật toán → V2 · retest thử nghiệm. Plan evidence explains gate rejection, actual/planned entry and cost-adjusted R:R. Strategy choice persists; replay freezes it; history is filtered before the200row limit. Screenshot: ../screenshots/v2-gold.png.", "",
              "Execution-cost modeling is consistent with [TradingView's broker emulator guidance](https://www.tradingview.com/support/solutions/43000786181-broker-emulator/) on commission/slippage/fill timing. Simulation is not an actual trading record; see [CFTC trading-system performance guidance](https://www.cftc.gov/LearnAndProtect/AdvisoriesAndArticles/fraudadv_tradingsystem.html).", ""]
    (folder/"algorithm-v2.md").write_text("\n".join(lines),encoding="utf-8")


if __name__=="__main__":main()
