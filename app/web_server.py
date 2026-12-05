"""
web_server.py — Puravankara Agentic Compliance Intelligence Web Server (Starlette + Uvicorn)
Bridges the 6-layer ServiceAgent backend to the custom Puravankara web application.
"""
from __future__ import annotations

import asyncio
import csv
import io
import json
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
WEB_DIR = ROOT_DIR / "web"

if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from dotenv import load_dotenv
load_dotenv(ROOT_DIR / ".env")

from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, Response, StreamingResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from agent import ServiceAgent
from database import (
    get_all_documents,
    get_all_requirements,
    get_connection,
    get_document_by_id,
    get_recent_activity,
    get_requirements_by_doc,
    init_db,
    update_requirement_evidence,
    update_requirement_review,
)
from ingestion import save_uploaded_file
from utils import UPLOAD_DIR, get_gemini_model, parse_date
from validator import summarise_statuses

init_db()

_agent: ServiceAgent | None = None
_jobs: dict[str, dict[str, Any]] = {}


def get_agent() -> ServiceAgent:
    global _agent
    if _agent is None:
        _agent = ServiceAgent()
    return _agent


def _layer_from_pct(pct: float) -> int:
    if pct < 0.12:
        return 1
    if pct < 0.35:
        return 2
    if pct < 0.65:
        return 3
    if pct < 0.80:
        return 4
    if pct < 0.98:
        return 5
    return 6


def _serialize_doc(doc: dict) -> dict:
    reqs = get_requirements_by_doc(doc["id"])
    summary = summarise_statuses(reqs)
    total = summary.get("Total", 0)
    completed = summary.get("Completed", 0) + summary.get("Compliant", 0)
    compliance_pct = round((completed / total) * 100, 1) if total else 0.0
    return {
        **doc,
        "ocr_used": bool(doc.get("ocr_used", 0)),
        "summary": summary,
        "compliance_pct": compliance_pct,
        "flagged_count": sum(1 for r in reqs if r.get("flagged_for_review")),
    }


async def api_health(request: Request) -> JSONResponse:
    docs = get_all_documents()
    reqs = get_all_requirements()
    return JSONResponse({
        "status": "ok",
        "model": get_gemini_model(),
        "documents": len(docs),
        "requirements": len(reqs),
        "timestamp": datetime.now().isoformat(),
    })


async def api_dashboard(request: Request) -> JSONResponse:
    docs = get_all_documents()
    reqs = get_all_requirements()
    summary = summarise_statuses(reqs)

    total = summary.get("Total", 0)
    completed = summary.get("Completed", 0) + summary.get("Compliant", 0)
    pending = summary.get("Pending", 0)
    missing = summary.get("Missing", 0)
    expired = summary.get("Expired", 0)
    flagged = sum(1 for r in reqs if r.get("flagged_for_review"))
    verified = sum(1 for r in reqs if r.get("verification_status") == "Verified")
    compliance_rate = round((completed / total) * 100, 1) if total else 0.0

    # Processing time stats (Section VII.E)
    times = [float(d.get("processing_time_sec") or 0) for d in docs if (d.get("processing_time_sec") or 0) > 0]
    avg_time = round(sum(times) / len(times), 2) if times else 0.0

    # Category breakdown
    cat_counts: dict[str, dict[str, int]] = {}
    for r in reqs:
        cat = r.get("document_category") or "Uncategorized"
        if cat not in cat_counts:
            cat_counts[cat] = {"Completed": 0, "Pending": 0, "Missing": 0, "Expired": 0, "Total": 0}
        st = r.get("status", "Pending")
        if st == "Compliant":
            st = "Completed"
        if st in cat_counts[cat]:
            cat_counts[cat][st] += 1
        cat_counts[cat]["Total"] += 1

    # Upcoming & expired deadlines
    deadlines = []
    today = datetime.now().date()
    for r in reqs:
        dt_str = (r.get("expiry_date") or "").strip() or (r.get("due_date") or "").strip()
        parsed = parse_date(dt_str)
        if parsed:
            days_left = (parsed - today).days
            deadlines.append({
                "id": r["id"],
                "req_code": r.get("req_code", f"REQ-{r['id']:04d}"),
                "requirement": r.get("requirement", ""),
                "filename": r.get("filename", ""),
                "document_category": r.get("document_category", ""),
                "date_str": dt_str,
                "iso_date": parsed.isoformat(),
                "days_left": days_left,
                "status": r.get("status", "Pending"),
            })
    deadlines.sort(key=lambda x: x["days_left"])

    doc_summaries = [_serialize_doc(d) for d in docs]
    sample_files = sorted(p.name for p in UPLOAD_DIR.glob("DOC*.pdf"))
    existing_names = {d["filename"] for d in docs}

    return JSONResponse({
        "kpis": {
            "documents": len(docs),
            "requirements": total,
            "completed": completed,
            "pending": pending,
            "missing": missing,
            "expired": expired,
            "issues": missing + expired,
            "flagged": flagged,
            "verified": verified,
            "compliance_rate": compliance_rate,
            "avg_processing_time_sec": avg_time,
            "upcoming_deadlines": sum(1 for d in deadlines if d["days_left"] >= 0),
        },
        "status_distribution": {
            "Completed": completed,
            "Pending": pending,
            "Missing": missing,
            "Expired": expired,
        },
        "categories": [
            {"category": k, **v}
            for k, v in sorted(cat_counts.items(), key=lambda kv: kv[1]["Total"], reverse=True)
        ],
        "documents": doc_summaries,
        "deadlines": deadlines[:12],
        "recent_activity": get_recent_activity(10),
        "sample_status": {
            "available": sample_files,
            "unprocessed": [f for f in sample_files if f not in existing_names],
        },
    })


