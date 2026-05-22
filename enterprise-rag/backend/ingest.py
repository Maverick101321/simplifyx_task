import json
import os
import re
from pathlib import Path

os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

import chromadb
import pandas as pd
from chromadb.config import Settings
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CHROMA_PATH = Path(__file__).resolve().parent.parent / "chroma_db"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

COLLECTION_FILES = {
    "hr_docs": [
        {"path": DATA_DIR / "pdfs" / "hr_policy_handbook.txt", "doc_type": "pdf", "role_required": "hr_manager"},
        {"path": DATA_DIR / "pdfs" / "compliance_policy.txt", "doc_type": "pdf", "role_required": "hr_manager"},
        {"path": DATA_DIR / "csv" / "employees.csv", "doc_type": "csv", "role_required": "hr_manager"},
    ],
    "finance_data": [
        {"path": DATA_DIR / "csv" / "department_financials.csv", "doc_type": "csv", "role_required": "finance_analyst"},
    ],
    "it_logs": [
        {"path": DATA_DIR / "json" / "audit_logs.json", "doc_type": "json", "role_required": "it_support"},
        {"path": DATA_DIR / "json" / "system_alerts.json", "doc_type": "json", "role_required": "it_support"},
        {"path": DATA_DIR / "pdfs" / "it_infrastructure_report_q1_2024.txt", "doc_type": "pdf", "role_required": "it_support"},
    ],
    "public": [
        {"path": DATA_DIR / "pdfs" / "company_faq.txt", "doc_type": "pdf", "role_required": "employee"},
    ],
}


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    cleaned = re.sub(r"\n{3,}", "\n\n", text.strip())
    chunks = []
    start = 0

    while start < len(cleaned):
        end = start + size
        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(cleaned):
            break
        start = end - overlap

    return chunks


def read_pdf(path: Path) -> str:
    if path.suffix.lower() == ".txt":
        return path.read_text(encoding="utf-8")

    reader = PdfReader(str(path))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def read_csv(path: Path) -> str:
    frame = pd.read_csv(path)
    rows = []
    for _, row in frame.iterrows():
        rows.append(" | ".join(f"{column}: {value}" for column, value in row.items() if pd.notna(value)))
    return "\n".join(rows)


def read_json(path: Path) -> str:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, list):
        return "\n".join(json.dumps(item, ensure_ascii=True, indent=2) for item in data)
    return json.dumps(data, ensure_ascii=True, indent=2)


def read_document(path: Path, doc_type: str) -> str:
    if doc_type == "pdf":
        return read_pdf(path)
    if doc_type == "csv":
        return read_csv(path)
    if doc_type == "json":
        return read_json(path)
    raise ValueError(f"Unsupported doc_type: {doc_type}")


def ingest_collection(client, embedder, collection_name: str, files: list[dict]) -> int:
    try:
        client.delete_collection(collection_name)
    except Exception:
        pass

    collection = client.create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )

    total_chunks = 0
    for file_info in files:
        path = file_info["path"]
        if not path.exists():
            print(f"Skipping missing file: {path}")
            continue

        text = read_document(path, file_info["doc_type"])
        chunks = chunk_text(text)
        if not chunks:
            continue

        embeddings = embedder.encode(chunks).tolist()
        ids = [f"{path.stem}_{index}" for index in range(len(chunks))]
        metadatas = [
            {
                "source": str(path),
                "filename": path.name,
                "doc_type": file_info["doc_type"],
                "role_required": file_info["role_required"],
                "collection": collection_name,
                "chunk_index": index,
            }
            for index in range(len(chunks))
        ]

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas,
        )
        total_chunks += len(chunks)

    return total_chunks


def run_ingestion() -> dict[str, int]:
    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH),
        settings=Settings(anonymized_telemetry=False),
    )
    embedder = SentenceTransformer(EMBEDDING_MODEL_NAME)

    summary = {}
    for collection_name, files in COLLECTION_FILES.items():
        count = ingest_collection(client, embedder, collection_name, files)
        summary[collection_name] = count
        print(f"{collection_name}: {count} chunks")

    return summary


if __name__ == "__main__":
    result = run_ingestion()
    print(json.dumps(result, indent=2))
