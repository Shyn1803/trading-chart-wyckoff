"""Record bounded, read-only evidence from a running Docker deployment."""
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
import httpx


async def main():
    async with httpx.AsyncClient(base_url='http://127.0.0.1:4180',timeout=35) as client:
        health=(await client.get('/api/health')).json()
        assert health['status']=='ok' and health['execution_enabled'] is False
        snapshots={}
        for symbol in ('BTCUSDT','XAUUSD'):
            first=(await client.get('/api/chart',params={'symbol':symbol,'timeframe':'15m'})).json()
            assert first['status']=='live' and len(first['bars'])>100
            snapshots[symbol]=first
        await asyncio.sleep(4)
        for symbol in snapshots:
            latest=(await client.get('/api/chart',params={'symbol':symbol,'timeframe':'15m'})).json()
            assert latest['status']=='live' and latest['source']==snapshots[symbol]['source']
            assert latest['transport'].startswith('WebSocket'),latest['transport']
            snapshots[symbol]={k:latest[k] for k in ('source','status','transport','volume_type','received_at','latency_ms')}
            snapshots[symbol]['bars']=len(latest['bars'])
            snapshots[symbol]['events']=len(latest['analysis']['events'])
            snapshots[symbol]['plans']=len(latest['analysis']['plans'])
        receipt={'verified_at':datetime.now(timezone.utc).isoformat(),'url':'http://localhost:4180',
                 'health':health,'markets':snapshots}
        target=Path(__file__).resolve().parents[2]/'docs/verification/deployment.json'
        target.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps(receipt,ensure_ascii=False,indent=2))


if __name__=='__main__':
    asyncio.run(main())
