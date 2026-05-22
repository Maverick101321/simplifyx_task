import os

from mistralai.client import Mistral


MODEL_NAME = "mistral-large-latest"
SYSTEM_PROMPT = """You are an enterprise assistant.
Answer ONLY from provided context. Cite sources.
If answer not in context, say so.
Never reveal information the user is not authorized to see.
If context contains redacted information, do not guess the redacted content."""


def build_context_prompt(query: str, chunks: list[dict], role: str) -> str:
    context = []
    for index, chunk in enumerate(chunks, start=1):
        context.append(
            "\n".join(
                [
                    f"[Chunk {index}]",
                    f"Source: {chunk['source']}",
                    f"Type: {chunk['doc_type']}",
                    f"Collection: {chunk['collection']}",
                    f"Relevance: {chunk['score']:.2f}",
                    chunk["text"],
                ]
            )
        )

    context_text = "\n\n---\n\n".join(context)
    return (
        f"User role: {role}\n"
        f"Question: {query}\n\n"
        f"Context:\n{context_text}"
    )


def build_sources(chunks: list[dict]) -> list[dict]:
    sources = []
    seen = set()
    for chunk in chunks:
        source_key = (chunk["source"], chunk["collection"], chunk["chunk_index"])
        if source_key in seen:
            continue
        seen.add(source_key)
        excerpt = chunk["text"][:300]
        if len(chunk["text"]) > 300:
            excerpt += "..."
        sources.append(
            {
                "filename": chunk["source"],
                "doc_type": chunk["doc_type"],
                "collection": chunk["collection"],
                "relevance_score": chunk["score"],
                "excerpt": excerpt,
            }
        )
    return sources


def generate_answer(query: str, chunks: list[dict], role: str, confidence: str) -> dict:
    sources = build_sources(chunks)

    if not chunks:
        return {
            "answer": "I don't have sufficient information in the accessible documents to answer this question.",
            "sources": [],
            "confidence": "low",
        }

    api_key = os.getenv("MISTRAL_API_KEY")
    if not api_key:
        return {
            "answer": "MISTRAL_API_KEY is not configured, so I cannot generate an answer.",
            "sources": sources,
            "confidence": "low",
        }

    client = Mistral(api_key=api_key)
    try:
        response = client.chat.complete(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_context_prompt(query, chunks, role)},
            ],
            temperature=0.1,
            max_tokens=1024,
        )
    except Exception as exc:
        return {
            "answer": f"Error generating response: {exc}",
            "sources": sources,
            "confidence": "low",
        }

    return {
        "answer": response.choices[0].message.content,
        "sources": sources,
        "confidence": confidence,
    }
