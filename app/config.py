import os
from dataclasses import dataclass


def _parse_symbols(raw: str) -> list[str]:
    return [s.strip().upper() for s in raw.split(",") if s.strip()]


@dataclass(frozen=True)
class Settings:
    symbols: list[str]
    database_url: str
    poll_interval_seconds: int
    historical_interval: str
    anomaly_window_days: int
    anomaly_z_threshold: float
    max_24h_change_pct: float


def load_settings() -> Settings:
    return Settings(
        symbols=_parse_symbols(os.getenv("SYMBOLS", "BTCUSDT,ETHUSDT,SOLUSDT")),
        database_url=os.getenv("DATABASE_URL", "postgresql://crypto:cryptopass@localhost:5432/cryptodb"),
        poll_interval_seconds=int(os.getenv("POLL_INTERVAL", "5")),
        historical_interval=os.getenv("HISTORICAL_INTERVAL", "1d"),
        anomaly_window_days=int(os.getenv("ANOMALY_WINDOW_DAYS", "30")),
        anomaly_z_threshold=float(os.getenv("ANOMALY_Z_THRESHOLD", "2.0")),
        max_24h_change_pct=float(os.getenv("MAX_24H_CHANGE_PCT", "50.0")),
    )


settings = load_settings()
