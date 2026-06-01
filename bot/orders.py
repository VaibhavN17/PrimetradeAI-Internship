"""
Order placement logic.
Builds validated order payloads and delegates to BinanceClient.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, Optional

from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import setup_logger
from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = setup_logger()


def _fmt(value: Optional[Decimal]) -> Optional[str]:
    """Format Decimal to a plain string, or return None."""
    return str(value) if value is not None else None


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
    time_in_force: str = "GTC",
) -> Dict[str, Any]:
    """
    Validate inputs and place an order via the client.

    Returns the raw API response dict.
    Raises ValueError on bad input, BinanceAPIError on API failure.
    """
    # ── Validate ──────────────────────────────────────────────────────────────
    sym = validate_symbol(symbol)
    s = validate_side(side)
    ot = validate_order_type(order_type)
    qty = validate_quantity(quantity)
    p = validate_price(price, ot)
    sp = validate_stop_price(stop_price, ot)

    # ── Build payload ──────────────────────────────────────────────────────────
    kwargs: Dict[str, Any] = {
        "symbol": sym,
        "side": s,
        "type": ot,
        "quantity": _fmt(qty),
    }

    if ot == "LIMIT":
        kwargs["price"] = _fmt(p)
        kwargs["timeInForce"] = time_in_force

    if ot == "STOP_MARKET":
        kwargs["stopPrice"] = _fmt(sp)

    logger.info(
        "Order request  symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
        sym, s, ot, qty, p, sp,
    )

    # ── Execute ────────────────────────────────────────────────────────────────
    try:
        response = client.place_order(**kwargs)
    except BinanceAPIError as exc:
        logger.error("Order failed — code=%s msg=%s", exc.code, exc.message)
        raise
    except Exception as exc:
        logger.error("Unexpected error placing order: %s", exc)
        raise

    return response


def format_order_response(response: Dict[str, Any]) -> str:
    """Return a human-readable summary of an order response."""
    lines = [
        "",
        "┌─────────────────────────────────────────┐",
        "│            ORDER CONFIRMATION           │",
        "└─────────────────────────────────────────┘",
        f"  Order ID      : {response.get('orderId', 'N/A')}",
        f"  Symbol        : {response.get('symbol', 'N/A')}",
        f"  Side          : {response.get('side', 'N/A')}",
        f"  Type          : {response.get('type', 'N/A')}",
        f"  Status        : {response.get('status', 'N/A')}",
        f"  Orig Qty      : {response.get('origQty', 'N/A')}",
        f"  Executed Qty  : {response.get('executedQty', 'N/A')}",
        f"  Avg Price     : {response.get('avgPrice', 'N/A')}",
        f"  Price         : {response.get('price', 'N/A')}",
        f"  Time in Force : {response.get('timeInForce', 'N/A')}",
        f"  Client OID    : {response.get('clientOrderId', 'N/A')}",
        "─────────────────────────────────────────",
    ]
    return "\n".join(lines)
