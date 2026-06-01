"""
Low-level Binance Futures Testnet REST client.
Handles HMAC-SHA256 request signing, HTTP communication, and error parsing.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from bot.logging_config import setup_logger

BASE_URL = "https://testnet.binancefuture.com"
RECV_WINDOW = 5000  # ms

logger = setup_logger()


class BinanceAPIError(Exception):
    """Raised when the Binance API returns a non-2xx status or an error body."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceClient:
    """
    Thin wrapper around the Binance Futures Testnet REST API.

    Only the endpoints needed by this bot are implemented; the signing
    and HTTP machinery is shared by all of them.
    """

    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret.encode()
        self._base_url = base_url.rstrip("/")
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceClient initialised (base_url=%s)", self._base_url)

    # ─────────────────────────── private helpers ──────────────────────────────

    def _sign(self, params: Dict[str, Any]) -> str:
        """Return HMAC-SHA256 hex signature for the given params dict."""
        query = urlencode(params)
        return hmac.new(self._api_secret, query.encode(), hashlib.sha256).hexdigest()

    def _signed_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Inject timestamp + recvWindow, then append signature."""
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = RECV_WINDOW
        params["signature"] = self._sign(params)
        return params

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Any:
        """
        Execute an HTTP request and return the parsed JSON body.

        Raises:
            BinanceAPIError: on API-level errors (bad status or error JSON).
            requests.RequestException: on network/timeout failures.
        """
        url = f"{self._base_url}{path}"
        p = dict(params or {})
        if signed:
            p = self._signed_params(p)

        logger.debug("→ %s %s  params=%s", method.upper(), path, p)

        try:
            if method.upper() == "GET":
                resp = self._session.get(url, params=p, timeout=10)
            elif method.upper() == "DELETE":
                resp = self._session.delete(url, params=p, timeout=10)
            else:
                resp = self._session.post(url, data=p, timeout=10)
        except requests.RequestException as exc:
            logger.error("Network error during %s %s: %s", method, path, exc)
            raise

        logger.debug("← HTTP %s  body=%s", resp.status_code, resp.text[:500])

        try:
            data = resp.json()
        except ValueError:
            resp.raise_for_status()
            return {}

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceAPIError(data["code"], data.get("msg", "unknown error"))

        resp.raise_for_status()
        return data

    # ───────────────────────────── public API ─────────────────────────────────

    def get_exchange_info(self) -> Dict[str, Any]:
        """Return exchange metadata (symbols, filters, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def get_account(self) -> Dict[str, Any]:
        """Return futures account information (balances, positions)."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(self, **kwargs: Any) -> Dict[str, Any]:
        """
        Place a new futures order.

        Keyword args map 1-to-1 to Binance API parameters:
            symbol, side, type, quantity, price, stopPrice,
            timeInForce, reduceOnly, positionSide, etc.
        """
        params = {k: v for k, v in kwargs.items() if v is not None}
        logger.info("Placing order: %s", params)
        result = self._request("POST", "/fapi/v1/order", params=params, signed=True)
        logger.info("Order response: %s", result)
        return result

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Query a specific order by orderId."""
        params = {"symbol": symbol, "orderId": order_id}
        return self._request("GET", "/fapi/v1/order", params=params, signed=True)

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order."""
        params = {"symbol": symbol, "orderId": order_id}
        return self._request("DELETE", "/fapi/v1/order", params=params, signed=True)

    def get_open_orders(self, symbol: Optional[str] = None) -> Any:
        """Return all open orders, optionally filtered by symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/openOrders", params=params, signed=True)
