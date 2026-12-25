from app.validate import validate_price


def test_valid_price_passes() -> None:
    assert validate_price("BTCUSDT", 95000.0, 2.5)
    assert validate_price("ETHUSDT", 3200.0, -12.0)


def test_non_positive_or_none_price_rejected() -> None:
    assert not validate_price("BTCUSDT", None, 1.0)
    assert not validate_price("BTCUSDT", 0.0, 1.0)
    assert not validate_price("BTCUSDT", -100.0, 1.0)


def test_excessive_24h_change_rejected() -> None:
    assert not validate_price("SOLUSDT", 180.0, 55.0)
    assert not validate_price("SOLUSDT", 180.0, -60.0)
