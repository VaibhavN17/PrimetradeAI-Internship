#!/usr/bin/env python3
"""
cli.py – Command-line interface for the Binance Futures Testnet trading bot.

Usage examples
--------------
# Market BUY
python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python cli.py place-order --symbol ETHUSDT --side SELL --type LIMIT \
    --quantity 0.01 --price 3500

# Stop-Market BUY (bonus order type)
python cli.py place-order --symbol BTCUSDT --side BUY --type STOP_MARKET \
    --quantity 0.001 --stop-price 95000

# Query open orders
python cli.py open-orders --symbol BTCUSDT

# Account balance
python cli.py account
"""

from __future__ import annotations

import json
import os
import sys

import click
from dotenv import load_dotenv

from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import setup_logger
from bot.orders import format_order_response, place_order

load_dotenv()
logger = setup_logger()


def _get_client() -> BinanceClient:
    """Build a BinanceClient from environment variables."""
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
    base_url = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com").strip()

    if not api_key or not api_secret:
        click.secho(
            "ERROR: BINANCE_API_KEY and BINANCE_API_SECRET must be set "
            "(use a .env file or export them).",
            fg="red",
            err=True,
        )
        sys.exit(1)

    return BinanceClient(api_key=api_key, api_secret=api_secret, base_url=base_url)


# ─────────────────────────────── CLI group ────────────────────────────────────

@click.group()
@click.version_option("1.0.0", prog_name="trading-bot")
def cli() -> None:
    """Binance Futures Testnet trading bot."""


# ──────────────────────────── place-order command ─────────────────────────────

@cli.command("place-order")
@click.option("--symbol",     required=True,  help="Trading pair, e.g. BTCUSDT")
@click.option("--side",       required=True,  type=click.Choice(["BUY", "SELL"], case_sensitive=False), help="Order side")
@click.option("--type",       "order_type",   required=True,
              type=click.Choice(["MARKET", "LIMIT", "STOP_MARKET"], case_sensitive=False),
              help="Order type")
@click.option("--quantity",   required=True,  help="Order quantity (base asset)")
@click.option("--price",      default=None,   help="Limit price (required for LIMIT orders)")
@click.option("--stop-price", "stop_price",   default=None, help="Stop price (required for STOP_MARKET)")
@click.option("--tif",        default="GTC",
              type=click.Choice(["GTC", "IOC", "FOK"], case_sensitive=False),
              help="Time-in-force for LIMIT orders (default: GTC)")
def place_order_cmd(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None,
    stop_price: str | None,
    tif: str,
) -> None:
    """Place a Market, Limit, or Stop-Market order on Binance Futures Testnet."""

    # ── Print request summary ──────────────────────────────────────────────────
    click.secho("\n── Order Request ─────────────────────────────", fg="cyan")
    click.echo(f"  Symbol     : {symbol.upper()}")
    click.echo(f"  Side       : {side.upper()}")
    click.echo(f"  Type       : {order_type.upper()}")
    click.echo(f"  Quantity   : {quantity}")
    if price:
        click.echo(f"  Price      : {price}")
    if stop_price:
        click.echo(f"  Stop Price : {stop_price}")
    click.secho("──────────────────────────────────────────────\n", fg="cyan")

    client = _get_client()

    try:
        response = place_order(
            client=client,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            time_in_force=tif,
        )
    except ValueError as exc:
        click.secho(f"Validation error: {exc}", fg="red", err=True)
        logger.warning("Validation error: %s", exc)
        sys.exit(2)
    except BinanceAPIError as exc:
        click.secho(f"API error [{exc.code}]: {exc.message}", fg="red", err=True)
        sys.exit(3)
    except Exception as exc:
        click.secho(f"Unexpected error: {exc}", fg="red", err=True)
        logger.exception("Unexpected error in place-order")
        sys.exit(4)

    click.secho(format_order_response(response), fg="green")
    click.secho("\n✔  Order placed successfully!\n", fg="green", bold=True)


# ──────────────────────────── open-orders command ─────────────────────────────

@cli.command("open-orders")
@click.option("--symbol", default=None, help="Filter by symbol (optional)")
def open_orders_cmd(symbol: str | None) -> None:
    """List open orders on Binance Futures Testnet."""
    client = _get_client()
    try:
        orders = client.get_open_orders(symbol=symbol)
    except BinanceAPIError as exc:
        click.secho(f"API error [{exc.code}]: {exc.message}", fg="red", err=True)
        sys.exit(3)
    except Exception as exc:
        click.secho(f"Unexpected error: {exc}", fg="red", err=True)
        sys.exit(4)

    if not orders:
        click.echo("No open orders found.")
        return

    click.secho(f"\nOpen orders ({len(orders)}):\n", fg="cyan")
    for o in orders:
        click.echo(
            f"  [{o.get('orderId')}] {o.get('symbol')} "
            f"{o.get('side')} {o.get('type')} "
            f"qty={o.get('origQty')} price={o.get('price')} "
            f"status={o.get('status')}"
        )
    click.echo()


# ─────────────────────────────── account command ──────────────────────────────

@cli.command("account")
@click.option("--json", "as_json", is_flag=True, help="Print raw JSON response")
def account_cmd(as_json: bool) -> None:
    """Show futures account balance summary."""
    client = _get_client()
    try:
        info = client.get_account()
    except BinanceAPIError as exc:
        click.secho(f"API error [{exc.code}]: {exc.message}", fg="red", err=True)
        sys.exit(3)
    except Exception as exc:
        click.secho(f"Unexpected error: {exc}", fg="red", err=True)
        sys.exit(4)

    if as_json:
        click.echo(json.dumps(info, indent=2))
        return

    click.secho("\n── Account Summary ───────────────────────────", fg="cyan")
    click.echo(f"  Total Wallet Balance : {info.get('totalWalletBalance', 'N/A')} USDT")
    click.echo(f"  Available Balance    : {info.get('availableBalance', 'N/A')} USDT")
    click.echo(f"  Total Unrealized PnL : {info.get('totalUnrealizedProfit', 'N/A')} USDT")
    click.secho("──────────────────────────────────────────────\n", fg="cyan")


# ───────────────────────────────── entrypoint ─────────────────────────────────

if __name__ == "__main__":
    cli()
