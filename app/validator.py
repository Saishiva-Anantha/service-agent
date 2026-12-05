"""
validator.py — Compliance status rules engine.

Layer 5 (partial): Determines Completed / Pending / Missing / Expired
based on extracted fields and validation rules.
"""
from __future__ import annotations

from datetime import date
from utils import parse_date


def determine_status(req: dict) -> str:
    """
    Apply rule-based logic to classify a requirement's compliance status.

    Rules (in priority order):
      1. Expired  — expiry_date is in the past
      2. Completed — supporting_evidence is present AND issue_date is present
      3. Missing   — required evidence is explicitly absent
      4. Pending   — default / awaiting verification
    """
    expiry_text    = req.get("expiry_date", "").strip()
    issue_text     = req.get("issue_date", "").strip()
    evidence       = req.get("supporting_evidence", "").strip()
    requirement    = req.get("requirement", "").strip()
    flagged        = req.get("flagged_for_review", False)

    # 1 — Expired
    expiry_date = parse_date(expiry_text)
    if expiry_date and expiry_date < date.today():
        return "Expired"

    due_date = parse_date(req.get("due_date", "").strip())
    if due_date and due_date < date.today() and not parse_date(issue_text):
        return "Expired"

    # 2 — Missing (explicit signal)
    missing_keywords = ["not found", "missing", "not available",
                        "not provided", "absent", "not submitted",
                        "awaiting submission", "not yet obtained"]
    if any(kw in evidence.lower() for kw in missing_keywords):
        return "Missing"

    # 3 — Completed
    has_issue_date = bool(parse_date(issue_text))
    has_evidence   = bool(evidence) and evidence.lower() not in ("", "n/a", "none")
    has_matched    = bool(str(req.get("matched_evidence", "")).strip())

    if has_issue_date and (has_evidence or has_matched):
        return "Completed"

    # 4 — Pending (default)
    return "Pending"


def validate_requirements(requirements: list[dict]) -> list[dict]:
    """
    Run status determination on a list of requirement dicts.
    Adds/updates the 'status' field in-place and returns the list.
    """
    for req in requirements:
        req["status"] = determine_status(req)
    return requirements


def summarise_statuses(requirements: list[dict]) -> dict:
    """Return a count summary of statuses."""
    counts = {"Completed": 0, "Pending": 0, "Missing": 0, "Expired": 0}
    for req in requirements:
        status = req.get("status", "Pending")
        counts[status] = counts.get(status, 0) + 1
    counts["Total"] = len(requirements)
    return counts
