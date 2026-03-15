import duckdb
import matplotlib.pyplot as plt
from config import DB_FILE, SYMBOLS

def update_chart():
    plt.clf()
    for symbol in SYMBOLS:
        conn = duckdb.connect(DB_FILE)
        rows = conn.execute(
            "SELECT timestamp, price FROM prices WHERE symbol = ? AND exchange = 'binance' ORDER BY timestamp",
            [symbol]
        ).fetchall()
        conn.close()

        times = [row[0] for row in rows]
        prices = [row[1] for row in rows]
        plt.plot(times, prices, label=symbol)

    plt.legend(loc="upper left")
    plt.title("Crypto Prices — All Time")
    plt.xlabel("Time")
    plt.ylabel("Price (USDT)")
    plt.gcf().autofmt_xdate()
    plt.pause(0.1)
    plt.show(block=False)