async def api_list_documents(request: Request) -> JSONResponse:
    docs = get_all_documents()
    return JSONResponse({"documents": [_serialize_doc(d) for d in docs]})


async def api_get_document_pdf(request: Request) -> Response:
    doc_id = int(request.path_params["doc_id"])
    doc = get_document_by_id(doc_id)
    if not doc:
        return JSONResponse({"error": "Document not found"}, status_code=404)
    pdf_path = Path(doc["file_path"])
    if not pdf_path.exists():
        # Try fallback inside UPLOAD_DIR
        alt = UPLOAD_DIR / doc["filename"]
        if alt.exists():
            pdf_path = alt
        else:
            return JSONResponse({"error": "PDF file not found on disk"}, status_code=404)
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{doc["filename"]}"'},
    )


async def api_delete_document(request: Request) -> JSONResponse:
    doc_id = int(request.path_params["doc_id"])
    doc = get_document_by_id(doc_id)
    if not doc:
        return JSONResponse({"error": "Document not found"}, status_code=404)
    agent = get_agent()
    await asyncio.to_thread(agent.delete_document, doc_id)
    return JSONResponse({"deleted": True, "doc_id": doc_id, "filename": doc["filename"]})


def _run_upload_job(job_id: str, file_entries: list[tuple[Path, str]], project_name: str) -> None:
    job = _jobs[job_id]
    job["status"] = "running"
    agent = get_agent()
    total_files = len(file_entries)

    for idx, (fpath, orig_name) in enumerate(file_entries):
        job["current_file"] = orig_name
        job["file_index"] = idx + 1

        def _cb(step: str, pct: float) -> None:
            overall = (idx + pct) / max(total_files, 1)
            job["step"] = step
            job["pct"] = round(overall, 3)
            job["file_pct"] = round(pct, 3)
            job["layer"] = _layer_from_pct(pct)

        try:
            res = agent.process_document(fpath, progress_cb=_cb, project_name=project_name)
            job["results"].append({
                "ok": True,
                "doc_id": res["doc_id"],
                "filename": res["filename"],
                "doc_type": res["doc_type"],
                "page_count": res["page_count"],
                "ocr_used": res["ocr_used"],
                "processing_time_sec": res["processing_time_sec"],
                "requirements_count": res["requirements_count"],
                "summary": res["summary"],
            })
        except Exception as exc:
            job["results"].append({
                "ok": False,
                "filename": orig_name,
                "error": str(exc),
            })

    job["status"] = "completed"
    job["pct"] = 1.0
    job["file_pct"] = 1.0
    job["layer"] = 6
    job["step"] = "All documents processed and indexed."
    job["finished_at"] = datetime.now().isoformat()


