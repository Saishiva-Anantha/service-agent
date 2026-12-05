"""
agent.py — Service Agent orchestrator.

Layer 5: Agentic Validation
  Coordinates the full pipeline:
    1. OCR / text extraction
    2. LLM requirement extraction
    3. FAISS index building
    4. Status validation
    5. DB persistence
"""
from __future__ import annotations

import time
from pathlib import Path

from ocr import extract_text_from_pdf, classify_document, used_ocr, get_full_text
from extractor import ComplianceExtractor
from rag import RAGPipeline
from validator import validate_requirements, summarise_statuses
from database import (
    init_db, insert_document, insert_requirement,
    insert_chunks, update_requirement_status,
    update_requirement_evidence, update_document_metrics,
    get_requirements_by_doc, get_all_documents, get_all_requirements,
    get_document_by_id,
)
from utils import clean_text


class ServiceAgent:
    """
    Coordinates document ingestion → extraction → retrieval → validation.
    """

    def __init__(self) -> None:
        init_db()
        self._extractor = ComplianceExtractor()
        self._rag       = RAGPipeline()

    # ── Main pipeline ─────────────────────────────────────────────────────────

    def process_document(self, file_path: str | Path,
                         progress_cb=None,
                         project_name: str = "Puravankara Meridian Heights — Phase II") -> dict:
        """
        Full 6-layer pipeline for a single compliance PDF.
        """
        t0 = time.perf_counter()
        file_path = Path(file_path)
        filename  = file_path.name
        size_kb   = max(1, file_path.stat().st_size // 1024) if file_path.exists() else 0

        def _progress(step: str, pct: float) -> None:
            if progress_cb:
                progress_cb(step, pct)

        # ── Layer 1 & 2: Document Input + OCR / Classification ────────────────
        _progress("Layer 2 · Extracting PDF text & OCR…", 0.12)
        pages = extract_text_from_pdf(file_path)
        full_text = get_full_text(pages)
        doc_type  = classify_document(filename, full_text)
        ocr_flag  = used_ocr(pages)

        _progress("Layer 1 · Saving document metadata…", 0.24)
        doc_id = insert_document(
            filename     = filename,
            doc_type     = doc_type,
            page_count   = len(pages),
            ocr_used     = ocr_flag,
            file_path    = str(file_path),
            file_size_kb = size_kb,
            project_name = project_name,
        )

        # ── Layer 3: LLM Information Extraction ───────────────────────────────
        _progress("Layer 3 · Extracting structured requirements (Gemini LLM)…", 0.42)
        raw_reqs = self._extractor.extract(pages)

        # ── Layer 4: Knowledge Retrieval (Chunking + Embeddings + FAISS) ──────
        _progress("Layer 4 · Chunking & indexing vectors (FAISS)…", 0.68)
        chunks = self._rag.build_index(doc_id, pages)
        insert_chunks(doc_id, chunks)

        # ── Layer 5: Agentic Validation & Evidence Matching ───────────────────
        _progress("Layer 5 · Validating deadlines & matching evidence…", 0.84)
        validated = validate_requirements(raw_reqs)

        all_docs = get_all_documents()
        doc_ids = [d["id"] for d in all_docs]
        doc_name_map = {d["id"]: d["filename"] for d in all_docs}

        # Batch-embed all requirement queries in one API call for fast cross-doc matching
        queries = [
            f"{req.get('requirement', '')} {req.get('supporting_evidence', '')}".strip() or req.get("description", "")[:120]
            for req in validated
        ]
        if validated and doc_ids and any(queries):
            q_vecs = self._rag.embed_queries_batch([q or "compliance" for q in queries])
            for idx, req in enumerate(validated):
                q_vec = q_vecs[idx:idx + 1]
                hits = self._rag.search_vector_across_docs(doc_ids, q_vec, top_k=3)
                if hits:
                    best = hits[0]
                    did = best.get("doc_id")
                    req["matched_evidence"] = best["text"][:450]
                    req["evidence_doc"]     = doc_name_map.get(int(did), f"Doc #{did}") if did is not None else ""
                    req["evidence_page"]    = best["page_number"]
                    req["evidence_score"]   = round(float(best["score"]), 4)

        for req in validated:
            rid = insert_requirement(doc_id, req)
            req["id"] = rid

        elapsed = round(time.perf_counter() - t0, 2)
        update_document_metrics(doc_id, elapsed, "Indexed")

        _progress("Layer 6 · Ready on Compliance Dashboard!", 1.0)

        return {
            "doc_id":              doc_id,
            "filename":            filename,
            "doc_type":            doc_type,
            "page_count":          len(pages),
            "ocr_used":            ocr_flag,
            "processing_time_sec": elapsed,
            "requirements":        validated,
            "requirements_count":  len(validated),
            "summary":             summarise_statuses(validated),
        }

    # ── Evidence matching ─────────────────────────────────────────────────────

    def match_evidence(self, doc_id: int, requirement_text: str) -> dict:
        """
        Use RAG to find supporting evidence for a requirement from the same doc.
        """
        results = self._rag.retrieve(doc_id, requirement_text, top_k=4)
        if results:
            best = results[0]
            doc = get_document_by_id(doc_id)
            return {
                "found":       True,
                "filename":    doc["filename"] if doc else f"Doc #{doc_id}",
                "evidence":    best["text"],
                "page_number": best["page_number"],
                "score":       round(best["score"], 4),
            }
        return {"found": False, "filename": "", "evidence": "", "page_number": 0, "score": 0.0}

    def match_evidence_across_docs(self, doc_ids: list[int], requirement_text: str,
                                   doc_name_map: dict[int, str] | None = None,
                                   prefer_doc_id: int | None = None) -> dict:
        """
        Cross-document RAG evidence matching across all repository documents.
        """
        hits = self._rag.retrieve_across_docs(doc_ids, requirement_text, top_k=5)
        if not hits:
            return {"found": False, "doc_id": None, "filename": "", "evidence": "", "page_number": 0, "score": 0.0}
        # Prefer cross-document evidence if similarity is close, otherwise best overall
        best = hits[0]
        did = best.get("doc_id")
        if doc_name_map is None:
            doc = get_document_by_id(int(did)) if did is not None else None
            fname = doc["filename"] if doc else f"Doc #{did}"
        else:
            fname = doc_name_map.get(int(did), f"Doc #{did}") if did is not None else ""
        return {
            "found":       True,
            "doc_id":      did,
            "filename":    fname,
            "evidence":    best["text"][:450],
            "page_number": best["page_number"],
            "score":       round(float(best["score"]), 4),
        }

    def rematch_all_evidence(self) -> dict:
        """
        Re-run cross-document evidence matching across all stored requirements
        (useful after uploading a new evidence/certificate PDF).
        """
        docs = get_all_documents()
        if not docs:
            return {"updated": 0, "total": 0}
        doc_ids = [d["id"] for d in docs]
        doc_name_map = {d["id"]: d["filename"] for d in docs}
        reqs = get_all_requirements()
        if not reqs:
            return {"updated": 0, "total": 0}
        queries = [
            f"{r.get('requirement', '')} {r.get('supporting_evidence', '')}".strip() or r.get("description", "")[:120] or "compliance"
            for r in reqs
        ]
        q_vecs = self._rag.embed_queries_batch(queries)
        updated = 0
        for idx, req in enumerate(reqs):
            q_vec = q_vecs[idx:idx + 1]
            hits = self._rag.search_vector_across_docs(doc_ids, q_vec, top_k=3)
            if hits:
                best = hits[0]
                did = best.get("doc_id")
                fname = doc_name_map.get(int(did), f"Doc #{did}") if did is not None else ""
                update_requirement_evidence(
                    req["id"], best["text"][:450], fname,
                    best["page_number"], round(float(best["score"]), 4)
                )
                updated += 1
        return {"updated": updated, "total": len(reqs)}

    # ── Question answering ────────────────────────────────────────────────────

    def ask(self, doc_ids: list[int], question: str) -> dict:
        """RAG-based Q&A across selected documents."""
        return self._rag.answer(doc_ids, question)

    # ── Refresh status ────────────────────────────────────────────────────────

    def refresh_statuses(self, doc_id: int) -> list[dict]:
        """Re-run validator on stored requirements and update DB."""
        reqs = get_requirements_by_doc(doc_id)
        validated = validate_requirements(reqs)
        for req in validated:
            update_requirement_status(req["id"], req["status"])
        return validated

    # ── Cleanup ───────────────────────────────────────────────────────────────

    def delete_document(self, doc_id: int) -> None:
        from database import delete_document as db_delete
        db_delete(doc_id)
        self._rag.delete_index(doc_id)
