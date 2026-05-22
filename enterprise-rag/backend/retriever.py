import os
from pathlib import Path

os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer


CHROMA_PATH = Path(__file__).resolve().parent.parent / "chroma_db"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

_client = None
_embedder = None


def get_client():
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=str(CHROMA_PATH),
            settings=Settings(anonymized_telemetry=False),
        )
    return _client


def get_embedder():
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _embedder


def retrieve(
    query: str,
    allowed_collections: list[str],
    target_collections: list[str],
    n_results: int = 5,
) -> list[dict]:
    client = get_client()
    embedder = get_embedder()
    query_embedding = embedder.encode(query).tolist()
    results = []
    seen_ids = set()

    search_order = list(target_collections)
    for collection in allowed_collections:
        if collection not in search_order:
            search_order.append(collection)

    for collection_name in search_order:
        if collection_name not in allowed_collections:
            continue

        try:
            collection = client.get_collection(collection_name)
            count = collection.count()
            if count == 0:
                continue

            raw = collection.query(
                query_embeddings=[query_embedding],
                n_results=min(n_results, count),
                include=["documents", "metadatas", "distances"],
            )
        except Exception:
            continue

        documents = raw.get("documents", [[]])[0]
        metadatas = raw.get("metadatas", [[]])[0]
        distances = raw.get("distances", [[]])[0]

        for document, metadata, distance in zip(documents, metadatas, distances):
            metadata = metadata or {}
            chunk_id = f"{metadata.get('filename', 'unknown')}_{metadata.get('chunk_index', 0)}"
            if chunk_id in seen_ids:
                continue

            seen_ids.add(chunk_id)
            score = max(0.0, min(1.0, 1 - float(distance)))
            results.append(
                {
                    "text": document,
                    "source": metadata.get("filename", metadata.get("source", "unknown")),
                    "doc_type": metadata.get("doc_type", "unknown"),
                    "collection": collection_name,
                    "role_required": metadata.get("role_required", "employee"),
                    "score": round(score, 4),
                    "chunk_index": metadata.get("chunk_index", 0),
                }
            )

    results.sort(key=lambda chunk: chunk["score"], reverse=True)
    return results[:n_results]


def compute_confidence(chunks: list[dict]) -> str:
    if not chunks:
        return "low"

    top_score = chunks[0]["score"]
    average_score = sum(chunk["score"] for chunk in chunks) / len(chunks)
    if top_score >= 0.75 and average_score >= 0.6:
        return "high"
    if top_score >= 0.55:
        return "medium"
    return "low"
