from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from generator import generate_answer
from rbac import (
    JWTAuthMiddleware,
    check_query_sensitivity,
    create_access_token,
    decode_access_token,
    filter_sensitive_content,
    get_allowed_collections,
    validate_login,
)
from retriever import compute_confidence, retrieve
from router import get_target_collections


app = FastAPI(
    title="Enterprise RAG Intelligence System",
    description="Secure FastAPI + ChromaDB + Mistral RAG backend with RBAC.",
    version="1.0.0",
)
app.add_middleware(JWTAuthMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1)
    role: Optional[str] = None


class LoginResponse(BaseModel):
    token: str
    username: str
    role: str
    name: Optional[str] = None
    department: Optional[str] = None


class QueryRequest(BaseModel):
    question: str = Field(min_length=1)
    token: str


class Source(BaseModel):
    filename: str
    doc_type: str
    collection: str
    relevance_score: float
    excerpt: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[Source]
    confidence: str
    intent: str
    role: str
    collections_searched: list[str]
    chunks_retrieved: int
    access_denied: bool = False
    denial_reason: Optional[str] = None


@app.get("/")
def root():
    return {"message": "Enterprise RAG API is running", "docs": "/docs"}


@app.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest):
    user = validate_login(payload.username, payload.role)
    token = create_access_token(payload.username, user["role"])
    return {
        "token": token,
        "username": payload.username,
        "role": user["role"],
        "name": user.get("name"),
        "department": user.get("department"),
    }


@app.post("/query", response_model=QueryResponse)
def query(payload: QueryRequest):
    claims = decode_access_token(payload.token)
    role = claims["role"]
    allowed_collections = get_allowed_collections(role)

    blocked, denial_reason = check_query_sensitivity(payload.question, role)
    if blocked:
        return {
            "answer": f"Access denied: {denial_reason}",
            "sources": [],
            "confidence": "low",
            "intent": "blocked",
            "role": role,
            "collections_searched": [],
            "chunks_retrieved": 0,
            "access_denied": True,
            "denial_reason": denial_reason,
        }

    target_collections, intent = get_target_collections(payload.question, allowed_collections)
    chunks = retrieve(
        query=payload.question,
        allowed_collections=allowed_collections,
        target_collections=target_collections,
        n_results=5,
    )

    for chunk in chunks:
        chunk["text"] = filter_sensitive_content(chunk["text"], role)

    confidence = compute_confidence(chunks)
    generated = generate_answer(payload.question, chunks, role, confidence)

    return {
        "answer": generated["answer"],
        "sources": generated["sources"],
        "confidence": generated["confidence"],
        "intent": intent,
        "role": role,
        "collections_searched": sorted({chunk["collection"] for chunk in chunks}),
        "chunks_retrieved": len(chunks),
        "access_denied": False,
        "denial_reason": None,
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/roles")
def list_roles():
    from rbac import USERS

    return {
        username: {
            "name": info.get("name"),
            "role": info["role"],
            "department": info.get("department"),
        }
        for username, info in USERS.items()
    }
