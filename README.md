# Binance Futures Testnet Trading Bot

A clean, reusable Python CLI for placing orders on the **Binance USDT-M Futures Testnet**.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, HTTP, error handling)
│   ├── orders.py          # Order placement logic + response formatting
│   ├── validators.py      # Input validation helpers
│   └── logging_config.py  # File + console logging setup
├── cli.py                 # Click-based CLI entry point
├── logs/                  # Log files (auto-created on first run)
│   ├── market_order_sample.log
│   └── limit_order_sample.log
├── .env.example
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet Credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com) and log in with GitHub.
2. Click **API Key** → **Generate** and copy your key + secret.

### 2. Clone & Install

```bash
git clone https://github.com/<your-username>/trading-bot.git
cd trading-bot
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure Credentials

```bash
cp .env.example .env
# Edit .env and fill in BINANCE_API_KEY and BINANCE_API_SECRET
```

---

## Running the Bot

All commands are run from the project root.

### Place a **Market** order

```bash
# BUY 0.001 BTC at market
python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# SELL 0.01 ETH at market
python cli.py place-order --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

### Place a **Limit** order

```bash
# BUY 0.001 BTC at 60000
python cli.py place-order --symbol BTCUSDT --side BUY --type LIMIT \
  --quantity 0.001 --price 60000

# SELL 0.01 ETH at 3500 with IOC time-in-force
python cli.py place-order --symbol ETHUSDT --side SELL --type LIMIT \
  --quantity 0.01 --price 3500 --tif IOC
```

### Place a **Stop-Market** order *(bonus)*

```bash
# Trigger a BUY when price hits 95000
python cli.py place-order --symbol BTCUSDT --side BUY --type STOP_MARKET \
  --quantity 0.001 --stop-price 95000
```

### View open orders

```bash
python cli.py open-orders                # all symbols
python cli.py open-orders --symbol BTCUSDT
```

### Account balance

```bash
python cli.py account
python cli.py account --json   # raw JSON
```

### Help

```bash
python cli.py --help
python cli.py place-order --help
```

---

## Example Output

```
── Order Request ─────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
──────────────────────────────────────────────

┌─────────────────────────────────────────┐
│            ORDER CONFIRMATION           │
└─────────────────────────────────────────┘
  Order ID      : 4751823
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Orig Qty      : 0.001
  Executed Qty  : 0.001
  Avg Price     : 67412.50
  Price         : 0
  Time in Force : GTC
  Client OID    : web_abc123
─────────────────────────────────────────

✔  Order placed successfully!
```

---

## Logging

Logs are written to `logs/trading_bot_YYYYMMDD.log` (auto-created).

- **File handler**: DEBUG level — captures all API requests, responses, and errors.
- **Console handler**: INFO level — shows key events without noise.

Sample log files for a market order and a limit order are included in `logs/`.

---

## Assumptions

| Assumption | Detail |
|---|---|
| Futures margin type | USDT-M (linear) contracts only |
| Position mode | One-way (default testnet setting). For hedge mode, add `positionSide` manually |
| Quantity precision | Passed as-is; ensure it matches the symbol's `stepSize` filter |
| Credentials | Loaded from `.env` or environment variables; never hard-coded |
| Python version | 3.9+ (uses `str \| None` union syntax) |

---

## Bonus Feature

**Stop-Market orders** (`--type STOP_MARKET --stop-price <price>`) are supported as the third order type, providing a simple stop-loss / stop-entry mechanism.

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing/invalid CLI args | Click validation + descriptive message, exit 2 |
| Invalid quantity / price | `ValueError` from validators, printed cleanly, exit 2 |
| Binance API error (e.g. -1121 invalid symbol) | `BinanceAPIError` caught, code + message printed, exit 3 |
| Network timeout / DNS failure | `requests.RequestException` caught and logged, exit 4 |
