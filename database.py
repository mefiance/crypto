import duckdb
from datetime import datetime
import requests
from config import DB_FILE

def init_db():
    conn = duckdb.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS prices (
            timestamp TIMESTAMP,
            exchange VARCHAR,
            symbol VARCHAR,
            price FLOAT
        )
    """)
    conn.execute("""
                 CREATE TABLE IF NOT EXISTS correlations
                 (
                     timestamp
                     TIMESTAMP,
                     symbol1
                     VARCHAR,
                     symbol2
                     VARCHAR,
                     correlation
                     FLOAT,
                     meaning
                     VARCHAR
                 )
                 """)

    conn.execute("""
                 CREATE TABLE IF NOT EXISTS anomalies
                 (
                     timestamp
                     TIMESTAMP,
                     symbol
                     VARCHAR,
                     price
                     FLOAT,
                     deviation
                     FLOAT,
                     status
                     VARCHAR
                 )
                 """)
    conn.close()

def save_price(exchange, symbol, price):
    conn = duckdb.connect(DB_FILE)
    conn.execute("INSERT INTO prices VALUES (NOW(),?,?,?)", [exchange, symbol, price])
    conn.close()

def save_correlation(symbol1, symbol2, correlation, meaning):
    conn = duckdb.connect(DB_FILE)
    conn.execute("INSERT INTO correlations VALUES (NOW(),?,?,?,?)",
                 [symbol1, symbol2, correlation, meaning])
    conn.close()

def save_anomaly(symbol, price, deviation, status):
    conn = duckdb.connect(DB_FILE)
    conn.execute("INSERT INTO anomalies VALUES (NOW(),?,?,?,?)",
                 [symbol, price, deviation, status])
    conn.close()

def fetch_history(symbol, interval="1d"):
    conn = duckdb.connect(DB_FILE)
    result = conn.execute(
        "SELECT COUNT(*) FROM prices WHERE symbol = ? AND exchange = 'binance'",
        [symbol]).fetchone()[0]
    conn.close()

    if result > 0:
        print(f"Historical data for {symbol} already loaded, skipping...")
        return

    print(f"Fetching historical data for {symbol}...")
    response = requests.get(
        "https://api.binance.com/api/v3/klines",
        params={"symbol": symbol, "interval": interval, "limit": 1000}
    )
    klines = response.json()
    conn = duckdb.connect(DB_FILE)
    for k in klines:
        timestamp = datetime.fromtimestamp(k[0] / 1000)
        price = float(k[4])
        conn.execute("INSERT INTO prices VALUES (?, 'binance', ?, ?)", [timestamp, symbol, price])
    conn.close()
    print(f"Loaded {len(klines)} rows for {symbol}")

