import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mcp.server.fastmcp import FastMCP
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce
import config

mcp = FastMCP("broker")

try:
    client = TradingClient(config.ALPACA_API_KEY, config.ALPACA_SECRET_KEY, paper=True)
except Exception:  # pragma: no cover - defensive fallback for missing credentials
    client = None


@mcp.tool()
def get_account() -> dict:
    """Get current paper trading account info."""
    if client is None:
        return {"error": "Alpaca client is unavailable"}
    try:
        account = client.get_account()
        return {
            "equity": str(account.equity),
            "buying_power": str(account.buying_power),
            "cash": str(account.cash),
            "portfolio_value": str(account.portfolio_value),
        }
    except Exception as exc:  # pragma: no cover - runtime dependency guard
        return {"error": str(exc)}


@mcp.tool()
def get_positions() -> list[dict]:
    """Get all current open positions."""
    if client is None:
        return [{"error": "Alpaca client is unavailable"}]
    try:
        positions = client.get_all_positions()
        return [{
            "ticker": p.symbol,
            "qty": str(p.qty),
            "avg_entry_price": str(p.avg_entry_price),
            "market_value": str(p.market_value),
            "unrealized_pl": str(p.unrealized_pl),
            "unrealized_plpc": str(p.unrealized_plpc),
        } for p in positions]
    except Exception as exc:  # pragma: no cover - runtime dependency guard
        return [{"error": str(exc)}]


@mcp.tool()
def place_order(ticker: str, side: str, qty: int) -> dict:
    """Place a market order. side must be 'buy' or 'sell'."""
    if client is None:
        return {"error": "Alpaca client is unavailable"}
    try:
        order_side = OrderSide.BUY if side.lower() == "buy" else OrderSide.SELL
        order_data = MarketOrderRequest(
            symbol=ticker.upper(),
            qty=qty,
            side=order_side,
            time_in_force=TimeInForce.DAY,
        )
        order = client.submit_order(order_data)
        return {
            "order_id": str(order.id),
            "status": str(order.status),
            "symbol": order.symbol,
            "side": str(order.side),
            "qty": str(order.qty),
            "submitted_at": str(order.submitted_at),
        }
    except Exception as exc:  # pragma: no cover - runtime dependency guard
        return {"error": str(exc)}


if __name__ == "__main__":
    mcp.run()
