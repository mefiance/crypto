from datetime import datetime, timedelta, timezone
import os

import pytest

from app.models import AnomalyResult, CorrelationResult, HistoricalCandle, PriceTick


def test_storage_roundtrip() -> None:
    db_url = os.getenv("TEST_DATABASE_URL")
    if not db_url:
        pytest.skip("Set TEST_DATABASE_URL to run Postgres integration tests")

    from app.storage import PostgresStorage

    repo = PostgresStorage(db_url)
    repo.init_db()

    # Keep repeated test runs isolated and idempotent.
    with repo._connect() as conn:
        conn.execute("TRUNCATE TABLE prices, candles, correlations, anomalies")

    t0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    btc_candles = [
        HistoricalCandle("binance", "BTCUSDT", "1d", 90000.0 + i * 100, t0 + timedelta(days=i))
        for i in range(5)
    ]
    eth_candles = [
        HistoricalCandle("binance", "ETHUSDT", "1d", 3000.0 + i * 10, t0 + timedelta(days=i))
        for i in range(5)
    ]
    repo.save_candles(btc_candles)
    repo.save_candles(eth_candles)

    assert repo.count_candles("BTCUSDT") == 5
    assert len(repo.get_recent_baseline_prices("BTCUSDT", limit=3)) == 3

    xs, ys = repo.get_aligned_candle_prices("BTCUSDT", "ETHUSDT")
    assert len(xs) == 5
    assert len(ys) == 5

    repo.save_price(PriceTick("binance", "BTCUSDT", 95000.0, 1.5, 94000.0, 96000.0, t0))
    repo.save_correlation(CorrelationResult("BTCUSDT", "ETHUSDT", 0.99, "strong correlation", t0))
    repo.save_anomaly(AnomalyResult("BTCUSDT", 95000.0, 90200.0, 158.11, 30.3, True, t0))
