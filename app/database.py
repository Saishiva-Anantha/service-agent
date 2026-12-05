"""
database.py — Enhanced SQLite schema with clause, section, responsible party tracking.
"""
import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent.parent / "data" / "compliance.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE IF NOT EXISTS documents (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            filename            TEXT NOT NULL,
            doc_type            TEXT,
            upload_time         TEXT NOT NULL,
            page_count          INTEGER,
            ocr_used            INTEGER DEFAULT 0,
            file_path           TEXT,
            processing_stage    TEXT DEFAULT 'Indexed',
            file_size_kb        INTEGER DEFAULT 0,
            processing_time_sec REAL DEFAULT 0.0,
            project_name        TEXT DEFAULT 'Puravankara Meridian Heights — Phase II'
        );

        CREATE TABLE IF NOT EXISTS requirements (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            req_code            TEXT,
            document_id         INTEGER REFERENCES documents(id),
            requirement         TEXT,
            description         TEXT,
            document_category   TEXT,
            clause_number       TEXT DEFAULT '',
            section_heading     TEXT DEFAULT '',
            issue_date          TEXT,
            expiry_date         TEXT,
            due_date            TEXT DEFAULT '',
            responsible_party   TEXT,
            responsible_dept    TEXT DEFAULT '',
            responsible_person  TEXT DEFAULT '',
            supporting_evidence TEXT,
            conditions          TEXT,
            source_page         INTEGER,
            status              TEXT DEFAULT 'Pending',
            verification_status TEXT DEFAULT 'Unverified',
            flagged_for_review  INTEGER DEFAULT 0,
            extracted_at        TEXT,
            matched_evidence    TEXT DEFAULT '',
            evidence_doc        TEXT DEFAULT '',
            evidence_page       INTEGER DEFAULT 0,
            evidence_score      REAL DEFAULT 0.0,
            verification_notes  TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS chunks (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id     INTEGER REFERENCES documents(id),
            chunk_index     INTEGER,
            text            TEXT,
            page_number     INTEGER,
            section_heading TEXT DEFAULT '',
            clause_number   TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS activity_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type  TEXT,
            description TEXT,
            doc_id      INTEGER,
            created_at  TEXT
        );
    """)
    # Migrate existing DBs — add new columns if missing
    req_migrations = [
        ("req_code",            "TEXT DEFAULT ''"),
        ("clause_number",       "TEXT DEFAULT ''"),
        ("section_heading",     "TEXT DEFAULT ''"),
        ("due_date",            "TEXT DEFAULT ''"),
        ("responsible_dept",    "TEXT DEFAULT ''"),
        ("responsible_person",  "TEXT DEFAULT ''"),
        ("verification_status", "TEXT DEFAULT 'Unverified'"),
        ("matched_evidence",    "TEXT DEFAULT ''"),
        ("evidence_doc",        "TEXT DEFAULT ''"),
        ("evidence_page",       "INTEGER DEFAULT 0"),
        ("evidence_score",      "REAL DEFAULT 0.0"),
        ("verification_notes",  "TEXT DEFAULT ''"),
    ]
    doc_migrations = [
        ("processing_stage",    "TEXT DEFAULT 'Indexed'"),
        ("file_size_kb",        "INTEGER DEFAULT 0"),
        ("processing_time_sec", "REAL DEFAULT 0.0"),
        ("project_name",        "TEXT DEFAULT 'Puravankara Meridian Heights — Phase II'"),
    ]
    for col, defn in req_migrations:
        try:
            cur.execute(f"ALTER TABLE requirements ADD COLUMN {col} {defn}")
        except Exception:
            pass
    for col, defn in doc_migrations:
        try:
            cur.execute(f"ALTER TABLE documents ADD COLUMN {col} {defn}")
        except Exception:
            pass
    conn.commit()
    conn.close()


def insert_document(filename: str, doc_type: str, page_count: int,
                    ocr_used: bool, file_path: str, file_size_kb: int = 0,
                    processing_time_sec: float = 0.0,
                    project_name: str = "Puravankara Meridian Heights — Phase II") -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO documents (filename, doc_type, upload_time, page_count,
                                  ocr_used, file_path, processing_stage, file_size_kb,
                                  processing_time_sec, project_name)
           VALUES (?, ?, ?, ?, ?, ?, 'Indexed', ?, ?, ?)""",
        (filename, doc_type, datetime.now().isoformat(), page_count,
         int(ocr_used), file_path, file_size_kb, processing_time_sec, project_name)
    )
    doc_id = cur.lastrowid
    conn.commit()
    conn.close()
    _log("document_uploaded", f"Uploaded: {filename}", doc_id)
    return doc_id


def update_document_metrics(doc_id: int, processing_time_sec: float,
                            processing_stage: str = "Indexed") -> None:
    conn = get_connection()
    conn.execute(
        "UPDATE documents SET processing_time_sec=?, processing_stage=? WHERE id=?",
        (round(processing_time_sec, 2), processing_stage, doc_id),
    )
    conn.commit()
    conn.close()


