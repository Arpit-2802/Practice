import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    import chromadb
    from chromadb.utils import embedding_functions
except Exception as exc:  # pragma: no cover - surface import issues clearly
    raise RuntimeError("ChromaDB is required for retrieval") from exc

CHROMA_PATH = PROJECT_ROOT / "rag" / "chroma_data"
CHROMA_PATH.mkdir(parents=True, exist_ok=True)

chroma_client = chromadb.PersistentClient(path=str(CHROMA_PATH))
ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)
collection = chroma_client.get_or_create_collection(
    name="trading_documents",
    embedding_function=ef,
)


def retrieve(ticker: str, query: str, k: int = 5) -> list[dict]:
    """Ticker-filtered similarity search over ingested documents."""
    if hasattr(collection, "query"):
        results = collection.query(
            query_texts=[query],
            n_results=k,
            where={"ticker": ticker},
        )
    else:
        results = {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

    output = []
    for i in range(len(results.get("ids", [[]])[0])):
        metadata = results.get("metadatas", [[]])[0][i] or {}
        output.append({
            "text": results.get("documents", [[]])[0][i],
            "source": metadata.get("source"),
            "date": metadata.get("date"),
            "title": metadata.get("title"),
            "score": results.get("distances", [[]])[0][i] if results.get("distances") else None,
        })
    return output
