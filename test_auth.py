from bot.config import Config
from bot.exchange import Exchange

print("Loaded API Key Prefix:", Config.BINANCE_API_KEY[:8])

exchange = Exchange()

print("Ping successful!")

print("\nBalances:")
print(exchange.fetch_balance())

