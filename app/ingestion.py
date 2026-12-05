"""
ingestion.py — Document upload handler.

Saves uploaded bytes to disk and triggers the agent pipeline.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from utils import UPLOAD_DIR


def save_uploaded_file(file_bytes: bytes, filename: str) -> Path:
    """Write uploaded bytes to the uploads directory and return the path."""
    dest = UPLOAD_DIR / filename
    # Avoid overwrite collision
    if dest.exists():
        stem   = dest.stem
        suffix = dest.suffix
        i = 1
        while dest.exists():
            dest = UPLOAD_DIR / f"{stem}_{i}{suffix}"
            i += 1
    dest.write_bytes(file_bytes)
    return dest


def list_uploaded_files() -> list[Path]:
    """Return all PDFs currently in the upload directory."""
    return sorted(UPLOAD_DIR.glob("*.pdf"))
