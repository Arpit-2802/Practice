from datetime import datetime, timezone
import asyncio
import sqlite3

from fastapi import FastAPI, HTTPException

from agent.graph import app as agent_app
from watchlist import TICKERS

app = FastAPI(title="Trading Analyst", version="1.0.0")

DB_PATH = "db/decisions.sqlite"


def init_db() -> None:
    import os

    os.makedirs("db", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS decisions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticker TEXT, timestamp TEXT, price_at_decision REAL,
        indicators_json TEXT, sources_json TEXT,
        decision TEXT, confidence REAL, rationale TEXT,
        key_factors_json TEXT, trade_result_json TEXT
    )"""
    )
    conn.commit()
    conn.close()


@app.on_event("startup")
def startup_event() -> None:
    init_db()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.post("/analyze/{ticker}")
def analyze_ticker(ticker: str) -> dict:
    ticker = ticker.upper()
    if ticker not in TICKERS:
        raise HTTPException(status_code=400, detail=f"{ticker} not in watchlist: {TICKERS}")

    result = agent_app.invoke(
        {"ticker": ticker},
        config={"configurable": {"thread_id": f"{ticker}-{datetime.now().isoformat()}"}},
    )
    return {
        "ticker": ticker,
        "decision": result["decision"],
        "confidence": result["confidence"],
        "rationale": result["rationale"],
        "key_factors": result.get("key_factors", []),
        "trade_result": result.get("trade_result"),
    }


@app.get("/decisions")
def get_decisions(ticker: str | None = None, limit: int = 50) -> list[dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    if ticker:
        rows = conn.execute(
            "SELECT * FROM decisions WHERE ticker = ? ORDER BY timestamp DESC LIMIT ?",
            (ticker.upper(), limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM decisions ORDER BY timestamp DESC LIMIT ?",
            (limit,),
        ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.get("/decisions/{decision_id}")
def get_decision(decision_id: int) -> dict:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM decisions WHERE id = ?", (decision_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Decision not found")
    return dict(row)


@app.get("/portfolio")
def get_portfolio() -> dict:
    from agent.nodes import _call_mcp

    account = asyncio.run(_call_mcp("mcp_servers/broker_server.py", "get_account", {}))
    positions = asyncio.run(_call_mcp("mcp_servers/broker_server.py", "get_positions", {}))
    return {"account": account, "positions": positions}


@app.get("/watchlist")
def get_watchlist() -> dict:
    return {"tickers": TICKERS}
