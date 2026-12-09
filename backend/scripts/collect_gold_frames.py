"""Supplement daily candles without assuming Gold trades96 quarters every day."""
import asyncio
import hashlib
import json
from pathlib import Path
from app.market.providers import deriv_bars

ROOT=Path(__file__).resolve().parents[2]


async def main():
    path=ROOT/"docs/verification/gold-native-daily-manifest.json"
    manifest=json.loads(path.read_text()) if path.exists() else None
    end=json.loads((ROOT/"docs/verification/gold-account-manifest.json").read_text())["end_exclusive"]
    if manifest:
        if hashlib.sha256((ROOT/manifest["file"]).read_bytes()).hexdigest()!=manifest["sha256"]:raise ValueError("Daily capture hash mismatch")
        if "backfill" in manifest:
            b=manifest["backfill"]
            if hashlib.sha256((ROOT/b["file"]).read_bytes()).hexdigest()!=b["sha256"]:raise ValueError("Daily backfill hash mismatch")
            print("Daily capture hashes verified; zero-prior backfill is excluded" if b["closed_asof"]==0 else "Daily capture and prior context verified; preserved")
            return
        end=manifest["first"]
    bars=await deriv_bars("1d",1000,end)
    name="XAUUSD-native-1d-account-prior.json" if manifest else "XAUUSD-native-1d-account.json"
    target=ROOT/"data/study"/name
    encoded=(json.dumps(dict(source="deriv",symbol="XAUUSD",timeframe="1d",requested_end=end,bars=[b.model_dump() for b in bars]),separators=(",",":"))+"\n").encode()
    target.write_bytes(encoded)
    receipt=dict(file=str(target.relative_to(ROOT)).replace("\\","/"),sha256=hashlib.sha256(encoded).hexdigest(),
                 returned=len(bars),asof_end_exclusive=end,first=bars[0].time,last=bars[-1].time,
                 closed_asof=sum(b.time+86400<=end for b in bars),nonaligned=sum(b.time%86400!=0 for b in bars))
    if manifest:manifest["backfill"]=receipt
    else:manifest=receipt
    path.write_bytes((json.dumps(manifest,indent=2)+"\n").encode())
    print(json.dumps(receipt,indent=2))


if __name__=="__main__":asyncio.run(main())
