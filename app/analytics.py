from datetime import datetime, timezone
import math
import statistics

from app.models import AnomalyResult, CorrelationResult, PriceComparison, PriceTick


def format_value(value: float | str) -> str:
    return f"{float(value):.2f}"


def compare_prices(
    binance_ticks: dict[str, PriceTick],
    bybit_ticks: dict[str, PriceTick],
    symbols: list[str],
) -> list[PriceComparison]:
    comparisons: list[PriceComparison] = []
    for symbol in symbols:
        if symbol in binance_ticks and symbol in bybit_ticks:
            b_price = binance_ticks[symbol].price
            by_price = bybit_ticks[symbol].price
            spread_abs = abs(b_price - by_price)
            spread_pct = (spread_abs / b_price) * 100.0 if b_price > 0 else 0.0
            comparisons.append(
                PriceComparison(
                    symbol=symbol,
                    binance_price=b_price,
                    bybit_price=by_price,
                    spread_abs=spread_abs,
                    spread_pct=spread_pct,
                )
            )
    return comparisons


def pearson_correlation(xs: list[float], ys: list[float]) -> float | None:
    """Compute Pearson correlation coefficient in pure Python without SQL dependencies."""
    if len(xs) != len(ys) or len(xs) < 2:
        return None
    mean_x = statistics.fmean(xs)
    mean_y = statistics.fmean(ys)
    num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    den_x = sum((x - mean_x) ** 2 for x in xs)
    den_y = sum((y - mean_y) ** 2 for y in ys)
    denominator = math.sqrt(den_x * den_y)
    if denominator == 0.0:
        return None
    return max(-1.0, min(1.0, num / denominator))


def classify_correlation(corr: float) -> str:
    abs_corr = abs(corr)
    if abs_corr > 0.8:
        return "strong correlation"
    if abs_corr > 0.5:
        return "moderate correlation"
    return "weak correlation"


def build_correlation_result(
    symbol1: str,
    symbol2: str,
    xs: list[float],
    ys: list[float],
    now: datetime | None = None,
) -> CorrelationResult | None:
    corr = pearson_correlation(xs, ys)
    if corr is None:
        return None
    return CorrelationResult(
        symbol1=symbol1,
        symbol2=symbol2,
        correlation=corr,
        meaning=classify_correlation(corr),
        timestamp=now or datetime.now(timezone.utc),
    )


def detect_price_anomaly(
    symbol: str,
    baseline_prices: list[float],
    latest_price: float,
    z_threshold: float = 2.0,
    now: datetime | None = None,
) -> AnomalyResult | None:
    """Compute Z-score of the actual latest price against the rolling baseline window."""
    if len(baseline_prices) < 2:
        return None
    baseline_mean = statistics.fmean(baseline_prices)
    baseline_std = statistics.stdev(baseline_prices)
    if baseline_std == 0.0:
        return None
    deviation = abs(latest_price - baseline_mean) / baseline_std
    return AnomalyResult(
        symbol=symbol,
        price=latest_price,
        baseline_mean=baseline_mean,
        baseline_std=baseline_std,
        deviation=deviation,
        is_anomaly=deviation > z_threshold,
        timestamp=now or datetime.now(timezone.utc),
    )
