from binance.client import Client
from bot.config import Config


class Exchange:
    def __init__(self):
        self.client = Client(
            Config.BINANCE_API_KEY,
            Config.BINANCE_API_SECRET,
        )

        self.client.FUTURES_URL = "https://demo-fapi.binance.com/fapi"

    def ping(self):
        return self.client.futures_ping()

    def fetch_balance(self):
        balances = self.client.futures_account_balance()

        return {
            b["asset"]: float(b["balance"])
            for b in balances
            if float(b["balance"]) > 0
        }

    def place_market_order(self, symbol, side, quantity):
        return self.client.futures_create_order(
            symbol=symbol,
            side=side,
            type="MARKET",
            quantity=quantity,
        )

    def place_limit_order(self, symbol, side, quantity, price):
        return self.client.futures_create_order(
            symbol=symbol,
            side=side,
            type="LIMIT",
            quantity=quantity,
            price=price,
            timeInForce="GTC",
        )

