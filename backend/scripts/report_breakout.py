"""Publish all candidates, including failed frequency/account/cost checks."""
import json
from scripts.evaluate_v2 import ROOT


def main():
    folder=ROOT/"docs/verification"
    d=json.loads((folder/"breakout-research.json").read_text())
    lines=["# Frequency and cost audit after the sparse V2 failure", "",
           "V2 +2.89R on11closed trades over May–Dec does not meet the user's goal. Calling reduced exposure an adequate trading improvement was wrong. Its $1000account placed zero orders. This research tests a distinct breakout hypothesis and reports all failures; no new strategy is promoted or added to the live chart.", "",
           "## What was wrong with the evaluation target", "",
           "V2 stacked parent-linked retest, EMA alignment/slope, netRR and a25%cost/risk ceiling. At Gold3800 and7bps/side, roundtrip cost is about $5.3per minimum1oz. Limiting that cost to25% of price risk requires roughly $21price risk plus $5.3costs: over the $10/$20budgets of a $1000account at1%/2%. Therefore a positive risk-normalized R result was never sufficient for this user's executable-account goal.", "",
           "That cost scenario is an uncalibrated assumption, not measured historical Deriv fees. The [Deriv commodities page](https://deriv.com/markets/commodities) advertises zero commission for the account/jurisdiction shown, while its [trading specifications](https://deriv.com/trading-specifications) say conditions vary by jurisdiction/scenario. A [Deriv commodities KID](https://deriv.com/regulatory/kid/kid_deriv_commodities.pdf) illustrates100oz/lot and a floating spread example; it does not prove the historical spread in this capture. Partner commission tables must not be confused with client charges. No historical bid/ask or actual financing schedule is present in our public reference OHLC. Neither7bps nor the2bpssensitivity can be asserted as the user's actual all-in broker cost.", "",
           "## Frozen experiment", "",
           "Four variants only: prior20/48bar true range breakout, minimum SL distance1.5/2.0prior ATR14. Direction agrees with EMA20/50 and5bar EMA50 slope, directional candle body>=.3ATR and close near the appropriate extreme. SL beyond candle extreme plus.2ATR, target explicitly3priceR. Next available closed candle open, same-bar SL/TP conservative. NetRR>=1.2and cost/risk<=.75at the original7bps scenario; orders expire3bars after confirmation. No structural-exit or trailing tuning. This is a price breakout inspired by SOS/SOW, not a complete Wyckoff phase/volume detector.", "",
           "Same capture-verified Gold candles, all five requested frames, one reserved pending/open slot, minimum1oz,1ozstep, leverage100, margin cap30%, $1000initial, risk1%/2%, no swaps in the base account. Intraday200prior complete bars; native1donly99prior, explicitly an exception. Period starts May1UTC+7 and ends at the frozen Dec9capture. Daily/intraday/provider coverage and SHA values are in breakout-research.json; gaps are not synthesized.", "",
           "May–Dec data were already observed: every result is exploratory, not a fresh holdout. May–Jun, Jul–Aug, Sep–Dec are confirmation cohorts of the same continuous one-slot run, with UTC boundaries and the first starting May1UTC+7. A position may exit after its cohort boundary; its full outcome stays with its confirmation cohort. There are no slot resets or extra admissions between cohorts. Open exposures are reported explicitly and do not book realized R. These cohort numbers are not calendar mark-to-market P&L. Monthly frequency below uses UTC exit month, not entry month.", "",
           "## All primary results", "",
           "7bps/side=5fee+2slippage; stress15bps/side=10+5. Gross ignores fees but keeps identical plan eligibility/entry gates. R is a minimum-lot-free reference simulation, not a dollar account. Cross-timeframe totals overlap and must not be summed.", "",
           "|Frame|Candidate|Closed|Gross R|Net7bps R|Stress15bps R|Expectancy R|Max DD R|", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for tf,variants in d["results"].items():
        for name,r in variants.items():
            b=r["base"]
            lines.append(f"|{tf}|{name}|{b['trades']}|{r['gross']['net_r']:+.2f}|{b['net_r']:+.2f}|{r['stress']['net_r']:+.2f}|{b['expectancy']:+.3f}|{b['max_drawdown_r']:.2f}|")
    lines += ["", "15m now has202–241closed trades and30m116–150, so the frequency hypothesis works. All15m/30m variants still lose after the original7bpscosts. Some1h/4h variants are positive, but1h fails stress and the positive4h cases have only11/13closed trades. No candidate meets the combined frequency, net/stress and executable-account requirements.", "",
              "## Executable $1000account at original costs", "",
              "|Frame|Candidate|1% equity / closed|2% equity / closed|2% max DD USD|2% stress equity / closed|", "|---|---|---:|---:|---:|---:|"]
    for tf,variants in d["results"].items():
        for name,r in variants.items():
            a,b,s=r["account1pct"],r["account2pct"],r["stress_account2pct"]
            lines.append(f"|{tf}|{name}|${a['liquidation_equity']:.2f} / {a['closed_trades']}|${b['liquidation_equity']:.2f} / {b['closed_trades']}|${b['max_drawdown_usd']:.2f}|${s['liquidation_equity']:.2f} / {s['closed_trades']}|")
    lines += ["", "At1%, zero orders remains a cost/contract/geometry constraint: for a3Rtarget and netRR>=1.2, price risk must exceed1.22times roundtrip costs; at these Gold prices the total minimum-oz risk exceeds the $10budget. It is not proof that a real broker prevents trading. No silent min-lot change or risk increase is used.", "",
              "The positive30m range20/risk1.5 two-percent account is a minimum-size-selected subset of a negative full reference strategy. It cannot be presented as a universally profitable algorithm, and this one observed winner is not grounds to select it after testing20frame/candidate combinations.", "",
              "## Lower-cost sensitivity, not verified broker pricing", "",
              "Added after the primary experiment as an explicit economic sensitivity:2bps/side=1fee+1slippage, identical original plan set and7bpsentry gates. No rule is retuned. A positive number here demonstrates cost dependence, not a new validated edge. Actual client spread/commission/financing must be measured before choosing a production cost profile.", "",
              "|Frame|Candidate|Net2bps R|1% equity / closed|2% equity / closed|", "|---|---|---:|---:|---:|"]
    for tf,variants in d["results"].items():
        for name,r in variants.items():
            x=r["lower_cost_sensitivity"];a,b=x["account1pct"],x["account2pct"]
            lines.append(f"|{tf}|{name}|{x['metrics']['net_r']:+.2f}|${a['liquidation_equity']:.2f} / {a['closed_trades']}|${b['liquidation_equity']:.2f} / {b['closed_trades']}|")
    lines += ["", "## Continuous-run cohort consistency", "", "Each cell gives closed count / netR / still-open positions. This partitions the original continuous-run admissions; no re-entry slots are reset.", "", "|Frame|Candidate|May-Jun|Jul-Aug|Sep-Dec|", "|---|---|---|---|---|"]
    for tf,variants in d["results"].items():
        for name,r in variants.items():
            cells=[f"{w['trades']} / {w['net_r']:+.2f}R / {w['open_positions']}open" for w in r["windows"].values()]
            lines.append(f"|{tf}|{name}|"+"|".join(cells)+"|")
    lines += ["", "## Monthly frequency for every candidate", "", "|Frame|Candidate|UTC exit month: closed count|", "|---|---|---|"]
    for tf,variants in d["results"].items():
        for name,r in variants.items():
            lines.append(f"|{tf}|{name}|"+", ".join(f"{m}: {n}" for m,n in r["monthly_closed"].items())+"|")
    lines += ["", "## Decision and next evidence needed", "",
              "Reject default promotion. The sparse V2 was inadequate, and the more frequent breakout family has not solved net profitability under the primary cost scenario. Report both failures directly. Do not increase risk, remove costs, invent fractional contracts, or select a winning frame after seeing outcomes to make the report green.", "",
              "The next production prerequisite is an explicit client contract/cost profile and historical bid/ask/financing coverage, followed by genuinely unseen forward paper data. Existing May–Dec/Jan–Feb windows cannot repeatedly become fresh holdouts. New signal/exit hypotheses must be frozen and tested separately; no promise of a profitable algorithm is made.", "",
              "## Reproduce", "", "```powershell", "$env:PYTHONPATH='backend'", ".venv/Scripts/python -m scripts.evaluate_breakout", ".venv/Scripts/python -m scripts.report_breakout", ".venv/Scripts/python -m pytest backend/tests/test_breakout.py -q", "```", "",
              "Raw data/study caches are ignored by git; the loader verifies previously published SHA manifests, and provider recollection may revise data. All20candidate metrics, acceptance flags, account funnels, monthly equity and calendar windows are in breakout-research.json. Each primary reference trade is in breakout-trades.json; actual account summaries are separate because minimum-lot filtering changes the admitted population. No UI or deployed strategy defaults changed.", ""]
    (folder/"breakout-research.md").write_text("\n".join(lines),encoding="utf-8")


if __name__=="__main__":main()
