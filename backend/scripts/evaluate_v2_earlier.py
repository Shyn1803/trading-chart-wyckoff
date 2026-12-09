"""Fixed predeclared earlier-period comparison; never tune thresholds here."""
import hashlib
import json
from datetime import datetime, timezone
from scripts.evaluate_v2 import ROOT, metrics
from app.models import Candle
from app.analysis.engine import analyze
from app.analysis.v2 import analyze_retest
from app.analysis.study import aggregate_complete, context_window


def stamp(s):
    return int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())


def main():
    manifest=json.loads((ROOT/"docs/verification/v2-earlier-manifest.json").read_text())
    raw=(ROOT/manifest["file"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==manifest["sha256"]
    bars=[Candle(**b) for b in json.loads(raw)["bars"] if b["closed"] and b["time"]%900==0]
    splits=[("development","2026-01-01","2026-01-25"),("validation","2026-01-25","2026-02-10"),("final","2026-02-10","2026-03-01")]
    results={};ledger=[]
    for tf,sec in (("15m",900),("30m",1800),("1h",3600)):
        results[tf]={}
        context,n=context_window(aggregate_complete(bars,sec),stamp(splits[0][1]))
        for label,start,end in splits:
            left,right=stamp(start),stamp(end)
            observed=[b for b in context if b.time+sec<=right]
            evaluation=[b for b in observed if b.time>=left]
            variants={"legacy":analyze(observed,"XAUUSD",tf,"deriv",True),
                      "v2_structure":analyze_retest(observed,"XAUUSD",tf,"deriv",True),
                      "v2_fixed":analyze_retest(observed,"XAUUSD",tf,"deriv",True,structure_exit=False)}
            results[tf][label]={}
            for name,a in variants.items():
                plans=[p for p in a["plans"] if left<=p["confirmed_at"]<right]
                result,trades=metrics(plans,evaluation)
                results[tf][label][name]=result
                ledger.extend({"timeframe":tf,"split":label,"strategy":name,**t} for t in trades)
                print(tf,label,name,result["base"],flush=True)
    receipt={"generated_at":datetime.now(timezone.utc).isoformat(),"capture":manifest,"splits":splits,
             "scope":"Earlier historical panel newly evaluated after rule freeze; no tuning. No prospective profitability claim.",
             "results":results,"warmup":200,"excluded":["4h: inadequate prior context","1d: inadequate prior context"]}
    (ROOT/"docs/verification/v2-earlier-comparison.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    (ROOT/"docs/verification/v2-earlier-trades.json").write_text(json.dumps(ledger,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":main()
