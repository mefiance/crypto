from collections.abc import Iterator
from contextlib import contextmanager
from typing import Protocol

import psycopg

from app.models import AnomalyResult, CorrelationResult, HistoricalCandle, PriceTick


class StorageRepository(Protocol):
    """Database contract so DuckDB can be swapped for PostgreSQL in Phase 3."""

    def init_db(self) -> None: ...
    def save_price(self, tick: PriceTick) -> None: ...
    def save_candles(self, candles: list[HistoricalCandle]) -> None: ...
    def count_candles(self, symbol: str, exchange: str = "binance", interval: str = "1d") -> int: ...
    def get_recent_baseline_prices(
        self,
        symbol: str,
        limit: int = 30,
        exchange: str = "binance",
        interval: str = "1d",
    ) -> list[float]: ...
    def get_aligned_candle_prices(
        self,
        symbol1: str,
        symbol2: str,
        exchange: str = "binance",
        interval: str = "1d",
    ) -> tuple[list[float], list[float]]: ...
    def save_correlation(self, result: CorrelationResult) -> None: ...
    def save_anomaly(self, result: AnomalyResult) -> None: ...


class PostgresStorage:
    """Postgres-backed repository. Only this module touches Postgres or SQL."""

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    @contextmanager
    def _connect(self) -> Iterator[psycopg.Connection]:
        with psycopg.connect(self.database_url) as conn:
            yield conn

    def init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS prices (
                    timestamp TIMESTAMP,
                    exchange VARCHAR,
                    symbol VARCHAR,
                    price FLOAT
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS candles (
                    timestamp TIMESTAMP,
                    exchange VARCHAR,
                    symbol VARCHAR,
                    interval VARCHAR,
                    price DOUBLE PRECISION
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS correlations (
                    timestamp TIMESTAMP,
                    symbol1 VARCHAR,
                    symbol2 VARCHAR,
                    correlation FLOAT,
                    meaning VARCHAR
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS anomalies (
                    timestamp TIMESTAMP,
                    symbol VARCHAR,
                    price FLOAT,
                    deviation FLOAT,
                    status VARCHAR
                )
                """
            )

    def save_price(self, tick: PriceTick) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO prices (timestamp, exchange, symbol, price) VALUES (%s, %s, %s, %s)",
                [tick.timestamp.replace(tzinfo=None), tick.exchange, tick.symbol, tick.price],
            )

    def save_candles(self, candles: list[HistoricalCandle]) -> None:
        if not candles:
            return
        rows = [
            (c.timestamp.replace(tzinfo=None), c.exchange, c.symbol, c.interval, c.price)
            for c in candles
        ]
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.executemany(
                "INSERT INTO candles (timestamp, exchange, symbol, interval, price) VALUES (%s, %s, %s, %s, %s)",
                rows,
                )

    def count_candles(self, symbol: str, exchange: str = "binance", interval: str = "1d") -> int:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) FROM candles WHERE symbol = %s AND exchange = %s AND interval = %s",
                [symbol, exchange, interval],
            ).fetchone()
            return int(row[0]) if row is not None else 0

    def get_recent_baseline_prices(
        self,
        symbol: str,
        limit: int = 30,
        exchange: str = "binance",
        interval: str = "1d",
    ) -> list[float]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT price
                FROM candles
                WHERE symbol = %s AND exchange = %s AND interval = %s
                ORDER BY timestamp DESC
                LIMIT %s
                """,
                [symbol, exchange, interval, limit],
            ).fetchall()
            if rows:
                return [float(r[0]) for r in rows]

            # Fallback to live prices table if historical candles have not been seeded yet.
            fallback_rows = conn.execute(
                """
                SELECT price
                FROM prices
                WHERE symbol = %s AND exchange = %s
                ORDER BY timestamp DESC
                LIMIT %s
                """,
                [symbol, exchange, limit],
            ).fetchall()
            return [float(r[0]) for r in fallback_rows]

    def get_aligned_candle_prices(
        self,
        symbol1: str,
        symbol2: str,
        exchange: str = "binance",
        interval: str = "1d",
    ) -> tuple[list[float], list[float]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT a.price, b.price
                FROM candles a
                JOIN candles b
                  ON a.timestamp = b.timestamp
                 AND a.exchange = b.exchange
                 AND a.interval = b.interval
                WHERE a.symbol = %s
                  AND b.symbol = %s
                  AND a.exchange = %s
                  AND a.interval = %s
                ORDER BY a.timestamp ASC
                """,
                [symbol1, symbol2, exchange, interval],
            ).fetchall()
            if rows:
                return [float(r[0]) for r in rows], [float(r[1]) for r in rows]

            fallback_rows = conn.execute(
                """
                SELECT a.price, b.price
                FROM prices a
                JOIN prices b
                  ON a.timestamp = b.timestamp
                 AND a.exchange = b.exchange
                WHERE a.symbol = %s
                  AND b.symbol = %s
                  AND a.exchange = %s
                ORDER BY a.timestamp ASC
                """,
                [symbol1, symbol2, exchange],
            ).fetchall()
            return [float(r[0]) for r in fallback_rows], [float(r[1]) for r in fallback_rows]

    def save_correlation(self, result: CorrelationResult) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO correlations (timestamp, symbol1, symbol2, correlation, meaning)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    result.timestamp.replace(tzinfo=None),
                    result.symbol1,
                    result.symbol2,
                    result.correlation,
                    result.meaning,
                ],
            )

    def save_anomaly(self, result: AnomalyResult) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO anomalies (timestamp, symbol, price, deviation, status)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    result.timestamp.replace(tzinfo=None),
                    result.symbol,
                    result.price,
                    result.deviation,
                    result.status,
                ],
            )
