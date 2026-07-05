import json
import re
from pathlib import Path
from typing import Any


class LocalDocumentStore:
    """Simple local fallback store for document ingestion and retrieval."""

    def __init__(self, path: str | None = None) -> None:
        self.path = Path(path or Path(__file__).resolve().parent / "chroma_data" / "documents.json")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._documents: list[dict[str, Any]] = []
        if self.path.exists():
            try:
                self._documents = json.loads(self.path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                self._documents = []

    def _save(self) -> None:
        self.path.write_text(json.dumps(self._documents, indent=2), encoding="utf-8")

    def upsert(self, ids: list[str], documents: list[str], metadatas: list[dict[str, Any]]) -> None:
        for doc_id, document, metadata in zip(ids, documents, metadatas, strict=False):
            existing_index = next((i for i, item in enumerate(self._documents) if item["id"] == doc_id), None)
            payload = {"id": doc_id, "document": document, "metadata": metadata or {}}
            if existing_index is None:
                self._documents.append(payload)
            else:
                self._documents[existing_index] = payload
        self._save()

    def query(self, query_texts: list[str], n_results: int = 5, where: dict[str, Any] | None = None) -> dict[str, Any]:
        query = query_texts[0].lower() if query_texts else ""
        query_terms = set(re.findall(r"\w+", query))
        filtered = []
        for item in self._documents:
            metadata = item.get("metadata", {})
            if where and metadata.get("ticker") != where.get("ticker"):
                continue
            document = item.get("document", "")
            doc_terms = set(re.findall(r"\w+", document.lower()))
            overlap = len(query_terms & doc_terms)
            filtered.append((overlap, item))

        filtered.sort(key=lambda pair: pair[0], reverse=True)
        top_items = filtered[:n_results]
        return {
            "ids": [[item["id"] for _, item in top_items]],
            "documents": [[item["document"] for _, item in top_items]],
            "metadatas": [[item.get("metadata", {}) for _, item in top_items]],
            "distances": [[0.0 for _ in top_items]],
        }

    def count(self) -> int:
        return len(self._documents)
