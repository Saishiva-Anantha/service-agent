"""
utils.py — Shared helpers used across the pipeline.
"""
import os
import re
from pathlib import Path
from datetime import date, datetime
from dotenv import load_dotenv

load_dotenv()

# ── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent.parent
UPLOAD_DIR = BASE_DIR / "data" / "uploads"
VECTOR_DIR = BASE_DIR / "data" / "vector_store"
DB_PATH    = BASE_DIR / "data" / "compliance.db"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
VECTOR_DIR.mkdir(parents=True, exist_ok=True)


# ── API key & Model ──────────────────────────────────────────────────────────
def get_google_api_key() -> str:
    key = os.getenv("GOOGLE_API_KEY", "").strip()
    if not key or key == "your_gemini_api_key_here":
        raise EnvironmentError(
            "GOOGLE_API_KEY not set. Add it to a .env file in the project root."
        )
    return key


def get_gemini_model() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-3.5-flash").strip() or "gemini-3.5-flash"


# ── Date helpers ─────────────────────────────────────────────────────────────
def parse_date(text: str) -> date | None:
    if not text or text.strip().lower() in ("", "n/a", "none", "not stated"):
        return None
    fmts = ["%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%Y/%m/%d",
            "%d-%B-%Y", "%d-%b-%Y", "%d %B %Y", "%d %b %Y",
            "%B %d, %Y", "%d %B, %Y"]
    for fmt in fmts:
        try:
            return datetime.strptime(text.strip(), fmt).date()
        except ValueError:
            continue
    return None


def is_expired(expiry_text: str) -> bool:
    d = parse_date(expiry_text)
    if d is None:
        return False
    return d < date.today()


# ── Text helpers ─────────────────────────────────────────────────────────────
def clean_text(text: str) -> str:
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def chunk_text(text: str, chunk_size: int = 500,
               overlap: int = 100, page_number: int = 0) -> list[dict]:
    words = text.split()
    chunks = []
    idx = 0
    ci  = 0
    while idx < len(words):
        chunk_words = words[idx: idx + chunk_size]
        chunks.append({
            "chunk_index": ci,
            "text": " ".join(chunk_words),
            "page_number": page_number,
        })
        idx += chunk_size - overlap
        ci  += 1
    return chunks


# ── Status badge colours ──────────────────────────────────────────────────────
STATUS_COLOURS = {
    "Completed": "#28a745",
    "Pending":   "#ffc107",
    "Missing":   "#dc3545",
    "Expired":   "#6c757d",
}

def status_badge(status: str) -> str:
    colour = STATUS_COLOURS.get(status, "#17a2b8")
    return (
        f'<span style="background:{colour};color:#fff;padding:2px 10px;'
        f'border-radius:12px;font-size:0.8rem;font-weight:600;">{status}</span>'
    )
