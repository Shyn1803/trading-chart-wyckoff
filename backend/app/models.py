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
SYMBOLS = {"BTCUSDT": "Bitcoin / Tether", "XAUUSD": "Gold / US Dollar"}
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
