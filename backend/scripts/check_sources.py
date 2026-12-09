"""Read-only connectivity diagnostic. Never prints credentials."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.storage import Storage
from app.market.service import MarketService


async def main():
    store = Storage()
    market = MarketService(store)
    for symbol in ("BTCUSDT", "XAUUSD"):
        result = await market.snapshot(symbol, "15m")
        print(
            symbol,
            result["source"],
            result["status"],
            "bars=",
            len(result["bars"]),
            "error=",
            result["error"],
        )
    await market.close()
    store.close()


if __name__ == "__main__":
    asyncio.run(main())
