import duckdb
from config import DB_FILE, SYMBOLS
from database import save_correlation, save_anomaly
from plyer import notification

def fsv(value):
    return f"{float(value):.2f}"

def compare_prices(binance, bybit):
    print(" --- Price Comparison ---")
    for symbol in SYMBOLS:
        if symbol in binance and symbol in bybit:
            b_price = float(binance[symbol]["price"])
            by_price = float(bybit[symbol]["price"])
            diff = abs(b_price - by_price)
            diff_pct = (diff / b_price) * 100
            print(f"{symbol}: Binance ${fsv(b_price)} | Bybit ${fsv(by_price)} | Diff: ${fsv(diff)} ({fsv(diff_pct)}%)")

def correlation_analysis():
    conn = duckdb.connect(DB_FILE)
    print(" --- Correlation Analysis ---")
    pairs = [("BTCUSDT", "ETHUSDT"), ("BTCUSDT", "SOLUSDT"), ("ETHUSDT", "SOLUSDT")]
    for sym1, sym2 in pairs:
        result = conn.execute("""
            SELECT corr(a.price, b.price)
            FROM prices a
            JOIN prices b ON a.timestamp = b.timestamp
            WHERE a.symbol = ? AND b.symbol = ?
            AND a.exchange = 'binance'
            AND b.exchange = 'binance'
        """, [sym1, sym2]).fetchone()[0]
        if result is not None:
            if abs(result) > 0.8:
                meaning = "strong correlation"
            elif abs(result) > 0.5:
                meaning = "moderate correlation"
            else:
                meaning = "weak correlation"
            print(f"{sym1} vs {sym2}: {fsv(result)} — {meaning}")
            save_correlation(sym1, sym2, result, meaning)
    conn.close()

def detect_anomalies():
    conn = duckdb.connect(DB_FILE)
    print(" --- Anomaly Detection ---")
    for symbol in SYMBOLS:
        result = conn.execute("""
            SELECT
                AVG(price) as avg_price,
                STDDEV(price) as std_price,
                MAX(price) as latest_price
            FROM (
                SELECT price FROM prices
                WHERE symbol = ? AND exchange = 'binance'
                ORDER BY timestamp DESC
                LIMIT 30
            )
        """, [symbol]).fetchone()

        if result and result[1] is not None:
            avg, std, latest = result
            deviation = abs(latest - avg) / std
            if deviation > 2:
                print(f"{symbol}: ANOMALY DETECTED — {fsv(deviation)} standard deviations from 30 day average")
                save_anomaly(symbol, latest, deviation, "ANOMALY!!!")
            else:
                print(f"{symbol}: Normal — {fsv(deviation)} standard deviations from 30 day average")
                save_anomaly(symbol, latest, deviation, "normal")
    conn.close()

    if deviation > 2:
        print(f"{symbol}: ANOMALY DETECTED — {fsv(deviation)} standard deviations from 30 day average")
        save_anomaly(symbol, latest, deviation, "ANOMALY")
        notification.notify(
            title=f"Crypto Anomaly — {symbol}",
            message=f"Price ${fsv(latest)} is {fsv(deviation)} standard deviations from average",
            timeout=10
        )