import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

try:
    from langchain_anthropic import ChatAnthropic
except Exception:  # pragma: no cover - dependency guard
    ChatAnthropic = None

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import config
from agent.decision_schema import Decision
from agent.state import AgentState

try:
    llm = ChatAnthropic(
        model="claude-sonnet-4-20250514",
        api_key=config.ANTHROPIC_API_KEY,
    ) if config.ANTHROPIC_API_KEY and ChatAnthropic is not None else None
except Exception:  # pragma: no cover - dependency guard
    llm = None


def _fallback_decision(state: AgentState) -> dict:
    """Create a conservative rule-based decision when the LLM is unavailable."""
    price = state.get("price_data", {})
    indicators = state.get("indicators", {})
    chunks = state.get("retrieved_chunks", [])
    text = " ".join(str(chunk.get("text", "")) for chunk in chunks[:3]).lower()

    score = 0
    change_pct = price.get("change_pct", 0.0)
    if change_pct > 2:
        score += 1
    elif change_pct < -2:
        score -= 1

    rsi = indicators.get("rsi_14", 50)
    if rsi > 70:
        score -= 1
    elif rsi < 30:
        score += 1

    macd = indicators.get("macd")
    macd_signal = indicators.get("macd_signal")
    if macd is not None and macd_signal is not None and macd > macd_signal:
        score += 1
    elif macd is not None and macd_signal is not None and macd < macd_signal:
        score -= 1

    if any(keyword in text for keyword in ["earnings", "revenue", "guidance", "beat", "raise"]):
        score += 1
    if any(keyword in text for keyword in ["downgrade", "loss", "layoff", "miss", "weak"]):
        score -= 1

    if score >= 2:
        decision = "buy"
        confidence = 0.72
    elif score <= -2:
        decision = "sell"
        confidence = 0.72
    else:
        decision = "hold"
        confidence = 0.58

    return {
        "decision": decision,
        "confidence": confidence,
        "rationale": "A conservative rule-based assessment based on momentum, indicator alignment, and recent context.",
        "key_factors": [
            f"price change: {change_pct:.2f}%",
            f"rsi_14: {rsi}",
            "news and filing context reviewed",
        ],
    }


async def _call_mcp(script: str, tool_name: str, args: dict) -> dict:
    """Helper: call an MCP tool on a given server script."""
    try:
        server_params = StdioServerParameters(command=sys.executable, args=[str(PROJECT_ROOT / script)])
        async with asyncio.timeout(10):
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool(tool_name, arguments=args)
                    for block in result.content:
                        if hasattr(block, "text"):
                            try:
                                return json.loads(block.text)
                            except json.JSONDecodeError:
                                return {"raw": block.text}
                    return {}
    except Exception as exc:
        return {"error": str(exc)}


def fetch_market_data(state: AgentState) -> dict:
    """Node: fetch price and technical indicators via market data MCP server."""
    ticker = state["ticker"]
    try:
        price_data = asyncio.run(_call_mcp("mcp_servers/market_data_server.py", "get_price", {"ticker": ticker}))
        indicators = asyncio.run(_call_mcp("mcp_servers/market_data_server.py", "get_technical_indicators", {"ticker": ticker}))
    except Exception:
        price_data, indicators = {}, {}
    if isinstance(price_data, dict) and price_data.get("error"):
        price_data = {}
    if isinstance(indicators, dict) and indicators.get("error"):
        indicators = {}
    return {"price_data": price_data, "indicators": indicators}


def fetch_news_context(state: AgentState) -> dict:
    """Node: fetch news and filing context via news MCP server."""
    ticker = state["ticker"]
    try:
        news = asyncio.run(_call_mcp("mcp_servers/news_server.py", "get_recent_news", {"ticker": ticker, "n": 5}))
        filings = asyncio.run(_call_mcp("mcp_servers/news_server.py", "search_filings", {"ticker": ticker, "query": "revenue growth outlook"}))
    except Exception:
        news, filings = [], []
    if not isinstance(news, list):
        news = []
    if not isinstance(filings, list):
        filings = []
    chunks = news + filings
    return {"retrieved_chunks": chunks}


def reason_and_decide(state: AgentState) -> dict:
    """Node: LLM reasoning with structured output."""
    prompt = f"""You are a trading analyst. Based on the following data for {state['ticker']},
make a trading decision.

## Price Data
{state['price_data']}

## Technical Indicators
{state['indicators']}

## News & Filing Context
{state['retrieved_chunks'][:5]}

Analyze the data and provide your trading decision. Be conservative — only recommend
buy/sell with high confidence when multiple signals align."""

    if llm is None:
        return _fallback_decision(state)

    try:
        structured_llm = llm.with_structured_output(Decision)
        decision: Decision = structured_llm.invoke(prompt)
        return {
            "decision": decision.decision,
            "confidence": decision.confidence,
            "rationale": decision.rationale,
            "key_factors": decision.key_factors,
        }
    except Exception:
        return _fallback_decision(state)


def execute_trade(state: AgentState) -> dict:
    """Node: execute trade via broker MCP server."""
    ticker = state["ticker"]
    side = state["decision"]
    try:
        result = asyncio.run(_call_mcp("mcp_servers/broker_server.py", "place_order", {"ticker": ticker, "side": side, "qty": 1}))
    except Exception as exc:
        result = {"error": str(exc)}
    return {"trade_result": result}


def log_outcome(state: AgentState) -> dict:
    """Node: log decision to SQLite."""
    import sqlite3
    from datetime import datetime, timezone

    Path("db").mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect("db/decisions.sqlite")
    conn.execute("""CREATE TABLE IF NOT EXISTS decisions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticker TEXT, timestamp TEXT, price_at_decision REAL,
        indicators_json TEXT, sources_json TEXT,
        decision TEXT, confidence REAL, rationale TEXT,
        key_factors_json TEXT, trade_result_json TEXT
    )""")
    conn.execute(
        """INSERT INTO decisions
        (ticker, timestamp, price_at_decision, indicators_json, sources_json,
         decision, confidence, rationale, key_factors_json, trade_result_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            state["ticker"],
            datetime.now(timezone.utc).isoformat(),
            state.get("price_data", {}).get("price"),
            json.dumps(state.get("indicators", {})),
            json.dumps(state.get("retrieved_chunks", [])[:3]),
            state["decision"],
            state["confidence"],
            state["rationale"],
            json.dumps(state.get("key_factors", [])),
            json.dumps(state.get("trade_result")),
        ),
    )
    conn.commit()
    conn.close()
    return {}
