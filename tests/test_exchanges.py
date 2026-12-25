from typing import Any

from app.exchanges import get_binance_prices, get_bybit_prices


class FakeResponse:
    def __init__(self, payload: Any) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> Any:
        return self._payload


class FakeSession:
    def __init__(self, payload: Any) -> None:
        self._payload = payload

    def get(self, url: str, params: dict[str, Any] | None = None, timeout: int = 5) -> FakeResponse:
        return FakeResponse(self._payload)


def test_bybit_scales_decimal_ratio_to_percentage() -> None:
    session = FakeSession(
        {
            "retCode": 0,
            "result": {
                "list": [
                    {
                        "lastPrice": "95000.50",
                        "price24hPcnt": "0.025",
                        "lowPrice24h": "93000.00",
                        "highPrice24h": "96000.00",
                    }
                ]
            },
        }
    )
    ticks = get_bybit_prices(["BTCUSDT"], session=session)  # type: ignore[arg-type]
    assert "BTCUSDT" in ticks
    assert ticks["BTCUSDT"].change_24h_pct == 2.5


def test_bybit_rejects_excessive_decimal_change_after_scaling() -> None:
    # 0.75 == 75%, which used to slip past the >50% check before scaling by 100.
    session = FakeSession(
        {
            "retCode": 0,
            "result": {
                "list": [
                    {
                        "lastPrice": "95000.50",
                        "price24hPcnt": "0.75",
                        "lowPrice24h": "50000.00",
                        "highPrice24h": "96000.00",
                    }
                ]
            },
        }
    )
    ticks = get_bybit_prices(["BTCUSDT"], session=session)  # type: ignore[arg-type]
    assert "BTCUSDT" not in ticks


def test_binance_parses_price_tick() -> None:
    session = FakeSession(
        {
            "lastPrice": "3400.00",
            "priceChangePercent": "-1.50",
            "lowPrice": "3300.00",
            "highPrice": "3500.00",
        }
    )
    ticks = get_binance_prices(["ETHUSDT"], session=session)  # type: ignore[arg-type]
    assert ticks["ETHUSDT"].price == 3400.0
    assert ticks["ETHUSDT"].change_24h_pct == -1.5
