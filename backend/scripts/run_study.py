"""Reproduce the predeclared comparison using hash-verified actual provider data."""
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone
from app.models import Candle
from app.analysis.engine import analyze, VERSION
from app.analysis.policy import policy_manifest
from app.analysis.study import CANDIDATES, BASELINE, aggregate_complete, calendar_splits, evaluate_partition, pooled, select_training, promotion, context_window

ROOT=Path(__file__).resolve().parents[2]


def main():
    manifest=json.loads((ROOT/"docs/verification/study-manifest.json").read_text())
    raw={}
    for dataset in manifest["datasets"]:
        encoded=(ROOT/dataset["file"]).read_bytes()
        if hashlib.sha256(encoded).hexdigest()!=dataset["sha256"]:
            raise ValueError("Dataset hash mismatch")
        raw[dataset["symbol"]]=[Candle(**b) for b in json.loads(encoded)["bars"]]
    clean={symbol:aggregate_complete(bars,900) for symbol,bars in raw.items()}
    splits=calendar_splits(list(clean.values()))
    extended={symbol:list(bars) for symbol,bars in raw.items()}
    for d in manifest.get("warmup",[]):
        encoded=(ROOT/d["file"]).read_bytes()
        if hashlib.sha256(encoded).hexdigest()!=d["sha256"]:raise ValueError("Warmup hash mismatch")
        extended[d["symbol"]]=[Candle(**b) for b in json.loads(encoded)["bars"]]+extended[d["symbol"]]
    datasets={}
    prepared={}
    for symbol,raw_bars in extended.items():
        bars=aggregate_complete(raw_bars,900)
        for tf,seconds in (("15m",900),("1h",3600),("4h",14400)):
            aggregated=aggregate_complete(bars,seconds)
            # Keep preceding context for causal ranges/ATR, but score no pre-split plans.
            subset,warmup=context_window(aggregated,splits["training"][0])
            name=f"{symbol}-{tf}"
            analysis=analyze(subset,symbol,tf,"binance" if symbol=="BTCUSDT" else "deriv",True)
            prepared[name]=(analysis["plans"],subset)
            datasets[name]={"symbol":symbol,"timeframe":tf,"bars":len(subset),
                            "raw_nonaligned_removed":sum(b.time%900!=0 for b in raw[symbol]),
                            "aggregated_complete_bars":len(aggregated),
                            "warmup_bars":warmup,
                            "wyckoff_events": {part: {kind:sum(e["kind"]==kind and bounds[0]<=e["confirmed_at"]<bounds[1] for e in analysis["events"])
                                                       for kind in sorted({e["kind"] for e in analysis["events"]})} for part,bounds in splits.items()},
                            "plans":len(analysis["plans"])}
            print(f"prepared {name}: bars{len(subset)} plans{len(analysis['plans'])}",flush=True)
    results={}
    for c in CANDIDATES:
        results[c["id"]]={}
        for partition,bounds in splits.items():
            results[c["id"]][partition]={}
            for name,(plans,bars) in prepared.items():
                r=evaluate_partition(plans,bars,c,bounds)
                results[c["id"]][partition][name]={k:v for k,v in r.items() if k in ("metrics","diagnostics")}
            print(f"evaluated {c['id']} {partition}",flush=True)
    selection=select_training({c: list(parts["training"].values()) for c,parts in results.items()})
    winner=selection["selected"]
    c=next(c for c in CANDIDATES if c["id"]==winner)
    stress={}
    stress_validation={}
    for name,(plans,bars) in prepared.items():
        r=evaluate_partition(plans,bars,c,splits["final"],10,5)
        stress[name]={k:r[k] for k in ("metrics","diagnostics")}
        r=evaluate_partition(plans,bars,c,splits["validation"],10,5)
        stress_validation[name]={k:r[k] for k in ("metrics","diagnostics")}
    final=results[winner]["final"]
    decision=promotion(selection,list(results[winner]["validation"].values()),list(final.values()),list(stress.values()),
                       list(results[BASELINE]["final"].values()),
                       {symbol:[r for name,r in final.items() if name.startswith(symbol)] for symbol in raw},
                       stress_validation=list(stress_validation.values()))
    report=dict(generated_at=datetime.now(timezone.utc).isoformat(),engine=VERSION,policy=policy_manifest(),
                candidates=CANDIDATES,calendar_splits=splits,datasets=datasets,selection=selection,promotion=decision,
                results=results,cost_stress_selected_final=stress,cost_stress_selected_validation=stress_validation,
                aggregate={c:{part:pooled(list(rs.values())) for part,rs in ps.items()} for c,ps in results.items()},
                cautions=["Timeframes share underlying candles: pooled trades are correlated, not independent samples.",
                          "Final alternatives are exploratory; selected candidate is frozen by training only.",
                          "BTC SHORT is a hypothetical reference scenario, not Binance Spot execution.",
                          "Missing Gold session bars and incomplete higher-timeframe buckets are never filled.",
                          "Fixed vs structure removes only exit_signals; entries and eligibility identical.",
                          "Historical provider quotes are reference OHLC, not broker bid/ask fills.",
                          "Four predeclared candidates do not establish a global optimum."])
    out=ROOT/"docs/verification/multi-data-study.json"
    out.write_bytes((json.dumps(report,indent=2)+"\n").encode("utf-8"))
    receipt=dict(engine=VERSION, policy=policy_manifest(), generated_at=report["generated_at"],
                 report_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),calendar_splits=splits,
                 raw_bars=sum(len(b) for b in raw.values()),datasets=len(datasets),candidates=len(CANDIDATES),
                 selection=selection,promotion=decision,
                 baseline_final=report["aggregate"][BASELINE]["final"],
                 selected_stress_final=pooled(list(stress.values())),
                 selected_stress_validation=pooled(list(stress_validation.values())),
                 status="experimental_no_validated_edge" if not decision["promote"] else "passed_predeclared_checks",
                 note="Shared candles across timeframes are correlated; pooled R is not a deployable portfolio return.")
    (ROOT/"backend/app/analysis/study_receipt.json").write_bytes((json.dumps(receipt,indent=2)+"\n").encode("utf-8"))
    print(json.dumps({"selection":selection,"promotion":decision,"aggregate":report["aggregate"]},indent=2))


if __name__=="__main__":main()
