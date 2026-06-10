#!/usr/bin/env python3
"""
Trading Bot CLI
~~~~~~~~~~~~~~~
Command-line interface for the Binance trading bot.

Usage:
    python cli.py ping                          - Test API connection
    python cli.py balance                       - Show account balances
    python cli.py price [SYMBOL]                - Get current price
    python cli.py trade [SYMBOL] --strategy X   - Run trading strategy
    python cli.py history                       - Show trade history
"""

import argparse
import sys

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from bot.config import Config
from bot.exchange import Exchange
from bot.strategies import get_strategy, STRATEGIES
from bot.trader import Trader
from bot.utils import load_trade_history, format_price, format_change, format_timestamp

console = Console()


def cmd_ping(args):
    """Test API connectivity."""
    console.print("\n🔌 Testing Binance API connection...\n")

    exchange = Exchange()
    result = exchange.ping()

    if result["status"] == "connected":
        console.print(Panel(
            f"[bold green]✅ Connected to Binance[/bold green]\n\n"
            f"Server Time: {result.get('server_time', 'N/A')}\n"
            f"Status: {result.get('info', 'ok')}",
            title="Connection Test",
            border_style="green",
        ))
    else:
        console.print(Panel(
            f"[bold red]❌ Connection Failed[/bold red]\n\n"
            f"Status: {result['status']}\n"
            f"Error: {result.get('error', 'Unknown')}",
            title="Connection Test",
            border_style="red",
        ))
        sys.exit(1)


def cmd_balance(args):
    """Show account balances."""
    console.print("\n💰 Fetching account balances...\n")

    exchange = Exchange()
    try:
        balances = exchange.fetch_balance()
    except Exception as e:
        console.print(f"[red]❌ Error fetching balance: {e}[/red]")
        sys.exit(1)

    if not balances:
        console.print("[yellow]No non-zero balances found.[/yellow]")
        return

    table = Table(title="Account Balances", box=box.ROUNDED, border_style="cyan")
    table.add_column("Currency", style="bold white")
    table.add_column("Total", justify="right", style="green")
    table.add_column("Free", justify="right", style="cyan")
    table.add_column("Used", justify="right", style="yellow")

    for currency, amounts in sorted(balances.items()):
        table.add_row(
            currency,
            f"{amounts['total']:.8f}",
            f"{amounts['free']:.8f}",
            f"{amounts['used']:.8f}",
        )

    console.print(table)


def cmd_price(args):
    """Get current price for a trading pair."""
    symbol = args.symbol or Config.DEFAULT_SYMBOL
    console.print(f"\n📈 Fetching price for {symbol}...\n")

    exchange = Exchange()
    try:
        ticker = exchange.fetch_ticker(symbol)
    except Exception as e:
        console.print(f"[red]❌ Error fetching price: {e}[/red]")
        sys.exit(1)

    change_color = "green" if (ticker.get("change_pct") or 0) >= 0 else "red"

    console.print(Panel(
        f"[bold]{ticker['symbol']}[/bold]\n\n"
        f"  Last Price:  [bold white]{format_price(ticker['last'])}[/bold white]\n"
        f"  Bid:         {format_price(ticker['bid'])}\n"
        f"  Ask:         {format_price(ticker['ask'])}\n"
        f"  24h High:    [green]{format_price(ticker['high'])}[/green]\n"
        f"  24h Low:     [red]{format_price(ticker['low'])}[/red]\n"
        f"  24h Volume:  {ticker['volume']:,.2f}\n"
        f"  24h Change:  [{change_color}]{format_change(ticker.get('change_pct') or 0)}[/{change_color}]\n"
        f"  Updated:     {format_timestamp(ticker['timestamp'])}",
        title="💹 Live Price",
        border_style="cyan",
    ))


def cmd_trade(args):
    """Run a trading strategy."""
    symbol = args.symbol or Config.DEFAULT_SYMBOL
    strategy_name = args.strategy
    live = args.live

    # Validate strategy
    try:
        strategy = get_strategy(strategy_name)
    except ValueError as e:
        console.print(f"[red]❌ {e}[/red]")
        sys.exit(1)

    # Live trading safety check
    if live:
        console.print(Panel(
            "[bold red]⚠️  LIVE TRADING MODE[/bold red]\n\n"
            "This will place REAL orders on Binance using REAL funds.\n"
            "Make sure you understand the risks.",
            title="Warning",
            border_style="red",
        ))
        confirm = input("\nType 'YES' to confirm live trading: ")
        if confirm != "YES":
            console.print("[yellow]Cancelled. Use without --live for paper trading.[/yellow]")
            return

    exchange = Exchange()
    trader = Trader(
        exchange=exchange,
        strategy=strategy,
        symbol=symbol,
        timeframe=args.timeframe or Config.DEFAULT_TIMEFRAME,
        live=live,
    )

    if args.loop:
        trader.run_loop(
            interval_seconds=args.interval,
            max_iterations=args.max_iterations,
        )
    else:
        trader.run_once()


