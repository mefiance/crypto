import time
import requests
from config import SYMBOLS
from validate import validate_price

def fetch_with_retry(url, params=None, retries=3, delay=2):
    for attempt in range(retries):
        try:
            response = requests.get(url, params=params, timeout=5)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Request failed (attempt {attempt + 1}/{retries}): {e}")
            if attempt < retries - 1:
                time.sleep(delay)
    return None

def get_binance_price(symbols):
    prices = {}
    for symbol in symbols:
        data = fetch_with_retry(f'https://api.binance.com/api/v3/ticker/24hr?symbol={symbol}')
        if data is None:
            continue
        price = float(data["lastPrice"])
        change = data["priceChangePercent"]
        if not validate_price(symbol, price, change):
            continue
        prices[symbol] = {
            "price": data["lastPrice"],
            "change": data["priceChangePercent"],
            "low": data["lowPrice"],
            "high": data["highPrice"]
        }
    return prices

def get_bybit_price(symbols):
    prices = {}
    for symbol in symbols:
        data = fetch_with_retry(f'https://api.bybit.com/v5/market/tickers?category=spot&symbol={symbol}')
        if data is None:
            continue
        if data["retCode"] == 0:
            ticker = data["result"]["list"][0]
            price = float(ticker["lastPrice"])
            change = ticker["price24hPcnt"]
            if not validate_price(symbol, price, change):
                continue
            prices[symbol] = {
                "price": ticker["lastPrice"],
                "change": ticker["price24hPcnt"],
                "low": ticker["lowPrice24h"],
                "high": ticker["highPrice24h"]
            }
    return prices