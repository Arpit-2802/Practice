import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mcp.server.fastmcp import FastMCP
import yfinance as yf
import ta

mcp = FastMCP("market-data")


@mcp.tool()
def get_price(ticker: str) -> dict:
    """Get the latest price data for a ticker."""
    ticker = ticker.upper().strip()
    stock = yf.Ticker(ticker)
    hist = stock.history(period="5d")
    if hist.empty:
        return {"error": f"No data for {ticker}"}

    latest = hist.iloc[-1]
    prev_close = hist.iloc[-2]["Close"] if len(hist) > 1 else latest["Close"]
    change_pct = ((latest["Close"] - prev_close) / prev_close) * 100 if prev_close else 0.0
    return {
        "ticker": ticker,
        "price": round(float(latest["Close"]), 2),
        "change_pct": round(change_pct, 2),
        "volume": int(latest["Volume"]),
        "high": round(float(latest["High"]), 2),
        "low": round(float(latest["Low"]), 2),
    }


@mcp.tool()
def get_technical_indicators(ticker: str) -> dict:
    """Get RSI, SMA, and MACD indicators for a ticker."""
    ticker = ticker.upper().strip()
    stock = yf.Ticker(ticker)
    hist = stock.history(period="3mo")
    if hist.empty or len(hist) < 30:
        return {"error": f"Insufficient data for {ticker}"}

    close = hist["Close"]
    macd = ta.trend.MACD(close)
    rsi = ta.momentum.RSIIndicator(close, window=14)
    return {
        "ticker": ticker,
        "rsi_14": round(float(rsi.rsi().iloc[-1]), 2),
        "sma_20": round(float(close.rolling(20).mean().iloc[-1]), 2),
        "sma_50": round(float(close.rolling(50).mean().iloc[-1]), 2),
        "macd": round(float(macd.macd().iloc[-1]), 2),
        "macd_signal": round(float(macd.macd_signal().iloc[-1]), 2),
    }


if __name__ == "__main__":
    mcp.run()
