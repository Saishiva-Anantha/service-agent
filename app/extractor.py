"""
extractor.py — Enhanced LLM extraction with clause/section/department tracking.
"""
from __future__ import annotations
import json, re
from typing import Any
from google import genai
from google.genai import types
from pydantic import BaseModel, Field, field_validator
from utils import get_google_api_key, get_gemini_model, clean_text


class ComplianceRequirement(BaseModel):
    requirement: str         = Field(description="Short title")
    description: str         = Field(description="Full obligation description")
    document_category: str   = Field(description="Document type")
    clause_number: str       = Field(default="", description="Clause/section number e.g. Clause 4.2")
    section_heading: str     = Field(default="", description="Section title")
    issue_date: str          = Field(default="")
    expiry_date: str         = Field(default="")
    due_date: str            = Field(default="", description="Compliance deadline")
    responsible_party: str   = Field(default="")
    responsible_dept: str    = Field(default="", description="Responsible department")
    responsible_person: str  = Field(default="", description="Named individual if stated")
    supporting_evidence: str = Field(default="")
    conditions: str          = Field(default="")
    source_page: int         = Field(default=0)
    flagged_for_review: bool = Field(default=False)

    @field_validator("requirement", "description", mode="before")
    @classmethod
    def not_empty(cls, v: Any) -> str:
        if not v or str(v).strip() == "":
            raise ValueError("must not be empty")
        return str(v).strip()


EXTRACTION_PROMPT = """\
You are a senior compliance analyst for construction and real-estate projects.
Analyse the document text below and extract EVERY compliance requirement, obligation,
condition, deadline, and responsible party.

Return a JSON object: {{ "requirements": [ ... ] }}

Each item must contain exactly these fields:
  requirement         (string)  - Short title of requirement
  description         (string)  - Full description of the obligation
  document_category   (string)  - e.g. "Fire Safety", "Environmental Clearance"
  clause_number       (string)  - e.g. "Clause 4.2", "Section 3.1.b", or ""
  section_heading     (string)  - Section title if identifiable, else ""
  issue_date          (string)  - DD-MM-YYYY or ""
  expiry_date         (string)  - DD-MM-YYYY or ""
  due_date            (string)  - Compliance deadline DD-MM-YYYY or ""
  responsible_party   (string)  - Authority/party name or ""
  responsible_dept    (string)  - Department name or ""
  responsible_person  (string)  - Named individual or ""
  supporting_evidence (string)  - What evidence is required or ""
  conditions          (string)  - Any conditions/obligations or ""
  source_page         (integer) - Page number or 0
  flagged_for_review  (boolean) - true if extraction is uncertain

DOCUMENT TEXT:
{text}

Respond ONLY with valid JSON. No markdown fences. No explanation.
"""


class ComplianceExtractor:
    def __init__(self) -> None:
        self._client = genai.Client(api_key=get_google_api_key())

    def _clean_json(self, raw: str) -> dict:
        raw = re.sub(r"```(?:json)?", "", raw).strip().rstrip("`").strip()
        return json.loads(raw)

    def _extract_batch(self, text_batch: str) -> list[dict]:
        model_name = get_gemini_model()
        candidates = [model_name]
        for fallback in ("gemini-3.5-flash", "gemini-flash-latest", "gemini-3-flash-preview"):
            if fallback not in candidates:
                candidates.append(fallback)

        last_exc = None
        for m in candidates:
            try:
                response = self._client.models.generate_content(
                    model=m,
                    contents=EXTRACTION_PROMPT.format(text=text_batch),
                    config=types.GenerateContentConfig(
                        temperature=0.1,
                        response_mime_type="application/json",
                    ),
                )
                raw = self._clean_json(response.text)
                validated = []
                for r in raw.get("requirements", []):
                    try:
                        validated.append(ComplianceRequirement(**r).model_dump())
                    except Exception:
                        r["flagged_for_review"] = True
                        r.setdefault("requirement", "Unknown requirement")
                        r.setdefault("description", "")
                        r.setdefault("document_category", "Unknown")
                        validated.append(r)
                return validated
            except Exception as exc:
                last_exc = exc
                if "NOT_FOUND" in str(exc) or "404" in str(exc):
                    continue
                raise
        raise last_exc if last_exc else RuntimeError("No Gemini model succeeded")

    def extract(self, pages: list[dict], max_chars: int = 18000) -> list[dict]:
        batches: list[str] = []
        current = ""
        for page in pages:
            chunk = f"[Page {page['page_number']}]\n{clean_text(page['text'])}\n\n"
            if current and len(current) + len(chunk) > max_chars:
                batches.append(current)
                current = chunk
            else:
                current += chunk
        if current.strip():
            batches.append(current)

        if not batches:
            return []

        all_reqs: list[dict] = []
        seen_keys: set[tuple[str, str]] = set()
        try:
            for batch in batches:
                for item in self._extract_batch(batch):
                    key = (
                        str(item.get("requirement", "")).strip().lower(),
                        str(item.get("clause_number", "")).strip().lower(),
                    )
                    if key not in seen_keys:
                        seen_keys.add(key)
                        all_reqs.append(item)
            return all_reqs
        except Exception as exc:
            return [{"requirement": "Extraction error", "description": str(exc),
                     "document_category": "Unknown", "clause_number": "",
                     "section_heading": "", "issue_date": "", "expiry_date": "",
                     "due_date": "", "responsible_party": "", "responsible_dept": "",
                     "responsible_person": "", "supporting_evidence": "",
                     "conditions": "", "source_page": 0, "flagged_for_review": True}]
