"""
Utility functions for the trading bot.
Logging, formatting, and timestamp helpers.
"""

import json
from datetime import datetime
from pathlib import Path
from bot.config import Config


def log_trade(trade_data: dict) -> Path:
    """
    Log a trade to the logs directory as a JSON file.
    Returns the path to the log file.
    """
    Config.LOGS_DIR.mkdir(parents=True, exist_ok=True)

    # Create a timestamped log entry
    entry = {
        "logged_at": datetime.now().isoformat(),
        **trade_data,
    }

    # Append to daily log file
    date_str = datetime.now().strftime("%Y-%m-%d")
    log_file = Config.LOGS_DIR / f"trades_{date_str}.json"

    # Read existing entries or start fresh
    entries = []
    if log_file.exists():
        try:
            with open(log_file, "r") as f:
                entries = json.load(f)
        except (json.JSONDecodeError, IOError):
            entries = []

    entries.append(entry)

    with open(log_file, "w") as f:
        json.dump(entries, f, indent=2, default=str)

    return log_file


def load_trade_history(days: int = 7) -> list[dict]:
    """Load trade history from the last N days."""
    Config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    all_trades = []

    for log_file in sorted(Config.LOGS_DIR.glob("trades_*.json"), reverse=True):
        try:
            with open(log_file, "r") as f:
                trades = json.load(f)
                all_trades.extend(trades)
        except (json.JSONDecodeError, IOError):
            continue

        if len(all_trades) >= 100:  # Cap at 100 entries
            break

    return all_trades[:100]


def format_price(price: float) -> str:
    """Format a price with appropriate decimal places."""
    if price >= 1000:
        return f"${price:,.2f}"
    elif price >= 1:
        return f"${price:.4f}"
    else:
        return f"${price:.8f}"


def format_change(pct: float) -> str:
    """Format a percentage change with color indicator."""
    arrow = "▲" if pct >= 0 else "▼"
    return f"{arrow} {abs(pct):.2f}%"


def format_timestamp(ts: str | datetime) -> str:
    """Format a timestamp for display."""
    if isinstance(ts, str):
        try:
            ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            return ts
    return ts.strftime("%Y-%m-%d %H:%M:%S")
