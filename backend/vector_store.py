"""
Vector store wrapper using ChromaDB + OpenAI text-embedding-3-small.
Supports in-memory (CHROMA_PERSIST_DIR="") or persistent mode.
"""
import json
from pathlib import Path
from typing import Optional

import chromadb
import openai

from config import CHROMA_PERSIST_DIR, OPENAI_API_KEY

_client: Optional[chromadb.ClientAPI] = None
_ef = None


class _OpenAIEmbeddingFunction:
    """Thin wrapper around the OpenAI Embeddings API for ChromaDB."""

    def __init__(self, api_key: str, model: str = "text-embedding-3-small"):
        self._client = openai.OpenAI(api_key=api_key)
        self._model = model

    def __call__(self, input: list) -> list:  # ChromaDB calls this with a list of strings
        response = self._client.embeddings.create(input=input, model=self._model)
        return [item.embedding for item in response.data]


def _get_ef() -> _OpenAIEmbeddingFunction:
    global _ef
    if _ef is None:
        _ef = _OpenAIEmbeddingFunction(api_key=OPENAI_API_KEY)
    return _ef


def _get_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        if CHROMA_PERSIST_DIR:
            Path(CHROMA_PERSIST_DIR).mkdir(parents=True, exist_ok=True)
            _client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        else:
            _client = chromadb.EphemeralClient()
    return _client


def _questions_col():
    return _get_client().get_or_create_collection(
        "questions",
        embedding_function=_get_ef(),
        metadata={"hnsw:space": "cosine"},
    )


def _answers_col():
    return _get_client().get_or_create_collection(
        "answers",
        embedding_function=_get_ef(),
        metadata={"hnsw:space": "cosine"},
    )


def index_question(question_id: str, title: str, body: str, tags: list, author_id: str, created_at: str):
    col = _questions_col()
    doc = f"{title} {body}"
    meta = {
        "question_id": question_id,
        "author_id": author_id,
        "tags": json.dumps(tags),
        "created_at": created_at,
    }
    col.upsert(ids=[question_id], documents=[doc], metadatas=[meta])


def index_answer(answer_id: str, question_id: str, body: str, author_id: str, created_at: str):
    col = _answers_col()
    meta = {
        "answer_id": answer_id,
        "question_id": question_id,
        "author_id": author_id,
        "created_at": created_at,
    }
    col.upsert(ids=[answer_id], documents=[body], metadatas=[meta])


def delete_question(question_id: str):
    try:
        _questions_col().delete(ids=[question_id])
    except Exception:
        pass


def delete_answer(answer_id: str):
    try:
        _answers_col().delete(ids=[answer_id])
    except Exception:
        pass


def search(query: str, limit: int = 10) -> list:
    """
    Returns list of dicts: {type, score, id, metadata}
    type is "question" or "answer".
    score in [0,1] — higher is more relevant.
    """
    results = []
    n = max(limit, 3)

    # Search questions
    try:
        q_col = _questions_col()
        count = q_col.count()
        if count > 0:
            q_res = q_col.query(query_texts=[query], n_results=min(n, count))
            for i, qid in enumerate(q_res["ids"][0]):
                dist = q_res["distances"][0][i]
                score = max(0.0, 1.0 - dist)
                results.append({
                    "type": "question",
                    "score": round(score, 4),
                    "id": qid,
                    "metadata": q_res["metadatas"][0][i],
                })
    except Exception:
        pass

    # Search answers
    try:
        a_col = _answers_col()
        count = a_col.count()
        if count > 0:
            a_res = a_col.query(query_texts=[query], n_results=min(n, count))
            for i, aid in enumerate(a_res["ids"][0]):
                dist = a_res["distances"][0][i]
                score = max(0.0, 1.0 - dist)
                results.append({
                    "type": "answer",
                    "score": round(score, 4),
                    "id": aid,
                    "metadata": a_res["metadatas"][0][i],
                })
    except Exception:
        pass

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:limit]