def cmd_history(args):
    """Show recent trade history."""
    console.print("\n📜 Trade History\n")

    trades = load_trade_history()

    if not trades:
        console.print("[yellow]No trades recorded yet.[/yellow]")
        return

    table = Table(title=f"Recent Trades ({len(trades)})", box=box.ROUNDED, border_style="cyan")
    table.add_column("Time", style="dim")
    table.add_column("Action", style="bold")
    table.add_column("Symbol", style="white")
    table.add_column("Price", justify="right", style="cyan")
    table.add_column("Amount", justify="right")
    table.add_column("Mode", style="dim")

    for trade in trades[:20]:  # Show last 20
        action = trade.get("action", trade.get("side", "?"))
        action_style = "green" if action == "BUY" else "red"
        table.add_row(
            format_timestamp(trade.get("timestamp", trade.get("logged_at", ""))),
            f"[{action_style}]{action}[/{action_style}]",
            trade.get("symbol", "?"),
            format_price(trade.get("price", 0)),
            f"{trade.get('amount', 0):.6f}",
            trade.get("mode", "?"),
        )

    console.print(table)


def cmd_strategies(args):
    """List available trading strategies."""
    console.print("\n🧠 Available Strategies\n")

    table = Table(box=box.ROUNDED, border_style="cyan")
    table.add_column("Name", style="bold cyan")
    table.add_column("Description", style="white")
    table.add_column("Min Candles", justify="right", style="dim")

    for key, cls in STRATEGIES.items():
        instance = cls()
        table.add_row(key, instance.description, str(instance.min_candles))

    console.print(table)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="🤖 Binance Trading Bot — Paper & Live Trading with Multiple Strategies",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # ping
    ping_parser = subparsers.add_parser("ping", help="Test Binance API connection")
    ping_parser.set_defaults(func=cmd_ping)

    # balance
    balance_parser = subparsers.add_parser("balance", help="Show account balances")
    balance_parser.set_defaults(func=cmd_balance)

    # price
    price_parser = subparsers.add_parser("price", help="Get current price for a symbol")
    price_parser.add_argument("symbol", nargs="?", help="Trading pair (e.g., BTC/USDT)")
    price_parser.set_defaults(func=cmd_price)

    # trade
    trade_parser = subparsers.add_parser("trade", help="Run a trading strategy")
    trade_parser.add_argument("symbol", nargs="?", help="Trading pair (e.g., BTC/USDT)")
    trade_parser.add_argument(
        "-s", "--strategy", required=True,
        choices=list(STRATEGIES.keys()),
        help="Strategy to use (sma, rsi, macd)",
    )
    trade_parser.add_argument(
        "-t", "--timeframe", default=None,
        help="Candle timeframe (e.g., 1m, 5m, 1h, 1d)",
    )
    trade_parser.add_argument(
        "--live", action="store_true",
        help="Enable LIVE trading (real orders)",
    )
    trade_parser.add_argument(
        "--loop", action="store_true",
        help="Run continuously in a loop",
    )
    trade_parser.add_argument(
        "--interval", type=int, default=60,
        help="Seconds between iterations when using --loop (default: 60)",
    )
    trade_parser.add_argument(
        "--max-iterations", type=int, default=None,
        help="Maximum number of loop iterations",
    )
    trade_parser.set_defaults(func=cmd_trade)

    # history
    history_parser = subparsers.add_parser("history", help="Show trade history")
    history_parser.set_defaults(func=cmd_history)

    # strategies
    strategies_parser = subparsers.add_parser("strategies", help="List available strategies")
    strategies_parser.set_defaults(func=cmd_strategies)

    # Parse and dispatch
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    # Validate config
    errors = Config.validate()
    if errors and args.command not in ("strategies",):
        for error in errors:
            console.print(f"[red]❌ Config Error: {error}[/red]")
        console.print("\n[yellow]Create a .env file with your API keys. See README.md[/yellow]")
        sys.exit(1)

    # Show banner
    console.print(Panel(
        "[bold cyan]🤖 Binance Trading Bot v1.0.0[/bold cyan]",
        border_style="cyan",
        padding=(0, 2),
    ))

    args.func(args)


if __name__ == "__main__":
    main()
