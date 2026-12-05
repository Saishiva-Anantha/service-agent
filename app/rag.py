"""
rag.py — Chunking, FAISS vector store, and RAG retrieval.

Layer 4: Knowledge Retrieval
  - Splits document text into overlapping chunks
  - Encodes with Gemini text-embedding-004 (no PyTorch required)
  - Stores/loads FAISS index per document
  - Retrieves top-k chunks for a query and calls Gemini for grounded answers
"""
from __future__ import annotations

import pickle
from pathlib import Path

import numpy as np
import faiss
from google import genai
from google.genai import types

from utils import get_google_api_key, get_gemini_model, chunk_text, VECTOR_DIR
from database import get_document_by_id

# Gemini embedding model
EMBED_MODEL = "gemini-embedding-001"

_client: genai.Client | None = None

def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=get_google_api_key())
    return _client


def _embed_texts(texts: list[str]) -> np.ndarray:
    """Embed a list of texts. Returns float32 array (N, dim)."""
    client = _get_client()
    all_vecs = []
    # Batch in groups of 100 (API limit)
    for i in range(0, len(texts), 100):
        batch = texts[i:i+100]
        result = client.models.embed_content(
            model=EMBED_MODEL,
            contents=batch,
        )
        for emb in result.embeddings:
            all_vecs.append(emb.values)
    return np.array(all_vecs, dtype="float32")


def _embed_query(query: str) -> np.ndarray:
    """Embed a single query string."""
    client = _get_client()
    result = client.models.embed_content(
        model=EMBED_MODEL,
        contents=[query],
    )
    return np.array([result.embeddings[0].values], dtype="float32")


class RAGPipeline:
    """Manages FAISS index building and semantic retrieval for compliance docs."""

    def __init__(self) -> None:
        pass  # client is lazy-initialized

    def _index_path(self, doc_id: int) -> Path:
        return VECTOR_DIR / f"doc_{doc_id}.faiss"

    def _meta_path(self, doc_id: int) -> Path:
        return VECTOR_DIR / f"doc_{doc_id}_meta.pkl"

    # ── Index management ─────────────────────────────────────────────────────

    def build_index(self, doc_id: int, pages: list[dict]) -> list[dict]:
        """Chunk pages → embed → build FAISS index → persist."""
        all_chunks: list[dict] = []
        for page in pages:
            chunks = chunk_text(
                page["text"], chunk_size=150, overlap=30,
                page_number=page["page_number"]
            )
            all_chunks.extend(chunks)

        if not all_chunks:
            return []

        texts = [c["text"] for c in all_chunks]
        embeddings = _embed_texts(texts)

        dim = embeddings.shape[1]
        index = faiss.IndexFlatL2(dim)
        index.add(embeddings)

        faiss.write_index(index, str(self._index_path(doc_id)))
        with open(self._meta_path(doc_id), "wb") as f:
            pickle.dump(all_chunks, f)

        return all_chunks

    def _load_index(self, doc_id: int):
        idx_path  = self._index_path(doc_id)
        meta_path = self._meta_path(doc_id)
        if not idx_path.exists():
            return None, []
        index = faiss.read_index(str(idx_path))
        with open(meta_path, "rb") as f:
            chunks = pickle.load(f)
        return index, chunks

    # ── Retrieval ─────────────────────────────────────────────────────────────

    def retrieve(self, doc_id: int, query: str, top_k: int = 5) -> list[dict]:
        q_vec = _embed_query(query)
        return self._search_vec(doc_id, q_vec, top_k=top_k)

    def _search_vec(self, doc_id: int, q_vec: np.ndarray, top_k: int = 5) -> list[dict]:
        index, chunks = self._load_index(doc_id)
        if index is None or not chunks:
            return []
        distances, indices = index.search(q_vec, min(top_k, len(chunks)))
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if 0 <= idx < len(chunks):
                results.append({**chunks[idx], "score": float(dist)})
        return results

    def retrieve_across_docs(self, doc_ids: list[int], query: str,
                             top_k: int = 5) -> list[dict]:
        if not doc_ids or not query.strip():
            return []
        q_vec = _embed_query(query)
        return self.search_vector_across_docs(doc_ids, q_vec, top_k=top_k)

    def search_vector_across_docs(self, doc_ids: list[int], q_vec: np.ndarray,
                                  top_k: int = 5) -> list[dict]:
        all_results: list[dict] = []
        for doc_id in doc_ids:
            hits = self._search_vec(doc_id, q_vec, top_k=top_k)
            for h in hits:
                h["doc_id"] = doc_id
            all_results.extend(hits)
        all_results.sort(key=lambda x: x["score"])
        return all_results[:top_k]

    def embed_queries_batch(self, queries: list[str]) -> np.ndarray:
        if not queries:
            return np.empty((0, 0), dtype="float32")
        return _embed_texts(queries)

    # ── RAG Answer ────────────────────────────────────────────────────────────

    def answer(self, doc_ids: list[int], question: str, top_k: int = 6) -> dict:
        chunks = self.retrieve_across_docs(doc_ids, question, top_k=top_k)
        if not chunks:
            return {
                "answer": "No relevant content found in the uploaded documents.",
                "sources": [],
            }
        doc_names: dict[int, str] = {}
        for cid in {c.get("doc_id") for c in chunks if c.get("doc_id") is not None}:
            d = get_document_by_id(int(cid))
            doc_names[int(cid)] = d["filename"] if d else f"Document #{cid}"

        context_parts = []
        for i, c in enumerate(chunks, 1):
            did = c.get("doc_id")
            fname = doc_names.get(int(did), f"Doc ID {did}") if did is not None else "Unknown"
            context_parts.append(
                f"[Source {i} — {fname}, "
                f"Page {c['page_number']}]\n{c['text']}"
            )
        context = "\n\n".join(context_parts)
        prompt = (
            "You are a senior construction & real-estate compliance expert for Puravankara Limited. "
            "Answer the following question using ONLY the provided document excerpts. "
            "Always cite the source number and document/page (e.g. [Source 1]). "
            "If the answer cannot be found, say so clearly.\n\n"
            f"QUESTION: {question}\n\nDOCUMENT EXCERPTS:\n{context}\n\nAnswer concisely and cite sources."
        )
        answer_text = ""
        try:
            client = _get_client()
            model_name = get_gemini_model()
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.2),
            )
            answer_text = response.text.strip()
        except Exception as exc:
            answer_text = f"LLM error: {exc}"

        return {
            "answer": answer_text,
            "sources": [
                {
                    "doc_id":      c.get("doc_id", "?"),
                    "filename":    doc_names.get(int(c["doc_id"]), f"Doc #{c['doc_id']}") if c.get("doc_id") is not None else "Unknown",
                    "page_number": c["page_number"],
                    "score":       round(float(c.get("score", 0.0)), 4),
                    "text":        c["text"][:320] + "…" if len(c["text"]) > 320 else c["text"],
                }
                for c in chunks
            ],
        }

    def delete_index(self, doc_id: int) -> None:
        for p in [self._index_path(doc_id), self._meta_path(doc_id)]:
            if p.exists():
                p.unlink()
