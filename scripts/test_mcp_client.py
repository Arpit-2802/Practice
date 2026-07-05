import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def test_server(script: str, tool_name: str, args: dict) -> None:
    server_params = StdioServerParameters(command=sys.executable, args=[str(PROJECT_ROOT / script)])
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments=args)
            print(f"[{script}] {tool_name}({args}) →")
            for block in result.content:
                if hasattr(block, "text"):
                    print(f"  {block.text}")


async def main() -> None:
    await test_server("mcp_servers/market_data_server.py", "get_price", {"ticker": "AAPL"})
    await test_server("mcp_servers/news_server.py", "get_recent_news", {"ticker": "AAPL", "n": 3})
    await test_server("mcp_servers/broker_server.py", "get_account", {})


if __name__ == "__main__":
    asyncio.run(main())
