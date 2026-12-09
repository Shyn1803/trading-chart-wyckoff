import asyncio
import json
import websockets


async def check(url):
    try:
        async with websockets.connect(
            url, open_timeout=6, close_timeout=1, proxy=None
        ) as ws:
            await ws.send(
                json.dumps(
                    {
                        "ticks_history": "frxXAUUSD",
                        "end": "latest",
                        "count": 3,
                        "style": "candles",
                        "granularity": 900,
                    }
                )
            )
            data = json.loads(await asyncio.wait_for(ws.recv(), 6))
            print(
                url,
                "candles=",
                len(data.get("candles", [])),
                "error=",
                data.get("error"),
            )
    except Exception as e:
        print(url, type(e).__name__, str(e)[:160])


async def main():
    await asyncio.gather(
        *(
            check(url)
            for url in (
                "wss://ws.binaryws.com/websockets/v3?app_id=1089",
                "wss://ws.derivws.com/websockets/v3?app_id=1089",
                "wss://api.derivws.com/trading/v1/options/ws/public",
            )
        )
    )


asyncio.run(main())