async def api_upload_documents(request: Request) -> JSONResponse:
    form = await request.form()
    project_name = str(form.get("project_name") or "Puravankara Meridian Heights — Phase II")
    files = form.getlist("files")
    if not files:
        single = form.get("file")
        if single:
            files = [single]

    if not files:
        return JSONResponse({"error": "No PDF files uploaded."}, status_code=400)

    saved_entries: list[tuple[Path, str]] = []
    for upload in files:
        filename = getattr(upload, "filename", "") or "compliance_document.pdf"
        if not filename.lower().endswith(".pdf"):
            return JSONResponse({"error": f"Only PDF files are supported: {filename}"}, status_code=400)
        content = await upload.read()
        dest = save_uploaded_file(content, filename)
        saved_entries.append((dest, dest.name))

    job_id = str(uuid.uuid4())[:10]
    _jobs[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "total_files": len(saved_entries),
        "file_index": 0,
        "current_file": saved_entries[0][1],
        "step": "Layer 1 · Queued for Document Input…",
        "pct": 0.05,
        "file_pct": 0.0,
        "layer": 1,
        "results": [],
        "created_at": datetime.now().isoformat(),
    }

    asyncio.create_task(asyncio.to_thread(_run_upload_job, job_id, saved_entries, project_name))
    return JSONResponse({"job_id": job_id, "total_files": len(saved_entries)})


async def api_process_samples(request: Request) -> JSONResponse:
    body = {}
    try:
        body = await request.json()
    except Exception:
        pass
    force = bool(body.get("force", False))
    project_name = str(body.get("project_name") or "Puravankara Meridian Heights — Phase II")

    sample_pdfs = sorted(UPLOAD_DIR.glob("DOC*.pdf"))
    if not sample_pdfs:
        return JSONResponse({"error": "No sample DOC*.pdf files found in data/uploads/."}, status_code=404)

    agent = get_agent()
    if force:
        for d in get_all_documents():
            if d["filename"].startswith("DOC"):
                await asyncio.to_thread(agent.delete_document, d["id"])

    existing = {d["filename"] for d in get_all_documents()}
    to_process = [(p, p.name) for p in sample_pdfs if p.name not in existing]
    if not to_process:
        return JSONResponse({"already_processed": True, "message": "All sample documents are already indexed."})

    job_id = str(uuid.uuid4())[:10]
    _jobs[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "total_files": len(to_process),
        "file_index": 0,
        "current_file": to_process[0][1],
        "step": "Layer 1 · Preparing sample Puravankara compliance repository…",
        "pct": 0.05,
        "file_pct": 0.0,
        "layer": 1,
        "results": [],
        "created_at": datetime.now().isoformat(),
    }
    asyncio.create_task(asyncio.to_thread(_run_upload_job, job_id, to_process, project_name))
    return JSONResponse({"job_id": job_id, "total_files": len(to_process)})


async def api_job_status(request: Request) -> JSONResponse:
    job_id = request.path_params["job_id"]
    job = _jobs.get(job_id)
    if not job:
        return JSONResponse({"error": "Job not found"}, status_code=404)
    return JSONResponse(job)


async def api_list_requirements(request: Request) -> JSONResponse:
    reqs = get_all_requirements()
    qp = request.query_params
    doc_id = qp.get("doc_id")
    status = qp.get("status")
    category = qp.get("category")
    search = (qp.get("search") or "").strip().lower()
    flagged_only = qp.get("flagged_only") == "true"

    filtered = []
    for r in reqs:
        if doc_id and doc_id != "all" and str(r.get("document_id")) != str(doc_id):
            continue
        if status and status != "all" and r.get("status") != status:
            continue
        if category and category != "all" and (r.get("document_category") or "") != category:
            continue
        if flagged_only and not r.get("flagged_for_review"):
            continue
        if search:
            haystack = " ".join([
                str(r.get("req_code", "")),
                str(r.get("requirement", "")),
                str(r.get("description", "")),
                str(r.get("clause_number", "")),
                str(r.get("responsible_party", "")),
                str(r.get("responsible_dept", "")),
                str(r.get("filename", "")),
            ]).lower()
            if search not in haystack:
                continue
        filtered.append(r)

    return JSONResponse({
        "requirements": filtered,
        "summary": summarise_statuses(filtered),
        "total_unfiltered": len(reqs),
    })


async def api_update_requirement(request: Request) -> JSONResponse:
    req_id = int(request.path_params["req_id"])
    body = await request.json()
    status = body.get("status", "Pending")
    verification_status = body.get("verification_status", "Verified")
    flagged = bool(body.get("flagged_for_review", False))
    notes = body.get("verification_notes", "")

    await asyncio.to_thread(
        update_requirement_review,
        req_id, status, verification_status, flagged, notes
    )
    return JSONResponse({
        "updated": True,
        "req_id": req_id,
        "status": status,
        "verification_status": verification_status,
        "flagged_for_review": flagged,
        "verification_notes": notes,
    })


async def api_rematch_all_evidence(request: Request) -> JSONResponse:
    agent = get_agent()
    res = await asyncio.to_thread(agent.rematch_all_evidence)
    return JSONResponse(res)


