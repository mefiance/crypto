import logging

logger = logging.getLogger(__name__)


def validate_price(
    symbol: str,
    price: float | None,
    change_24h_pct: float,
    max_change_pct: float = 50.0,
) -> bool:
    """Validate that a fetched ticker price and 24h percentage change look sane."""
    if price is None or price <= 0:
        logger.warning("Invalid price for %s: %s", symbol, price)
        return False
    if abs(change_24h_pct) > max_change_pct:
        logger.warning("Suspicious 24h price change for %s: %.2f%%", symbol, change_24h_pct)
        return False
    return True
