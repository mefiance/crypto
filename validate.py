def validate_price(symbol, price, change):
    if price is None or price <= 0:
        print(f"Invalid price for {symbol}: {price}")
        return False
    if abs(float(change)) > 50:
        print(f"Suspicious price change for {symbol}: {change}%")
        return False
    return True