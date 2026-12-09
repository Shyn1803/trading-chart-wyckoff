"""Additional account-study captures; existing frozen captures never overwritten."""
import asyncio
import hashlib
import json
import time
from scripts import collect_study


async def main():
    root=collect_study.ROOT
    path=root/"docs/verification/gold-account-manifest.json"
    if path.exists():
        manifest=json.loads(path.read_text())
        for d in manifest["datasets"]:
            if hashlib.sha256((root/d["file"]).read_bytes()).hexdigest()!=d["sha256"]:
                raise ValueError("Account dataset hash mismatch; not overwritten")
        print("Account capture hashes verified; no data changed")
        return
    prior=json.loads((root/"docs/verification/study-manifest.json").read_text())
    oldest=next(d for d in prior["warmup"] if d["symbol"]=="XAUUSD")["from_time"]
    end=int(time.time())//900*900
    collect_study.END=end
    datasets=await asyncio.gather(collect_study.collect("XAUUSD",6,oldest,"-account-older"),
                                  collect_study.collect("XAUUSD",2,end,"-account-recent"))
    path.write_bytes((json.dumps(dict(captured_at=int(time.time()),end_exclusive=end,datasets=datasets),indent=2)+"\n").encode())


if __name__=="__main__":asyncio.run(main())
