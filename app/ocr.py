"""
ocr.py — Document text extraction using PyMuPDF and Tesseract OCR.

Layer 2: Document Intelligence
  - Digital PDFs  → PyMuPDF (fitz)
  - Scanned PDFs  → Tesseract via pytesseract + Pillow
"""
from __future__ import annotations

import io
from pathlib import Path
from typing import Optional

import pymupdf as fitz  # PyMuPDF (new import style)

try:
    import pytesseract
    from PIL import Image
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False


# Minimum character count per page to consider it "digital" (not scanned)
_DIGITAL_THRESHOLD = 50


def _page_to_image(page: fitz.Page, dpi: int = 200) -> "Image.Image":
    """Render a PDF page to a PIL Image for OCR."""
    from PIL import Image as PILImage
    mat = fitz.Matrix(dpi / 72, dpi / 72)
    pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB)
    return PILImage.open(io.BytesIO(pix.tobytes("png")))


def extract_text_from_pdf(file_path: str | Path) -> list[dict]:
    """
    Extract text from each page of a PDF.

    Returns a list of dicts:
        { "page_number": int, "text": str, "ocr_used": bool }
    """
    file_path = Path(file_path)
    pages: list[dict] = []

    doc = fitz.open(str(file_path))
    for page_num, page in enumerate(doc, start=1):
        raw_text = page.get_text("text")

        if len(raw_text.strip()) >= _DIGITAL_THRESHOLD:
            # Digital page — use PyMuPDF output directly
            pages.append({
                "page_number": page_num,
                "text": raw_text,
                "ocr_used": False,
            })
        elif TESSERACT_AVAILABLE:
            # Scanned page — fall back to Tesseract
            try:
                img = _page_to_image(page)
                ocr_text = pytesseract.image_to_string(img, lang="eng")
                pages.append({
                    "page_number": page_num,
                    "text": ocr_text,
                    "ocr_used": True,
                })
            except Exception:
                pages.append({
                    "page_number": page_num,
                    "text": raw_text,
                    "ocr_used": False,
                })
        else:
            # Tesseract not installed — return whatever PyMuPDF found
            pages.append({
                "page_number": page_num,
                "text": raw_text,
                "ocr_used": False,
            })

    doc.close()
    return pages


def get_full_text(pages: list[dict]) -> str:
    """Concatenate all page texts into one string."""
    return "\n\n".join(
        f"[Page {p['page_number']}]\n{p['text']}" for p in pages
    )


def used_ocr(pages: list[dict]) -> bool:
    return any(p["ocr_used"] for p in pages)


def classify_document(filename: str, full_text: str) -> str:
    """
    Classify a compliance document type using filename signals first,
    then cover/opening text, then weighted keyword frequency across full text.
    """
    fname_lower = filename.lower()
    opening_lower = full_text[:1800].lower()
    text_lower = full_text.lower()

    categories = {
        "Building Approval":       ["building plan", "building approval", "building permit", "construction permit", "construction permission", "bbmp"],
        "Environmental Clearance": ["environmental clearance", "seiaa", "eia", "environment impact", "moef"],
        "Fire Safety Certificate": ["fire safety", "fire noc", "fire clearance", "fire and emergency", "fire service"],
        "Pollution Control":       ["pollution control", "pcb", "cpcb", "spcb", "kspcb", "consent to operate", "consent for establishment"],
        "Labour Compliance":       ["labour", "labor", "bocw", "pf", "esic", "provident fund", "epfo", "worker safety"],
        "Contract / Agreement":    ["construction contract", "contract compliance", "agreement", "contract", "mou", "memorandum"],
        "Government Regulation":   ["gazette", "notification", "regulation", "rera", "municipal corporations act"],
    }

    # 1. Filename match (highest confidence)
    for category, keywords in categories.items():
        if any(kw in fname_lower for kw in keywords):
            return category

    # 2. Cover / opening section match
    for category, keywords in categories.items():
        if any(kw in opening_lower for kw in keywords):
            return category

    # 3. Weighted keyword frequency across full text
    best_cat = "General Compliance Document"
    best_score = 0
    for category, keywords in categories.items():
        score = sum(text_lower.count(kw) for kw in keywords)
        if score > best_score:
            best_score = score
            best_cat = category

    return best_cat