async def api_match_single_evidence(request: Request) -> JSONResponse:
    req_id = int(request.path_params["req_id"])
    conn = get_connection()
    row = conn.execute("SELECT * FROM requirements WHERE id=?", (req_id,)).fetchone()
    conn.close()
    if not row:
        return JSONResponse({"error": "Requirement not found"}, status_code=404)
    req = dict(row)
    docs = get_all_documents()
    doc_ids = [d["id"] for d in docs]
    doc_name_map = {d["id"]: d["filename"] for d in docs}
    query = f"{req.get('requirement', '')} {req.get('supporting_evidence', '')}".strip()

    agent = get_agent()
    hits = await asyncio.to_thread(agent._rag.retrieve_across_docs, doc_ids, query, 5)
    candidates = [
        {
            "doc_id": h.get("doc_id"),
            "filename": doc_name_map.get(int(h["doc_id"]), f"Doc #{h['doc_id']}") if h.get("doc_id") else "",
            "page_number": h.get("page_number", 0),
            "score": round(float(h.get("score", 0.0)), 4),
            "text": h.get("text", ""),
        }
        for h in hits
    ]
    if candidates:
        best = candidates[0]
        await asyncio.to_thread(
            update_requirement_evidence,
            req_id, best["text"][:450], best["filename"], best["page_number"], best["score"]
        )
    return JSONResponse({"req_id": req_id, "candidates": candidates})


async def api_qa(request: Request) -> JSONResponse:
    body = await request.json()
    question = (body.get("question") or "").strip()
    doc_ids = body.get("doc_ids") or []
    if not question:
        return JSONResponse({"error": "Please enter a question."}, status_code=400)

    docs = get_all_documents()
    if not doc_ids:
        doc_ids = [d["id"] for d in docs]
    else:
        doc_ids = [int(x) for x in doc_ids]

    if not doc_ids:
        return JSONResponse({
            "answer": "No documents are uploaded yet. Please upload compliance PDFs first.",
            "sources": [],
        })

    agent = get_agent()
    res = await asyncio.to_thread(agent.ask, doc_ids, question)
    return JSONResponse(res)


async def api_export_csv(request: Request) -> Response:
    reqs = get_all_requirements()
    buf = io.StringIO()
    if reqs:
        fieldnames = list(reqs[0].keys())
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(reqs)
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="puravankara_compliance_tracker.csv"'},
    )


async def api_export_json(request: Request) -> Response:
    docs = [_serialize_doc(d) for d in get_all_documents()]
    reqs = get_all_requirements()
    payload = {
        "generated_at": datetime.now().isoformat(),
        "organization": "Puravankara Limited",
        "framework": "Agentic Document Intelligence Framework for Automated Compliance Tracking (RAG + LLM)",
        "summary": summarise_statuses(reqs),
        "documents": docs,
        "requirements": reqs,
    }
    return Response(
        content=json.dumps(payload, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="puravankara_compliance_report.json"'},
    )


async def index_page(request: Request) -> FileResponse:
    return FileResponse(str(WEB_DIR / "index.html"))


routes = [
    Route("/", index_page, methods=["GET"]),
    Route("/api/health", api_health, methods=["GET"]),
    Route("/api/dashboard", api_dashboard, methods=["GET"]),
    Route("/api/documents", api_list_documents, methods=["GET"]),
    Route("/api/documents/upload", api_upload_documents, methods=["POST"]),
    Route("/api/documents/process-samples", api_process_samples, methods=["POST"]),
    Route("/api/documents/{doc_id:int}/pdf", api_get_document_pdf, methods=["GET"]),
    Route("/api/documents/{doc_id:int}", api_delete_document, methods=["DELETE"]),
    Route("/api/jobs/{job_id:str}", api_job_status, methods=["GET"]),
    Route("/api/requirements", api_list_requirements, methods=["GET"]),
    Route("/api/requirements/{req_id:int}", api_update_requirement, methods=["PATCH"]),
    Route("/api/requirements/{req_id:int}/match-evidence", api_match_single_evidence, methods=["POST"]),
    Route("/api/evidence/match-all", api_rematch_all_evidence, methods=["POST"]),
    Route("/api/qa", api_qa, methods=["POST"]),
    Route("/api/export/csv", api_export_csv, methods=["GET"]),
    Route("/api/export/json", api_export_json, methods=["GET"]),
    Mount("/assets", StaticFiles(directory=str(WEB_DIR)), name="assets"),
]

app = Starlette(debug=False, routes=routes)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
