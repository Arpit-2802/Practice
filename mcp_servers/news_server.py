import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mcp.server.fastmcp import FastMCP
from rag.retriever import retrieve

mcp = FastMCP("news")


@mcp.tool()
def get_recent_news(ticker: str, n: int = 5) -> list[dict]:
    """Get recent news chunks for a ticker from the RAG store."""
    return retrieve(ticker, "latest news developments", k=n)


@mcp.tool()
def search_filings(ticker: str, query: str) -> list[dict]:
    """Search SEC filings for a ticker with a specific query."""
    results = retrieve(ticker, query, k=5)
    return [r for r in results if r.get("source") == "sec_edgar"]


if __name__ == "__main__":
    mcp.run()
