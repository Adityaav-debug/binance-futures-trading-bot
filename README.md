# Binance Futures Trading Bot (Python)

A command-line trading bot built in Python that places **Market** and **Limit** orders on **Binance USDT-M Futures Demo Trading**. The application provides a clean, modular structure with robust input validation, structured logging, and comprehensive error handling.

---

## Features

* Place **Market Orders**
* Place **Limit Orders**
* Support for both **BUY** and **SELL** sides
* Command-line interface using `argparse`
* Input validation for symbols, quantities, prices, and order types
* Structured logging of requests, responses, and errors
* Clear order summaries and response output
* Modular and reusable project structure
* Exception handling for API errors, invalid inputs, and network failures

---

## Project Structure

```
trading_bot/
│
├── bot/
│   ├── __init__.py
│   ├── config.py             # Environment configuration
│   ├── exchange.py           # Binance API wrapper
│   ├── logging_config.py     # Logging setup
│   ├── validators.py         # Input validation logic
│   └── ...
│
├── logs/
│   └── trading_bot.log       # Application logs
│
├── place_order.py            # CLI entry point
├── requirements.txt
├── README.md
├── .env.example
└── .gitignore
```

---

## Requirements

* Python 3.9+
* Binance Demo Futures API credentials

---

## Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd trading_bot
```

### 2. Create and activate a virtual environment

#### Windows

```bash
python -m venv venv
venv\Scripts\activate
```

#### Linux / macOS

```bash
python3 -m venv venv
source venv/bin/activate
```

---

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Configuration

Create a `.env` file in the project root:

```env
BINANCE_API_KEY=your_api_key
BINANCE_API_SECRET=your_api_secret
```

### Example

```env
BINANCE_API_KEY=xxxxxxxxxxxxxxxx
BINANCE_API_SECRET=xxxxxxxxxxxxxxxx
```

---

## Binance Environment Note

This implementation uses **Binance Futures Demo Trading endpoints** for authenticated testing and order placement.

Demo Trading API Endpoint:

```
https://demo-fapi.binance.com/fapi
```

This preserves the required **USDT-M Futures trading workflow**, including:

* Market orders
* Limit orders
* BUY and SELL operations
* Logging
* Validation
* Error handling

---

## Usage

---

### Check Connectivity

```bash
python place_order.py ping
```

Example Output:

```
Connected to Binance Futures Demo
Server time: 1781066861956
```

---

### Place a MARKET BUY Order

```bash
python place_order.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.001
```

---

### Place a MARKET SELL Order

```bash
python place_order.py place --symbol BTCUSDT --side SELL --type MARKET --qty 0.001
```

---

### Place a LIMIT BUY Order

```bash
python place_order.py place --symbol BTCUSDT --side BUY --type LIMIT --qty 0.001 --price 50000
```

---

### Place a LIMIT SELL Order

```bash
python place_order.py place --symbol BTCUSDT --side SELL --type LIMIT --qty 0.001 --price 150000
```

---

## Example Output

### Order Request Summary

```
------------------------------------------------------------
  ORDER REQUEST SUMMARY
------------------------------------------------------------
  Symbol:     BTCUSDT
  Side:       BUY
  Type:       MARKET
  Quantity:   0.001
------------------------------------------------------------
```

---

### Order Response

```
------------------------------------------------------------
  ORDER RESPONSE
------------------------------------------------------------
  Order ID:     14617992726
  Status:       NEW
  Symbol:       BTCUSDT
  Side:         BUY
  Type:         MARKET
  Quantity:     0.0010
  Executed:     0.0000
  Avg Price:    -
  Limit Price:  0.00
  Stop Price:   0.00
------------------------------------------------------------
```

---

## Logging

All API requests, responses, and errors are logged to:

```
logs/trading_bot.log
```

Example:

```
2026-06-10 10:41:30 | INFO | Placing BUY MARKET BTCUSDT qty=0.001
2026-06-10 10:41:30 | INFO | Order success | orderId=14617992726 status=NEW
```

---

## Error Handling

The application handles:

* Invalid symbols
* Invalid quantities
* Missing prices for LIMIT orders
* API authentication failures
* Network-related exceptions
* Binance API errors

Example:

```
Order failed: Invalid API-key, IP, or permissions for action
```

---

## Assumptions

* Users provide valid Binance Demo Futures API credentials.
* Quantity values comply with Binance symbol requirements.
* Prices supplied for LIMIT orders are valid numeric values.
* Demo Trading balances are available in the Binance account.

---

## Dependencies

* python-binance
* python-dotenv
* argparse

Install all dependencies using:

```bash
pip install -r requirements.txt
```

---

## Future Improvements

* Order status polling until FILLED/CANCELLED
* Support for STOP-LIMIT orders
* Interactive CLI using Typer or Click
* Web dashboard for order monitoring
* Position management features

---

## Author

Aditya V.

Python Developer | Full Stack Developer | AI Engineer

---
