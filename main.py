import time
from config import SYMBOLS
from database import init_db, save_price, fetch_history
from exchanges import get_binance_price, get_bybit_price
from analyse import compare_prices, correlation_analysis, detect_anomalies, fsv
from chart import update_chart

init_db()
for symbol in SYMBOLS:
    fetch_history(symbol)

while True:
    print(" --- Binance Prices ---")
    binance = get_binance_price(SYMBOLS)
    for symbol, data in binance.items():
        print(f"{symbol}: Price: {fsv(data['price'])}, Change: {fsv(data['change'])}%, Low: {fsv(data['low'])}, High: {fsv(data['high'])}")
        save_price("binance", symbol, float(data["price"]))

    print(" --- Bybit Prices ---")
    byb = get_bybit_price(SYMBOLS)
    for symbol, data in byb.items():
        print(f"{symbol}: Price: {fsv(data['price'])}, Change: {fsv(data['change'])}%, Low: {fsv(data['low'])}, High: {fsv(data['high'])}")
        save_price("bybit", symbol, float(data["price"]))

    compare_prices(binance, byb)
    correlation_analysis()
    detect_anomalies()
    update_chart()

    print("")
    time.sleep(5)

