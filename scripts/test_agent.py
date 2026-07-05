from agent.graph import app

result = app.invoke(
    {"ticker": "AAPL"},
    config={"configurable": {"thread_id": "test-1"}},
)
print(f"Decision: {result['decision']} (confidence: {result['confidence']})")
print(f"Rationale: {result['rationale']}")
print(f"Trade result: {result.get('trade_result')}")
