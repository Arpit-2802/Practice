from typing import TypedDict


class AgentState(TypedDict):
    ticker: str
    price_data: dict
    indicators: dict
    retrieved_chunks: list[dict]
    decision: str
    confidence: float
    rationale: str
    key_factors: list[str]
    trade_result: dict | None
