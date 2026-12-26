from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class PriceTick:
    exchange: str
    symbol: str
    price: float
    change_24h_pct: float
    low_24h: float
    high_24h: float
    timestamp: datetime

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["timestamp"] = self.timestamp.isoformat()
        return data


@dataclass(frozen=True)
class HistoricalCandle:
    exchange: str
    symbol: str
    interval: str
    price: float
    timestamp: datetime


@dataclass(frozen=True)
class PriceComparison:
    symbol: str
    binance_price: float
    bybit_price: float
    spread_abs: float
    spread_pct: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CorrelationResult:
    symbol1: str
    symbol2: str
    correlation: float
    meaning: str
    timestamp: datetime

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["timestamp"] = self.timestamp.isoformat()
        return data


@dataclass(frozen=True)
class AnomalyResult:
    symbol: str
    price: float
    baseline_mean: float
    baseline_std: float
    deviation: float
    is_anomaly: bool
    timestamp: datetime

    @property
    def status(self) -> str:
        return "ANOMALY" if self.is_anomaly else "normal"

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status
        data["timestamp"] = self.timestamp.isoformat()
        return data
