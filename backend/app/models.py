import math
from typing import Literal
from pydantic import BaseModel, Field, model_validator

INTERVALS = {
    "1m": 60,
    "5m": 300,
    "15m": 900,
    "30m": 1800,
    "1h": 3600,
    "4h": 14400,
    "1d": 86400,
}

# Danh mục tài sản hỗ trợ (miễn phí, không cần API key):
# - Metals / Forex / Indices: Deriv WebSocket (realtime)
# - Energy (WTI, Brent Oil): Yahoo Finance public chart API
# - Crypto: Binance Spot REST + WebSocket (có volume)
SYMBOL_META: dict[str, dict] = {
    # Kim loại quý
    "XAUUSD": {"name": "Vàng / USD", "category": "Kim loại", "source": "deriv", "upstream": "frxXAUUSD", "spread": 0.26, "decimals": 2},
    "XAGUSD": {"name": "Bạc / USD", "category": "Kim loại", "source": "deriv", "upstream": "frxXAGUSD", "spread": 0.025, "decimals": 3},
    "XPTUSD": {"name": "Bạch kim / USD", "category": "Kim loại", "source": "deriv", "upstream": "frxXPTUSD", "spread": 0.80, "decimals": 2},
    "XPDUSD": {"name": "Palladium / USD", "category": "Kim loại", "source": "deriv", "upstream": "frxXPDUSD", "spread": 1.00, "decimals": 2},
    # Dầu & Năng lượng
    "WTIUSD": {"name": "Dầu thô WTI / USD", "category": "Dầu", "source": "yahoo", "upstream": "CL=F", "spread": 0.03, "decimals": 2},
    "BRENTUSD": {"name": "Dầu thô Brent / USD", "category": "Dầu", "source": "yahoo", "upstream": "BZ=F", "spread": 0.03, "decimals": 2},
    # Tiền tệ Forex (chính & chéo)
    "EURUSD": {"name": "Euro / USD", "category": "Forex", "source": "deriv", "upstream": "frxEURUSD", "spread": 0.00012, "decimals": 5},
    "GBPUSD": {"name": "Bảng Anh / USD", "category": "Forex", "source": "deriv", "upstream": "frxGBPUSD", "spread": 0.00016, "decimals": 5},
    "USDJPY": {"name": "USD / Yên Nhật", "category": "Forex", "source": "deriv", "upstream": "frxUSDJPY", "spread": 0.015, "decimals": 3},
    "AUDUSD": {"name": "Đô Úc / USD", "category": "Forex", "source": "deriv", "upstream": "frxAUDUSD", "spread": 0.00014, "decimals": 5},
    "USDCAD": {"name": "USD / Đô Canada", "category": "Forex", "source": "deriv", "upstream": "frxUSDCAD", "spread": 0.00016, "decimals": 5},
    "USDCHF": {"name": "USD / Franc Thụy Sĩ", "category": "Forex", "source": "deriv", "upstream": "frxUSDCHF", "spread": 0.00015, "decimals": 5},
    "NZDUSD": {"name": "Đô New Zealand / USD", "category": "Forex", "source": "deriv", "upstream": "frxNZDUSD", "spread": 0.00018, "decimals": 5},
    "EURJPY": {"name": "Euro / Yên Nhật", "category": "Forex", "source": "deriv", "upstream": "frxEURJPY", "spread": 0.020, "decimals": 3},
    "GBPJPY": {"name": "Bảng Anh / Yên Nhật", "category": "Forex", "source": "deriv", "upstream": "frxGBPJPY", "spread": 0.025, "decimals": 3},
    "EURGBP": {"name": "Euro / Bảng Anh", "category": "Forex", "source": "deriv", "upstream": "frxEURGBP", "spread": 0.00014, "decimals": 5},
    # Chỉ số chứng khoán
    "US500": {"name": "S&P 500 (US500)", "category": "Chỉ số", "source": "deriv", "upstream": "OTC_SPC", "spread": 0.50, "decimals": 2},
    "US100": {"name": "Nasdaq 100 (US100)", "category": "Chỉ số", "source": "deriv", "upstream": "OTC_NDX", "spread": 1.50, "decimals": 2},
    # Crypto
    "BTCUSDT": {"name": "Bitcoin / Tether", "category": "Crypto", "source": "binance", "upstream": "BTCUSDT", "spread": 0.0, "decimals": 2},
    "ETHUSDT": {"name": "Ethereum / Tether", "category": "Crypto", "source": "binance", "upstream": "ETHUSDT", "spread": 0.0, "decimals": 2},
    "SOLUSDT": {"name": "Solana / Tether", "category": "Crypto", "source": "binance", "upstream": "SOLUSDT", "spread": 0.0, "decimals": 2},
}

SYMBOLS = {code: meta["name"] for code, meta in SYMBOL_META.items()}


def is_crypto(symbol: str) -> bool:
    return SYMBOL_META.get(symbol, {}).get("category") == "Crypto"


def is_price_action_symbol(symbol: str) -> bool:
    return symbol in SYMBOL_META


def spread_for(symbol: str) -> float:
    return float(SYMBOL_META.get(symbol, {}).get("spread", 0.26))


Strategy = Literal["legacy", "retest-v2", "confirmed-retest", "gold-retest", "gold-entry", "gold-breakout"]


class Candle(BaseModel):
    time: int = Field(gt=0)
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)
    volume: float | None = Field(default=None, ge=0)
    closed: bool = True

    @model_validator(mode="after")
    def valid_prices(self):
        values = [self.open, self.high, self.low, self.close]
        if (
            not all(math.isfinite(v) for v in values)
            or not self.low
            <= min(self.open, self.close)
            <= max(self.open, self.close)
            <= self.high
        ):
            raise ValueError("Invalid OHLC geometry")
        if self.volume is not None and not math.isfinite(self.volume):
            raise ValueError("Invalid volume")
        return self


class BacktestRequest(BaseModel):
    strategy: Strategy = "legacy"
    symbol: str = "BTCUSDT"
    timeframe: str = "15m"
    fee_bps: float = Field(default=5, ge=0, le=100)
    slippage_bps: float = Field(default=2, ge=0, le=100)
    min_score: int = Field(default=60, ge=0, le=100)


class AlertRequest(BaseModel):
    symbol: str
    price: float = Field(gt=0, allow_inf_nan=False)
    condition: str = "above"
    note: str = Field(default="", max_length=160)
    source: str | None = Field(default=None, max_length=40)


class ReplayRequest(BaseModel):
    strategy: Strategy = "legacy"
    symbol: str
    timeframe: str
    source: str = Field(max_length=40)
    bars: list[Candle] = Field(min_length=1, max_length=1000)
    index: int = Field(ge=1, le=1000)
