from rag.retriever import retrieve

if __name__ == "__main__":
    results = retrieve("AAPL", "recent earnings")
    if not results:
        print("No retrieval results found. Run python rag/ingest.py first.")
    else:
        for result in results:
            print(f"[{result['source']}] {result['date']} — {result['text'][:140]}...")