def get_document_by_id(doc_id: int) -> dict | None:
    conn = get_connection()
    row = conn.execute("SELECT * FROM documents WHERE id=?", (doc_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def _next_req_code() -> str:
    conn = get_connection()
    n = conn.execute("SELECT COALESCE(MAX(id), 0) FROM requirements").fetchone()[0]
    conn.close()
    return f"REQ-{n+1:04d}"


def insert_requirement(doc_id: int, req: dict) -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO requirements
               (req_code, document_id, requirement, description, document_category,
                clause_number, section_heading, issue_date, expiry_date, due_date,
                responsible_party, responsible_dept, responsible_person,
                supporting_evidence, conditions, source_page,
                status, verification_status, flagged_for_review, extracted_at,
                matched_evidence, evidence_doc, evidence_page, evidence_score, verification_notes)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            _next_req_code(),
            doc_id,
            req.get("requirement", ""),
            req.get("description", ""),
            req.get("document_category", ""),
            req.get("clause_number", ""),
            req.get("section_heading", ""),
            req.get("issue_date", ""),
            req.get("expiry_date", ""),
            req.get("due_date", ""),
            req.get("responsible_party", ""),
            req.get("responsible_dept", ""),
            req.get("responsible_person", ""),
            req.get("supporting_evidence", ""),
            req.get("conditions", ""),
            req.get("source_page", 0),
            req.get("status", "Pending"),
            req.get("verification_status", "Unverified"),
            int(req.get("flagged_for_review", False)),
            datetime.now().isoformat(),
            req.get("matched_evidence", ""),
            req.get("evidence_doc", ""),
            int(req.get("evidence_page", 0) or 0),
            float(req.get("evidence_score", 0.0) or 0.0),
            req.get("verification_notes", ""),
        )
    )
    req_id = cur.lastrowid
    conn.commit()
    conn.close()
    return req_id


def update_requirement_status(req_id: int, status: str,
                               verification: str = None) -> None:
    conn = get_connection()
    if verification:
        conn.execute("UPDATE requirements SET status=?, verification_status=? WHERE id=?",
                     (status, verification, req_id))
    else:
        conn.execute("UPDATE requirements SET status=? WHERE id=?", (status, req_id))
    conn.commit()
    conn.close()


def update_requirement_evidence(req_id: int, matched_evidence: str,
                                evidence_doc: str, evidence_page: int,
                                evidence_score: float) -> None:
    conn = get_connection()
    conn.execute(
        """UPDATE requirements
           SET matched_evidence=?, evidence_doc=?, evidence_page=?, evidence_score=?
           WHERE id=?""",
        (matched_evidence, evidence_doc, int(evidence_page), float(evidence_score), req_id),
    )
    conn.commit()
    conn.close()


def update_requirement_review(req_id: int, status: str, verification_status: str,
                              flagged_for_review: bool, verification_notes: str = "") -> None:
    conn = get_connection()
    conn.execute(
        """UPDATE requirements
           SET status=?, verification_status=?, flagged_for_review=?, verification_notes=?
           WHERE id=?""",
        (status, verification_status, int(flagged_for_review), verification_notes, req_id),
    )
    conn.commit()
    conn.close()
    _log("human_verification", f"Verified REQ #{req_id} -> {status} ({verification_status})")


def insert_chunks(doc_id: int, chunks: list[dict]) -> None:
    conn = get_connection()
    conn.executemany(
        """INSERT INTO chunks (document_id, chunk_index, text, page_number,
                               section_heading, clause_number)
           VALUES (?,?,?,?,?,?)""",
        [(doc_id, c["chunk_index"], c["text"], c["page_number"],
          c.get("section_heading",""), c.get("clause_number","")) for c in chunks]
    )
    conn.commit()
    conn.close()


def get_all_documents() -> list[dict]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM documents ORDER BY upload_time DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_requirements_by_doc(doc_id: int) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM requirements WHERE document_id=?", (doc_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_requirements() -> list[dict]:
    conn = get_connection()
    rows = conn.execute("""
        SELECT r.*, d.filename
        FROM requirements r
        JOIN documents d ON r.document_id = d.id
        ORDER BY r.extracted_at DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_recent_activity(limit: int = 8) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM activity_log ORDER BY created_at DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def _log(event_type: str, description: str, doc_id: int = None) -> None:
    try:
        conn = get_connection()
        conn.execute(
            "INSERT INTO activity_log (event_type, description, doc_id, created_at) VALUES (?,?,?,?)",
            (event_type, description, doc_id, datetime.now().isoformat())
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


def delete_document(doc_id: int) -> None:
    conn = get_connection()
    name = conn.execute("SELECT filename FROM documents WHERE id=?", (doc_id,)).fetchone()
    conn.execute("DELETE FROM chunks WHERE document_id=?", (doc_id,))
    conn.execute("DELETE FROM requirements WHERE document_id=?", (doc_id,))
    conn.execute("DELETE FROM documents WHERE id=?", (doc_id,))
    conn.commit()
    conn.close()
    if name:
        _log("document_deleted", f"Deleted: {name[0]}", doc_id)
