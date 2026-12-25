from datetime import datetime, timezone
import logging
import time
from typing import Any

import requests

from app.models import HistoricalCandle, PriceTick
from app.validate import validate_price

logger = logging.getLogger(__name__)

BINANCE_TICKER_URL = "https://api.binance.com/api/v3/ticker/24hr"
BINANCE_KLINES_URL = "https://api.binance.com/api/v3/klines"
BYBIT_TICKER_URL = "https://api.bybit.com/v5/market/tickers"


def fetch_json_with_retry(
    url: str,
    params: dict[str, Any] | None = None,
    retries: int = 3,
    delay: float = 2.0,
    session: requests.Session | None = None,
) -> Any | None:
    client = session or requests
    for attempt in range(retries):
        try:
            response = client.get(url, params=params, timeout=5)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            logger.warning("Request to %s failed (attempt %d/%d): %s", url, attempt + 1, retries, exc)
            if attempt < retries - 1:
                time.sleep(delay)
    return None


def get_binance_prices(
    symbols: list[str],
    max_change_pct: float = 50.0,
    session: requests.Session | None = None,
) -> dict[str, PriceTick]:
    ticks: dict[str, PriceTick] = {}
    now = datetime.now(timezone.utc)
    for symbol in symbols:
        data = fetch_json_with_retry(
            BINANCE_TICKER_URL,
            params={"symbol": symbol},
            session=session,
        )
        if not isinstance(data, dict):
            continue
        price = float(data["lastPrice"])
        change_pct = float(data["priceChangePercent"])
        if not validate_price(symbol, price, change_pct, max_change_pct=max_change_pct):
            continue
        ticks[symbol] = PriceTick(
            exchange="binance",
            symbol=symbol,
            price=price,
            change_24h_pct=change_pct,
            low_24h=float(data["lowPrice"]),
            high_24h=float(data["highPrice"]),
            timestamp=now,
        )
    return ticks


def get_bybit_prices(
    symbols: list[str],
    max_change_pct: float = 50.0,
    session: requests.Session | None = None,
) -> dict[str, PriceTick]:
    ticks: dict[str, PriceTick] = {}
    now = datetime.now(timezone.utc)
    for symbol in symbols:
        data = fetch_json_with_retry(
            BYBIT_TICKER_URL,
            params={"category": "spot", "symbol": symbol},
            session=session,
        )
        if not isinstance(data, dict) or data.get("retCode") != 0:
            continue
        items = data.get("result", {}).get("list", [])
        if not items:
            continue
        ticker = items[0]
        price = float(ticker["lastPrice"])
        # Bybit returns price24hPcnt as a decimal ratio (e.g. 0.025 == 2.5%).
        change_pct = float(ticker["price24hPcnt"]) * 100.0
        if not validate_price(symbol, price, change_pct, max_change_pct=max_change_pct):
            continue
        ticks[symbol] = PriceTick(
            exchange="bybit",
            symbol=symbol,
            price=price,
            change_24h_pct=change_pct,
            low_24h=float(ticker["lowPrice24h"]),
            high_24h=float(ticker["highPrice24h"]),
            timestamp=now,
        )
    return ticks


def fetch_binance_history(
    symbol: str,
    interval: str = "1d",
    limit: int = 1000,
    session: requests.Session | None = None,
) -> list[HistoricalCandle]:
    data = fetch_json_with_retry(
        BINANCE_KLINES_URL,
        params={"symbol": symbol, "interval": interval, "limit": limit},
        session=session,
    )
    if not isinstance(data, list):
        return []
    candles: list[HistoricalCandle] = []
    for kline in data:
        ts = datetime.fromtimestamp(kline[0] / 1000.0, tz=timezone.utc)
        close_price = float(kline[4])
        candles.append(
            HistoricalCandle(
                exchange="binance",
                symbol=symbol,
                interval=interval,
                price=close_price,
                timestamp=ts,
            )
        )
    return candles
