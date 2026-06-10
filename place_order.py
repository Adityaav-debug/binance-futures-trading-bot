import argparse, hashlib, hmac, logging, os, sys, time
from decimal import Decimal
from urllib.parse import urlencode
import requests

os.makedirs("logs", exist_ok=True)
fmt = logging.Formatter("%(asctime)s | %(levelname)-8s | %(message)s", "%Y-%m-%d %H:%M:%S")
logger = logging.getLogger("trading_bot")
logger.setLevel(logging.DEBUG)
ch = logging.StreamHandler()
ch.setLevel(logging.INFO)
ch.setFormatter(fmt)
fh = logging.FileHandler("logs/trading_bot.log", encoding="utf-8")
fh.setLevel(logging.DEBUG)
fh.setFormatter(fmt)
logger.addHandler(ch)
logger.addHandler(fh)

BASE_URL = "https://testnet.binancefuture.com"

def load_env():
    if os.path.exists(".env"):
        for line in open(".env"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

def get_credentials():
    load_env()
    key = os.getenv("BINANCE_API_KEY", "").strip()
    secret = os.getenv("BINANCE_API_SECRET", "").strip()
    if not key or not secret:
        print("Missing credentials. Add BINANCE_API_KEY and BINANCE_API_SECRET to .env")
        sys.exit(1)
    return key, secret

def signed_request(method, endpoint, params, api_key, api_secret):
    params["timestamp"] = int(time.time() * 1000)
    params["recvWindow"] = 5000
    qs = urlencode(params)
    sig = hmac.new(api_secret.encode(), qs.encode(), hashlib.sha256).hexdigest()
    params["signature"] = sig
    url = BASE_URL + endpoint
    headers = {"X-MBX-APIKEY": api_key}
    logger.debug("REQUEST %s %s", method, endpoint)
    try:
        if method == "POST":
            r = requests.post(url, data=params, headers=headers, timeout=10)
        else:
            r = requests.get(url, params=params, headers=headers, timeout=10)
    except requests.exceptions.ConnectionError as e:
        return None, f"Network error: {e}"
    except requests.exceptions.Timeout:
        return None, "Request timed out"
    logger.debug("RESPONSE %s | %s", r.status_code, r.text[:600])
    if not r.ok:
        try:
            err = r.json()
        except Exception:
            err = {}
        msg = f"Binance error {err.get('code', 0)}: {err.get('msg', r.text)}"
        logger.error(msg)
        return None, msg
    return r.json(), None

def sep():
    print("-" * 60)

def print_summary(symbol, side, order_type, qty, price, stop_price):
    sep()
    print("  ORDER REQUEST SUMMARY")
    sep()
    print(f"  Symbol:     {symbol}")
    print(f"  Side:       {side}")
    print(f"  Type:       {order_type}")
    print(f"  Quantity:   {qty}")
    if price:
        print(f"  Price:      {price}")
    if stop_price:
        print(f"  Stop Price: {stop_price}")
    sep()
    print()

def print_result(data):
    sep()
    print("  ORDER RESPONSE")
    sep()
    print(f"  Order ID:     {data.get('orderId', '-')}")
    print(f"  Status:       {data.get('status', '-')}")
    print(f"  Symbol:       {data.get('symbol', '-')}")
    print(f"  Side:         {data.get('side', '-')}")
    print(f"  Type:         {data.get('type', '-')}")
    print(f"  Quantity:     {data.get('origQty', '-')}")
    print(f"  Executed:     {data.get('executedQty', '-')}")
    print(f"  Avg Price:    {data.get('avgPrice') or '-'}")
    print(f"  Limit Price:  {data.get('price') or '-'}")
    print(f"  Stop Price:   {data.get('stopPrice') or '-'}")
    sep()
    print()
    status = data.get("status", "")
    if status in ("FILLED", "NEW", "PARTIALLY_FILLED"):
        print(f"  ORDER ACCEPTED (status: {status})")
    else:
        print(f"  Unexpected status: {status}")
    print(f"\n  Log: logs/trading_bot.log\n")

def validate(symbol, side, order_type, qty, price, stop_price):
    symbol = symbol.strip().upper()
    side = side.strip().upper()
    order_type = order_type.strip().upper()
    if side not in ("BUY", "SELL"):
        raise ValueError(f"Side must be BUY or SELL, got '{side}'")
    if order_type not in ("MARKET", "LIMIT", "STOP_MARKET"):
        raise ValueError(f"Type must be MARKET, LIMIT, or STOP_MARKET, got '{order_type}'")
    qty = Decimal(str(qty))
    if qty <= 0:
        raise ValueError("Quantity must be greater than 0")
    price_d = None
    if order_type == "LIMIT":
        if price is None:
            raise ValueError("--price is required for LIMIT orders")
        price_d = Decimal(str(price))
    elif price is not None:
        raise ValueError("--price should not be used with MARKET orders")
    stop_d = None
    if order_type == "STOP_MARKET":
        if stop_price is None:
            raise ValueError("--stop-price is required for STOP_MARKET orders")
        stop_d = Decimal(str(stop_price))
    return symbol, side, order_type, qty, price_d, stop_d

def cmd_ping(args):
    key, secret = get_credentials()
    data, err = signed_request("GET", "/fapi/v1/time", {}, key, secret)
    if err:
        print(f"FAILED: {err}")
        sys.exit(1)
    print(f"\nConnected to Binance Futures Testnet")
    print(f"Server time: {data['serverTime']}\n")

def cmd_place(args):
    try:
        symbol, side, order_type, qty, price, stop_price = validate(
            args.symbol, args.side, args.type, args.qty, args.price, args.stop_price)
    except ValueError as e:
        print(f"\nValidation error: {e}\n")
        sys.exit(1)
    print_summary(symbol, side, order_type, qty, price, stop_price)
    key, secret = get_credentials()
    params = {"symbol": symbol, "side": side, "type": order_type, "quantity": str(qty)}
    if order_type == "LIMIT":
        params["price"] = str(price)
        params["timeInForce"] = "GTC"
    if order_type == "STOP_MARKET":
        params["stopPrice"] = str(stop_price)
    logger.info("Placing %s %s %s qty=%s", side, order_type, symbol, qty)
    data, err = signed_request("POST", "/fapi/v1/order", params, key, secret)
    if err:
        print(f"\nOrder failed: {err}\n")
        logger.error("Order failed: %s", err)
        sys.exit(1)
    logger.info("Order success | orderId=%s status=%s", data.get("orderId"), data.get("status"))
    print_result(data)

def cmd_orders(args):
    key, secret = get_credentials()
    params = {}
    if args.symbol:
        params["symbol"] = args.symbol.upper()
    data, err = signed_request("GET", "/fapi/v1/openOrders", params, key, secret)
    if err:
        print(f"Failed: {err}")
        sys.exit(1)
    if not data:
        print("\nNo open orders.\n")
        return
    sep()
    print(f"  OPEN ORDERS ({len(data)})")
    sep()
    for o in data:
        print(f"  {o['orderId']}  {o['symbol']}  {o['side']}  {o['type']}  qty={o['origQty']}  status={o['status']}")
    sep()
    print()

def main():
    parser = argparse.ArgumentParser(description="Binance Futures Testnet - Direct Order Placement")
    sub = parser.add_subparsers(dest="command", required=True)

    ping_p = sub.add_parser("ping", help="Test connection")
    ping_p.set_defaults(func=cmd_ping)

    place_p = sub.add_parser("place", help="Place an order")
    place_p.add_argument("--symbol", required=True, help="e.g. BTCUSDT")
    place_p.add_argument("--side", required=True, choices=["BUY", "SELL"])
    place_p.add_argument("--type", required=True, choices=["MARKET", "LIMIT", "STOP_MARKET"], dest="type")
    place_p.add_argument("--qty", required=True, help="Quantity")
    place_p.add_argument("--price", default=None, help="Limit price (LIMIT only)")
    place_p.add_argument("--stop-price", default=None, dest="stop_price", help="Stop price (STOP_MARKET only)")
    place_p.set_defaults(func=cmd_place)

    orders_p = sub.add_parser("orders", help="List open orders")
    orders_p.add_argument("--symbol", default=None)
    orders_p.set_defaults(func=cmd_orders)

    # Temporary: test ccxt Exchange wrapper
    test_bal_p = sub.add_parser("test-balance", help="[TEMP] Test Exchange.fetch_balance()")
    test_bal_p.set_defaults(func=cmd_test_balance)

    args = parser.parse_args()
    args.func(args)


def cmd_test_balance(args):
    """Temporary test: use the bot.exchange.Exchange class to fetch balance."""
    from bot.exchange import Exchange
    exchange = Exchange()
    print(exchange.fetch_balance())


if __name__ == "__main__":
    main()
