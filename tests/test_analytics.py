from datetime import datetime, timezone

import pytest

from app.analytics import (
    build_correlation_result,
    compare_prices,
    detect_price_anomaly,
    pearson_correlation,
)
from app.models import PriceTick


def test_compare_prices_computes_spread() -> None:
    now = datetime.now(timezone.utc)
    binance = {
        "BTCUSDT": PriceTick("binance", "BTCUSDT", 100000.0, 1.0, 99000.0, 101000.0, now)
    }
    bybit = {
        "BTCUSDT": PriceTick("bybit", "BTCUSDT", 100100.0, 1.1, 99000.0, 101100.0, now)
    }
    results = compare_prices(binance, bybit, ["BTCUSDT"])
    assert len(results) == 1
    assert results[0].spread_abs == pytest.approx(100.0)
    assert results[0].spread_pct == pytest.approx(0.1)


def test_pearson_correlation_and_classification() -> None:
    assert pearson_correlation([1.0, 2.0, 3.0], [2.0, 4.0, 6.0]) == pytest.approx(1.0)
    assert pearson_correlation([5.0, 5.0, 5.0], [1.0, 2.0, 3.0]) is None

    res = build_correlation_result("BTCUSDT", "ETHUSDT", [10.0, 20.0, 30.0], [15.0, 30.0, 45.0])
    assert res is not None
    assert res.meaning == "strong correlation"


def test_detect_price_anomaly_uses_latest_price_not_max() -> None:
    # Baseline hovers around 100 except one old spike at 150.
    # A latest price of 100 must NOT be flagged as an anomaly (fixing old MAX(price) bug).
    baseline = [100.0] * 29 + [150.0]
    normal = detect_price_anomaly("SOLUSDT", baseline, latest_price=100.0, z_threshold=2.0)
    assert normal is not None
    assert not normal.is_anomaly

    spike = detect_price_anomaly("SOLUSDT", baseline, latest_price=160.0, z_threshold=2.0)
    assert spike is not None
    assert spike.is_anomaly
