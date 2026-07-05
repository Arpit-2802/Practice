# Standard library imports: sys for manipulating the Python path, datetime/timedelta for date math, Path for filesystem paths.
from email.policy import HTTP
import sys
from datetime import datetime, timedelta
from pathlib import Path

# __file__ is the path to this script. .resolve() makes it absolute, .parent.parent goes up two directories (e.g., if this file lives in project/scripts/ingest.py, PROJECT_ROOT becomes project/). It then adds that root to Python's module search path so that import config and other project-local imports work regardless of where the script is run from.

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# Attempts to import the vector database library (chromadb), an HTTP client (httpx), and Chroma's embedding function helpers. If any of these aren't installed (or fail to import for any reason), all three names are set to None instead of crashing — this is a "graceful degradation" pattern so the rest of the script can check if chromadb is not None later.

try:
    import chromadb
    import httpx
    from chromadb.utils import embedding_functions
except Exception:  # pragma: no cover - fallback for missing runtime bindings
    chromadb = None
    httpx = None
    embedding_functions = None

try:
    from newsapi import NewsApiClient
except Exception:  # pragma: no cover - fallback if package is unavailable
    NewsApiClient = None

import config
from rag.store import LocalDocumentStore
from watchlist import TICKERS

CHROMA_PATH = PROJECT_ROOT / "rag" / "chroma_data"
CHROMA_PATH.mkdir(parents=True, exist_ok=True)

if chromadb is not None and embedding_functions is not None:
    try:
        chroma_client = chromadb.PersistentClient(path=str(CHROMA_PATH))

        # all-MiniLM-L6-v2, a small/fast transformer model used to turn text into vectors
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        # get-or-create a collection named "trading_documents" that uses cosine similarity (hnsw:space: cosine) for nearest-neighbor search.
        collection = chroma_client.get_or_create_collection(
            name="trading_documents",
            embedding_function=ef,
            metadata={"hnsw:space": "cosine"},
        )
    except Exception:
        collection = LocalDocumentStore(path=str(CHROMA_PATH / "documents.json"))
else:
    collection = LocalDocumentStore(path=str(CHROMA_PATH / "documents.json"))

# Splits long text into overlapping word-count chunks so each piece is small enough to embed/store meaningfully

# slide a window of 600 words across the word list, advancing by chunk_size - overlap (500 words) each time, so consecutive chunks share 100 words of overlap (this helps preserve context across chunk boundaries).

def _chunk_text(text: str, chunk_size: int = 600, overlap: int = 100) -> list[str]:
    if not text:
        return []
    words = text.split()
    if len(words) <= chunk_size:
        return [text]
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk_words = words[start:end]
        if not chunk_words:
            break
        chunks.append(" ".join(chunk_words))
        start += max(1, chunk_size - overlap)
    return chunks


def ingest_news(ticker: str) -> int:
    """Pull recent news articles via NewsAPI and ingest them into Chroma."""
    if not config.NEWSAPI_KEY or NewsApiClient is None:
        print(f"  [{ticker}] NEWSAPI_KEY not configured, using offline sample content")
        sample_text = (
            f"{ticker} is a publicly traded company with recent market activity and analyst attention. "
            f"The stock remains relevant for research due to strategic updates, earnings expectations, and sector movement."
        )
        collection.upsert(
            ids=[f"{ticker}-offline-news"],
            documents=[sample_text],
            metadatas=[{"ticker": ticker, "source": "offline_sample", "date": datetime.now().strftime("%Y-%m-%d"), "title": f"{ticker} sample context"}],
        )
        return 1

    newsapi = NewsApiClient(api_key=config.NEWSAPI_KEY)
    from_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    articles = newsapi.get_everything(
        q=ticker,
        language="en",
        sort_by="publishedAt",
        from_param=from_date,
        page_size=10,
    )

    ingested = 0
    for article in articles.get("articles", []):
        text = "\n\n".join(
            part for part in [
                article.get("title", ""),
                article.get("description", ""),
                article.get("content", ""),
            ] if part
        )
        if not text:
            continue

        chunks = _chunk_text(text)
        for i, chunk in enumerate(chunks):
            doc_id = f"{ticker}-news-{article.get('publishedAt', 'unknown')}-{i}"
            collection.upsert(
                ids=[doc_id],
                documents=[chunk],
                metadatas=[{
                    "ticker": ticker,
                    "source": "newsapi",
                    "date": article.get("publishedAt", "")[:10],
                    "title": article.get("title", "")[:200],
                }],
            )
            ingested += 1

    print(f"  [{ticker}] Ingested {ingested} news chunks")
    return ingested


def ingest_sec_filings(ticker: str) -> int:
    """Pull filing excerpts via SEC EDGAR full-text search."""
    url = "https://efts.sec.gov/LATEST/search-index"
    params = {
        "q": ticker,
        "forms": "10-K,10-Q",
        "dateRange": "custom",
        "startdt": "2024-01-01",
    }
    headers = {"User-Agent": "trading-analyst research@example.com"}

    if httpx is None:
        print(f"  [{ticker}] SEC client unavailable, using offline filing context")
        sample_text = (
            f"{ticker} filing context indicates management commentary around revenue growth, capital allocation, and operating outlook."
        )
        collection.upsert(
            ids=[f"{ticker}-offline-sec"],
            documents=[sample_text],
            metadatas=[{"ticker": ticker, "source": "offline_sample", "date": datetime.now().strftime("%Y-%m-%d"), "title": f"{ticker} filing context"}],
        )
        return 1

    try:
        response = httpx.get(url, params=params, headers=headers, timeout=30)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        print(f"  [{ticker}] SEC EDGAR request failed: {exc}; using offline filing context")
        sample_text = (
            f"{ticker} filing context indicates management commentary around revenue growth, capital allocation, and operating outlook."
        )
        collection.upsert(
            ids=[f"{ticker}-offline-sec"],
            documents=[sample_text],
            metadatas=[{"ticker": ticker, "source": "offline_sample", "date": datetime.now().strftime("%Y-%m-%d"), "title": f"{ticker} filing context"}],
        )
        return 1

    data = response.json()
    hits = data.get("hits", {}).get("hits", [])
    ingested = 0
    for hit in hits[:10]:
        source_text = hit.get("_source", {}).get("file_description", "")
        if not source_text:
            continue

        chunks = _chunk_text(source_text)
        for i, chunk in enumerate(chunks):
            doc_id = f"{ticker}-sec-{hit.get('_id', 'unknown')}-{i}"
            collection.upsert(
                ids=[doc_id],
                documents=[chunk],
                metadatas=[{
                    "ticker": ticker,
                    "source": "sec_edgar",
                    "date": hit.get("_source", {}).get("file_date", "unknown"),
                    "title": hit.get("_source", {}).get("display_names", [""])[0][:200],
                }],
            )
            ingested += 1

    print(f"  [{ticker}] Ingested {ingested} SEC filing chunks")
    return ingested


def run_full_ingestion() -> None:
    """Run ingestion across all tickers in the watchlist."""
    print("Starting full ingestion...")
    for ticker in TICKERS:
        print(f"Processing {ticker}...")
        ingest_news(ticker)
        ingest_sec_filings(ticker)

    print(f"Done. Collection has {collection.count()} documents.")


if __name__ == "__main__":
    run_full_ingestion()
