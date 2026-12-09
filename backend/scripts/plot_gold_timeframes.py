"""Capital and signal-funnel plot for five timeframes, no clock-bin selection."""
import json
from pathlib import Path
from datetime import datetime,timezone
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT=Path(__file__).resolve().parents[2]


def main():
    report=json.loads((ROOT/"docs/verification/gold-timeframe-account.json").read_text())
    curves=json.loads((ROOT/"docs/verification/gold-timeframe-equity.json").read_text())
    names=["15m","30m","1h","4h","1d"]
    colors=["#215a9b","#b25e12","#087456","#7359a8","#ac2442"]
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False})
    fig,axes=plt.subplots(1,2,figsize=(14,5),layout="constrained")
    for tf,color in zip(names,colors):
        rows=[{"time":report["coverage"]["requested_from"],"equity":1000}]+curves[f"{tf}_risk0.02"]
        axes[0].plot([datetime.fromtimestamp(p["time"],timezone.utc) for p in rows],[p["equity"] for p in rows],label=tf,color=color,lw=1.8)
    axes[0].axhline(1000,color="#64748b",ls="--",lw=.8)
    axes[0].set_title("Each timeframe: independent $1,000 account, 2% risk")
    axes[0].set_ylabel("Liquidation equity (USD)");axes[0].grid(axis="y",alpha=.2)
    axes[0].xaxis.set_major_locator(mdates.MonthLocator());axes[0].xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    axes[0].legend(frameon=False)
    x=list(range(5))
    for offset,label,key,color in ((-.25,"Eligible setups","eligible","#8ab4da"),(0,"Skipped minimum size","skipped_size","#b25e12"),(.25,"Recorded fills","filled_recorded","#087456")):
        vals=[report["results"][tf]["risk0.01"]["funnel"][key] for tf in names]
        axes[1].bar([i+offset for i in x],vals,width=.24,color=color,label=label)
        for i,v in zip(x,vals):axes[1].text(i+offset,v+4,str(v),ha="center",fontsize=9)
    axes[1].set_xticks(x,names);axes[1].set_ylabel("Count");axes[1].set_title("Why few trades: $1,000 at 1% risk, 1 oz minimum")
    axes[1].legend(frameon=False);axes[1].grid(axis="y",alpha=.15)
    fig.suptitle("Gold timeframe comparison: May 1 - Dec 9, 2026",fontsize=15,fontweight="bold")
    fig.supxlabel("All-hours entry; same algorithm and costs; daily native bars have 99 prior candles, other frames 200; no historical swaps",fontsize=9)
    fig.savefig(ROOT/"docs/screenshots/gold-timeframe-equity.png",dpi=180)
    fig.savefig(ROOT/"docs/verification/gold-timeframe-equity.svg")
    plt.close(fig)


if __name__=="__main__":main()
