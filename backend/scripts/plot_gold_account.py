"""Standalone scientific account-equity plot; requires optional matplotlib."""
import json
from pathlib import Path
from datetime import datetime, timezone
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT=Path(__file__).resolve().parents[2]


def main():
    data=json.loads((ROOT/"docs/verification/gold-account-equity.json").read_text())
    study=json.loads((ROOT/"docs/verification/gold-account-study.json").read_text())
    initial_point={"time":study["coverage"]["requested_from"],"equity":1000}
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False})
    fig,axes=plt.subplots(1,2,figsize=(14,5),layout="constrained")
    colors=["#215a9b","#b25e12","#087456","#ac2442","#7359a8"]
    for name,color in zip(("24h","00-06","06-12","12-18","18-24"),colors):
        rows=[initial_point]+data[f"15m_{name}"]
        axes[0].plot([datetime.fromtimestamp(p["time"],timezone.utc) for p in rows],[p["equity"] for p in rows],label=name,color=color,lw=1.8)
    for risk,color in zip((.005,.01,.02),("#64748b","#215a9b","#ac2442")):
        rows=[initial_point]+data[f"15m_risk{risk:g}"]
        axes[1].plot([datetime.fromtimestamp(p["time"],timezone.utc) for p in rows],[p["equity"] for p in rows],label=f"Risk {risk*100:g}%",color=color,lw=1.8)
    for ax in axes:
        ax.axhline(1000,color="#64748b",ls="--",lw=.8)
        ax.set_ylabel("Account equity (USD)");ax.grid(axis="y",alpha=.2)
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=1));ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
        ax.legend(frameon=False,loc="lower left")
    axes[0].set_title("Gold 15m: separate entry-hour scenarios, 1% risk\nEach starts with its own hypothetical $1,000")
    axes[1].set_title("Gold 15m: all-hours risk comparison\nHigher risk admits more minimum-lot trades")
    fig.suptitle("Frozen Wyckoff suggestions: May 1 - Dec 9, 2026",fontsize=15,fontweight="bold")
    fig.supxlabel("Daily sampled equity; UTC+7 entry hours; 1 oz minimum; fees + slippage; swaps excluded; unresolved entries excluded",fontsize=9)
    fig.savefig(ROOT/"docs/screenshots/gold-account-equity.png",dpi=180)
    fig.savefig(ROOT/"docs/verification/gold-account-equity.svg")
    plt.close(fig)


if __name__=="__main__":main()
