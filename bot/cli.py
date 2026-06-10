@'
"""
cli.py
"""

import argparse
import os
import sys
from decimal import Decimal

from bot import BinanceClient, place_order, validate_all
from bot.logging_config import get_logger, LOG_FILE

logger = get_logger(__name__)

GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

def _c(text, colour):
    if sys.stdout.isatty():
        return f"{colour}{text}{RESET}"
    return text

def _load_credentials():
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
    if not api_key or not api_secret:
        print(_c("✖  Missing credentials.", RED))
        print("\nSet environment variables before running:")
        print("  $env:BINANCE_API_KEY='your_key'")
        print("  $env:BINANCE_API_SECRET='your_secret'")
        sys.exit(1)
    return api_key, api_secret

def _print_separator(char="─", width=60):
    print(_c(char * width, CYAN))

def _print_order_summary(params):
    _print_separator()
    print(_c("  ORDER REQUEST SUMMARY", BOLD))
    _print_separator()
    rows = [
        ("Symbol",   params["symbol"]),
        ("Side",     params["side"]),
        ("Type",     params["order_type"]),
        ("Quantity", str(params["quantity"])),
    ]
    if params.get("price"):
        rows.append(("Limit Price", str(params["price"])))
    if params.get("stop_price"):
        rows.append(("Stop Price", str(params["stop_price"])))
    for label, value in rows:
        print(f"  {_c(label + ':', YELLOW):<28} {value}")
    _print_separator()
    print()

def _print_order_result(result):
    if not result["success"]:
        print()
        print(_c("✖  ORDER FAILED", RED))
        print(f"   {result['error']}")
        print()
        return
    order = result["order"]
    _print_separator()
    print(_c("  ORDER RESPONSE", BOLD))
    _print_separator()
    rows = [
        ("Order ID",     str(order["order_id"])),
        ("Status",       order["status"]),
        ("Symbol",       order["symbol"]),
        ("Side",         order["side"]),
        ("Type",         order["type"]),
        ("Quantity",     order["quantity"]),
        ("Executed Qty", order["executed_qty"]),
        ("Avg Price",    order["avg_price"] or "—"),
        ("Limit Price",  order["price"] or "—"),
        ("Stop Price",   order["stop_price"] or "—"),
    ]
    for label, value in rows:
        print(f"  {_c(label + ':', YELLOW):<28} {value}")
    _print_separator()
    print()
    status = order["status"]
    if status in ("FILLED", "NEW", "PARTIALLY_FILLED"):
        print(_c(f"  ✔  Order accepted by exchange  (status: {status})", GREEN))
    else:
        print(_c(f"  ⚠  Unexpected status: {status}", YELLOW))
    print()
    print(f"  Full log written to: {LOG_FILE}")
    print()

def cmd_place(args):
    try:
        params = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.qty,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValueError as exc:
        print(_c(f"\n✖  Validation error: {exc}\n", RED))
        sys.exit(1)
    _print_order_summary(params)
    api_key, api_secret = _load_credentials()
    client = BinanceClient(api_key=api_key, api_secret=api_secret)
    result = place_order(
        client=client,
        symbol=params["symbol"],
        side=params["side"],
        order_type=params["order_type"],
        quantity=params["quantity"],
        price=params.get("price"),
        stop_price=params.get("stop_price"),
    )
    _print_order_result(result)
    sys.exit(0 if result["success"] else 1)

def cmd_ping(args):
    api_key, api_secret = _load_credentials()
    client = BinanceClient(api_key=api_key, api_secret=api_secret)
    try:
        ts = client.get_server_time()
        print(_c(f"\n✔  Connected to Binance Futures Testnet", GREEN))
        print(f"   Server time: {ts}\n")
    except Exception as exc:
        print(_c(f"\n✖  Could not connect: {exc}\n", RED))
        sys.exit(1)

def cmd_orders(args):
    api_key, api_secret = _load_credentials()
    client = BinanceClient(api_key=api_key, api_secret=api_secret)
    try:
        orders = client.get_open_orders(symbol=args.symbol or None)
        if not orders:
            print("\n  No open orders.\n")
            return
        _print_separator()
        print(_c(f"  OPEN ORDERS ({len(orders)})", BOLD))
        _print_separator()
        for o in orders:
            print(f"  {o['orderId']}  {o['symbol']}  {o['side']}  {o['type']}  qty={o['origQty']}  status={o['status']}")
        _print_separator()
        print()
    except Exception as exc:
        print(_c(f"\n✖  {exc}\n", RED))
        sys.exit(1)

def build_parser():
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet trading bot",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    place_p = sub.add_parser("place", help="Place a new order")
    place_p.add_argument("--symbol",     required=True)
    place_p.add_argument("--side",       required=True, choices=["BUY", "SELL"])
    place_p.add_argument("--type",       required=True, choices=["MARKET", "LIMIT", "STOP_MARKET"], dest="type")
    place_p.add_argument("--qty",        required=True)
    place_p.add_argument("--price",      default=None)
    place_p.add_argument("--stop-price", default=None, dest="stop_price")
    place_p.set_defaults(func=cmd_place)

    ping_p = sub.add_parser("ping", help="Test connectivity")
    ping_p.set_defaults(func=cmd_ping)

    orders_p = sub.add_parser("orders", help="List open orders")
    orders_p.add_argument("--symbol", default=None)
    orders_p.set_defaults(func=cmd_orders)

    return parser

def main():
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
'@ | Out-File -FilePath cli.py -Encoding utf8