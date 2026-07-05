from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide, TimeInForce
from alpaca.trading.requests import MarketOrderRequest

import config


def main() -> None:
    client = TradingClient(config.ALPACA_API_KEY, config.ALPACA_SECRET_KEY, paper=True)

    account = client.get_account()
    print(f"Equity: ${account.equity} | Buying Power: ${account.buying_power}")

    clock = client.get_clock()
    print(f"Market open: {clock.is_open}")

    if not clock.is_open:
        print("Market is closed; skipping test order placement.")
    else:
        order_data = MarketOrderRequest(
            symbol="AAPL",
            qty=1,
            side=OrderSide.BUY,
            time_in_force=TimeInForce.DAY,
        )
        order = client.submit_order(order_data)
        print(f"Order placed: {order.id} | Status: {order.status}")

    time.sleep(3)
    positions = client.get_all_positions()
    if positions:
        for pos in positions:
            print(f"  {pos.symbol}: {pos.qty} shares @ ${pos.avg_entry_price}")
    else:
        print("No open positions.")


if __name__ == "__main__":
    main()
