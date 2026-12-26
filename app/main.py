from itertools import combinations
import logging
import time

import requests

from app.analytics import (
    build_correlation_result,
    compare_prices,
    detect_price_anomaly,
    format_value,
)
from app.config import Settings, settings
from app.exchanges import fetch_binance_history, get_binance_prices, get_bybit_prices
from app.storage import PostgresStorage, StorageRepository

logger = logging.getLogger(__name__)


def seed_historical_data(
    repo: StorageRepository,
    cfg: Settings,
    session: requests.Session | None = None,
) -> None:
    for symbol in cfg.symbols:
        existing = repo.count_candles(symbol, exchange="binance", interval=cfg.historical_interval)
        if existing > 0:
            logger.info("Historical candles for %s already loaded (%d rows), skipping.", symbol, existing)
            continue
        logger.info("Fetching historical candles for %s (%s)...", symbol, cfg.historical_interval)
        candles = fetch_binance_history(symbol, interval=cfg.historical_interval, session=session)
        repo.save_candles(candles)
        logger.info("Loaded %d historical candles for %s.", len(candles), symbol)


def run_cycle(
    repo: StorageRepository,
    cfg: Settings,
    session: requests.Session | None = None,
) -> dict[str, list[dict]]:
    print(" --- Binance Prices ---")
    binance_ticks = get_binance_prices(
        cfg.symbols,
        max_change_pct=cfg.max_24h_change_pct,
        session=session,
    )
    for symbol, tick in binance_ticks.items():
        print(
            f"{symbol}: Price: {format_value(tick.price)}, "
            f"Change: {format_value(tick.change_24h_pct)}%, "
            f"Low: {format_value(tick.low_24h)}, High: {format_value(tick.high_24h)}"
        )
        repo.save_price(tick)

    print(" --- Bybit Prices ---")
    bybit_ticks = get_bybit_prices(
        cfg.symbols,
        max_change_pct=cfg.max_24h_change_pct,
        session=session,
    )
    for symbol, tick in bybit_ticks.items():
        print(
            f"{symbol}: Price: {format_value(tick.price)}, "
            f"Change: {format_value(tick.change_24h_pct)}%, "
            f"Low: {format_value(tick.low_24h)}, High: {format_value(tick.high_24h)}"
        )
        repo.save_price(tick)

    print(" --- Price Comparison ---")
    comparisons = compare_prices(binance_ticks, bybit_ticks, cfg.symbols)
    for comp in comparisons:
        print(
            f"{comp.symbol}: Binance ${format_value(comp.binance_price)} | "
            f"Bybit ${format_value(comp.bybit_price)} | "
            f"Diff: ${format_value(comp.spread_abs)} ({format_value(comp.spread_pct)}%)"
        )

    print(" --- Correlation Analysis ---")
    correlations = []
    for sym1, sym2 in combinations(cfg.symbols, 2):
        xs, ys = repo.get_aligned_candle_prices(
            sym1,
            sym2,
            exchange="binance",
            interval=cfg.historical_interval,
        )
        corr_result = build_correlation_result(sym1, sym2, xs, ys)
        if corr_result is not None:
            print(f"{sym1} vs {sym2}: {format_value(corr_result.correlation)} — {corr_result.meaning}")
            repo.save_correlation(corr_result)
            correlations.append(corr_result)

    print(" --- Anomaly Detection ---")
    anomalies = []
    for symbol in cfg.symbols:
        tick = binance_ticks.get(symbol)
        if tick is None:
            continue
        baseline = repo.get_recent_baseline_prices(
            symbol,
            limit=cfg.anomaly_window_days,
            exchange="binance",
            interval=cfg.historical_interval,
        )
        anomaly = detect_price_anomaly(
            symbol=symbol,
            baseline_prices=baseline,
            latest_price=tick.price,
            z_threshold=cfg.anomaly_z_threshold,
        )
        if anomaly is None:
            continue
        repo.save_anomaly(anomaly)
        anomalies.append(anomaly)

        if anomaly.is_anomaly:
            print(
                f"{symbol}: ANOMALY DETECTED — {format_value(anomaly.deviation)} "
                f"standard deviations from {cfg.anomaly_window_days}-period average"
            )
        else:
            print(
                f"{symbol}: Normal — {format_value(anomaly.deviation)} "
                f"standard deviations from {cfg.anomaly_window_days}-period average"
            )
    print("")
    return {
        "binance": [t.to_dict() for t in binance_ticks.values()],
        "bybit": [t.to_dict() for t in bybit_ticks.values()],
        "comparisons": [c.to_dict() for c in comparisons],
        "correlations": [r.to_dict() for r in correlations],
        "anomalies": [a.to_dict() for a in anomalies],
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    repo = PostgresStorage(settings.database_url)
    repo.init_db()

    with requests.Session() as session:
        seed_historical_data(repo, settings, session=session)
        try:
            while True:
                run_cycle(repo, settings, session=session)
                time.sleep(settings.poll_interval_seconds)
        except KeyboardInterrupt:
            logger.info("Shutting down collector.")


if __name__ == "__main__":
    main()
