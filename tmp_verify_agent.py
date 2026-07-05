from agent.graph import app

print('graph-loaded')
result = app.invoke({'ticker': 'AAPL'}, config={'configurable': {'thread_id': 'test-1'}})
print(result)
