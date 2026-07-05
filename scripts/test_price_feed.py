from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import yfinance as yf

from watchlist import TICKERS


def main() -> None:
    for ticker in TICKERS:
        hist = yf.Ticker(ticker).history(period="1mo")
        if not hist.empty:
            last_close = hist["Close"].iloc[-1]
            print(f"{ticker}: ${last_close:.2f}")
        else:
            print(f"{ticker}: NO DATA")


if __name__ == "__main__":
    main()
