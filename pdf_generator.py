"""
pdf_generator.py — Generates 5 professional sample compliance PDFs for Purvankara.

Run:  python pdf_generator.py
Output: data/uploads/sample_*.pdf
"""
from pathlib import Path
from datetime import datetime, date
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import ListFlowable, ListItem

# ── Purvankara colours ────────────────────────────────────────────────────────
NAVY   = colors.HexColor("#1B3A6B")
GOLD   = colors.HexColor("#C9A84C")
LIGHT  = colors.HexColor("#F5F7FA")
GREY   = colors.HexColor("#6B7280")
WHITE  = colors.white
RED    = colors.HexColor("#DC2626")

UPLOAD_DIR = Path(__file__).parent / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

W, H = A4


def _styles():
    s = getSampleStyleSheet()
    base = dict(fontName="Helvetica", fontSize=10, leading=14,
                spaceAfter=4, textColor=colors.HexColor("#1F2937"))
    styles = {
        "cover_title": ParagraphStyle("ct", fontName="Helvetica-Bold", fontSize=22,
            leading=28, textColor=WHITE, alignment=TA_CENTER, spaceAfter=8),
        "cover_sub":   ParagraphStyle("cs", fontName="Helvetica", fontSize=12,
            leading=16, textColor=colors.HexColor("#CBD5E1"), alignment=TA_CENTER, spaceAfter=6),
        "cover_meta":  ParagraphStyle("cm", fontName="Helvetica", fontSize=10,
            leading=14, textColor=GOLD, alignment=TA_CENTER, spaceAfter=4),
        "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=15,
            leading=20, textColor=NAVY, spaceBefore=18, spaceAfter=8),
        "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12,
            leading=16, textColor=NAVY, spaceBefore=12, spaceAfter=6),
        "h3": ParagraphStyle("h3", fontName="Helvetica-BoldOblique", fontSize=11,
            leading=15, textColor=colors.HexColor("#374151"), spaceBefore=8, spaceAfter=4),
        "body": ParagraphStyle("body", **base, alignment=TA_JUSTIFY),
        "clause": ParagraphStyle("clause", fontName="Helvetica-Bold", fontSize=10,
            leading=14, textColor=NAVY, spaceBefore=8, spaceAfter=2),
        "note": ParagraphStyle("note", fontName="Helvetica-Oblique", fontSize=9,
            leading=13, textColor=GREY, spaceBefore=4, spaceAfter=4),
        "toc": ParagraphStyle("toc", fontName="Helvetica", fontSize=10,
            leading=16, textColor=colors.HexColor("#1F2937"), spaceAfter=2),
        "warning": ParagraphStyle("warn", fontName="Helvetica-Bold", fontSize=9,
            leading=13, textColor=RED, alignment=TA_CENTER),
    }
    return styles


def _header_footer(canvas, doc):
    canvas.saveState()
    # Header bar
    canvas.setFillColor(NAVY)
    canvas.rect(0, H - 1.4*cm, W, 1.4*cm, fill=1, stroke=0)
    canvas.setFillColor(GOLD)
    canvas.rect(0, H - 1.55*cm, W, 0.15*cm, fill=1, stroke=0)
    canvas.setFont("Helvetica-Bold", 9)
    canvas.setFillColor(WHITE)
    canvas.drawString(1.5*cm, H - 1.0*cm, "PURVANKARA LIMITED")
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(W - 1.5*cm, H - 1.0*cm,
                           f"SYNTHETIC SAMPLE — FOR DEMONSTRATION ONLY")
    # Footer
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, W, 1.1*cm, fill=1, stroke=0)
    canvas.setFillColor(GOLD)
    canvas.rect(0, 1.1*cm, W, 0.1*cm, fill=1, stroke=0)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(WHITE)
    canvas.drawString(1.5*cm, 0.4*cm, f"Page {doc.page}")
    canvas.drawCentredString(W/2, 0.4*cm, "CONFIDENTIAL — INTERNAL USE ONLY")
    canvas.drawRightString(W - 1.5*cm, 0.4*cm,
                           f"Generated: {date.today().strftime('%d-%b-%Y')}")
    canvas.restoreState()


def _cover_page(doc_num, title, subtitle, ref_no, date_str, s):
    story = []
    # Navy cover block
    cover_table = Table([[""]], colWidths=[W - 4*cm], rowHeights=[9*cm])
    cover_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), NAVY),
        ("ROUNDEDCORNERS", [8]),
    ]))
    story.append(Spacer(1, 2*cm))
    story.append(Paragraph("PURVANKARA LIMITED", ParagraphStyle(
        "pl", fontName="Helvetica-Bold", fontSize=11, textColor=GOLD,
        alignment=TA_CENTER, spaceAfter=6)))
    story.append(Paragraph("Compliance &amp; Regulatory Affairs Division", ParagraphStyle(
        "pl2", fontName="Helvetica", fontSize=10, textColor=GREY, alignment=TA_CENTER, spaceAfter=20)))

    story.append(Paragraph(f"Document No: {ref_no}", s["cover_meta"]))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(title, s["cover_title"]))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(subtitle, s["cover_sub"]))
    story.append(Spacer(1, 0.5*cm))

    meta = [
        ["Project:", "Purvankara Meridian Heights — Phase II"],
        ["Location:", "Sarjapur Road, Bengaluru — 560 034"],
        ["Reference No:", ref_no],
        ["Issued By:", "Purvankara Compliance Team"],
        ["Date of Issue:", date_str],
        ["Version:", "1.0 — Final"],
    ]
    mt = Table(meta, colWidths=[4*cm, 10*cm])
    mt.setStyle(TableStyle([
        ("FONTNAME",   (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTNAME",   (1,0), (1,-1), "Helvetica"),
        ("FONTSIZE",   (0,0), (-1,-1), 10),
        ("TEXTCOLOR",  (0,0), (0,-1), NAVY),
        ("TEXTCOLOR",  (1,0), (1,-1), colors.HexColor("#1F2937")),
        ("TOPPADDING", (0,0), (-1,-1), 5),
        ("BOTTOMPADDING",(0,0),(-1,-1), 5),
        ("LINEBELOW",  (0,0), (-1,-2), 0.5, colors.HexColor("#E5E7EB")),
    ]))
    story.append(mt)
    story.append(Spacer(1, 0.6*cm))
    story.append(Paragraph(
        "⚠ SYNTHETIC SAMPLE DOCUMENT — FOR DEMONSTRATION AND TESTING ONLY. "
        "This document does not constitute a genuine government approval, "
        "regulatory certificate, or legally binding instrument.",
        s["warning"]))
    story.append(PageBreak())
    return story


def _toc(sections, s):
    story = [Paragraph("Table of Contents", s["h1"]),
             HRFlowable(width="100%", thickness=1.5, color=GOLD, spaceAfter=10)]
    for i, (num, title, page) in enumerate(sections):
        txt = f"<b>{num}</b>&nbsp;&nbsp;&nbsp;{title}"
        story.append(Paragraph(txt, s["toc"]))
    story.append(PageBreak())
    return story


def _section(num, title, s):
    return [
        Spacer(1, 0.3*cm),
        Paragraph(f"{num}. {title}", s["h1"]),
        HRFlowable(width="100%", thickness=1, color=GOLD, spaceAfter=6),
    ]


def _clause(num, title, body, s):
    return [
        Paragraph(f"Clause {num} — {title}", s["clause"]),
        Paragraph(body, s["body"]),
        Spacer(1, 0.2*cm),
    ]


def _checklist(items, s):
    rows = [["#", "Requirement", "Responsible", "Status"]]
    for i, (req, resp, status) in enumerate(items, 1):
        rows.append([str(i), req, resp, status])
    t = Table(rows, colWidths=[1*cm, 9*cm, 4*cm, 3*cm])
    colour_map = {"Compliant": colors.HexColor("#D1FAE5"),
                  "Pending":   colors.HexColor("#FEF3C7"),
                  "Required":  colors.HexColor("#DBEAFE")}
    style = [
        ("BACKGROUND",    (0,0), (-1,0), NAVY),
        ("TEXTCOLOR",     (0,0), (-1,0), WHITE),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 9),
        ("ALIGN",         (0,0), (0,-1), "CENTER"),
        ("ALIGN",         (3,0), (3,-1), "CENTER"),
        ("GRID",          (0,0), (-1,-1), 0.5, colors.HexColor("#E5E7EB")),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [WHITE, LIGHT]),
    ]
    for i, (_, _, st) in enumerate(items, 1):
        if st in colour_map:
            style.append(("BACKGROUND", (3,i), (3,i), colour_map[st]))
    t.setStyle(TableStyle(style))
    return [Paragraph("Compliance Checklist", s["h2"]), t, Spacer(1, 0.5*cm)]


# ═══════════════════════════════════════════════════════════════════════════
# DOCUMENT 1 — Building Plan Approval
# ═══════════════════════════════════════════════════════════════════════════
def gen_doc1():
    s = _styles()
    path = str(UPLOAD_DIR / "DOC1_Building_Plan_Approval.pdf")
    doc = SimpleDocTemplate(path, pagesize=A4,
                            topMargin=2*cm, bottomMargin=1.8*cm,
                            leftMargin=2*cm, rightMargin=2*cm)
    story = []
    story += _cover_page(1,
        "Building Plan Approval &amp;<br/>Construction Permit",
        "Purvankara Meridian Heights — Phase II",
        "BPA/2024/BBMP/MH2/0047", "12-March-2024", s)
    story += _toc([
        ("1","Project Overview &amp; Site Details","3"),
        ("2","Approved Building Plans","4"),
        ("3","Building Setbacks &amp; Floor Area Ratio","5"),
        ("4","Height Restrictions &amp; Structural Requirements","6"),
        ("5","Construction Permit Conditions","7"),
        ("6","Inspection Schedule &amp; Requirements","8"),
        ("7","Approval Validity &amp; Renewal","9"),
        ("8","Fire Safety Pre-Approval Conditions","10"),
        ("9","Environmental Compliance Pre-Conditions","11"),
        ("10","Compliance Checklist","12"),
    ], s)

    # Section 1
    story += _section("1","Project Overview &amp; Site Details", s)
    story.append(Paragraph("1.1 Project Identification", s["h2"]))
    story.append(Paragraph(
        "This Building Plan Approval is issued by the Bruhat Bengaluru Mahanagara Palike (BBMP) "
        "under the provisions of the Karnataka Municipal Corporations Act, 1976, and the "
        "Karnataka Town and Country Planning Act, 1961. The approval is granted to "
        "<b>Purvankara Limited</b> for the development of a residential complex designated "
        "\"Purvankara Meridian Heights — Phase II\" on Survey No. 142/3A, 142/3B, Sarjapur Road, "
        "Bengaluru — 560 034.", s["body"]))
    story += _clause("1.1","Site Area and Boundaries",
        "Total site area: 3.24 acres (13,112 sq.m). The site is bounded on the North by "
        "Sarjapur Main Road (60-ft wide), on the South by residential plots, on the East by "
        "storm water drain, and on the West by existing commercial development. "
        "Encumbrance certificate verified up to 15-Feb-2024. Survey sketch approved by "
        "Licensed Surveyor (Reg. No. KA/LS/2019/0341).", s)
    story += _clause("1.2","Proposed Development",
        "Construction of 3 residential towers (Tower A: G+22, Tower B: G+22, Tower C: G+18) "
        "comprising 324 residential units, podium parking for 486 vehicles, amenity floor, "
        "clubhouse (1,200 sq.m), and landscaped open spaces. Total built-up area: 54,860 sq.m.", s)
    story += _clause("1.3","Applicable Regulations",
        "Development governed by BBMP Revised Master Plan 2031, Zonal Regulations for "
        "Residential Zone R3, National Building Code of India 2016 (NBC 2016), "
        "Karnataka Fire Services Act 1964, and Environment Protection Act 1986.", s)

    # Section 2
    story += _section("2","Approved Building Plans", s)
    story.append(Paragraph(
        "The following architectural and structural drawings have been reviewed and approved "
        "by the BBMP Building Plan Approval Section. All construction must strictly conform "
        "to the approved plans. Any deviation requires prior written approval.", s["body"]))
    story += _clause("2.1","Drawing Register",
        "Approved drawings include: Architectural Plans (Drawing Nos. ARCH-001 to ARCH-048), "
        "Structural Plans (STR-001 to STR-036), MEP Drawings (MEP-001 to MEP-022), "
        "Landscape Plans (LS-001 to LS-008). All plans bear the seal of the Licensed "
        "Structural Engineer (Reg. No. KA/SE/2015/0892).", s)
    story += _clause("2.2","Plan Validity",
        "Approved building plans are valid for 36 months from the date of this approval "
        "(i.e., until 11-March-2027). Construction must commence within 12 months "
        "(by 11-March-2025) failing which approval lapses automatically.", s)
    story += _clause("2.3","As-Built Drawing Submission",
        "The developer must submit as-built drawings to BBMP within 60 days of obtaining "
        "the Occupancy Certificate. As-built drawings must reflect all approved deviations "
        "and must be certified by the Licensed Architect (Reg. No. KA/ARCH/2012/0567).", s)

    # Section 3
    story += _section("3","Building Setbacks &amp; Floor Area Ratio", s)
    story += _clause("3.1","Mandatory Setbacks",
        "Front setback (from Sarjapur Road boundary): minimum 6.0 metres. "
        "Rear setback: minimum 3.0 metres. Side setbacks: minimum 3.0 metres each. "
        "No construction, temporary structure, or encroachment is permitted within the "
        "mandatory setback zones.", s)
    story += _clause("3.2","Floor Area Ratio",
        "Permissible FAR: 3.25 (as per BBMP Revised Master Plan 2031 for R3 Zone). "
        "Approved FAR utilisation: 3.18. Additional FAR incentive of 0.07 granted for "
        "Green Building compliance (IGBC Gold Rating pre-commitment). "
        "Total permissible built-up area: 42,814 sq.m (excluding basement and parking).", s)
    story += _clause("3.3","Ground Coverage",
        "Maximum permissible ground coverage: 40% of site area (5,245 sq.m). "
        "Approved ground coverage: 38.4% (5,038 sq.m). Open space requirement: "
        "minimum 25% of site area shall be maintained as green/open space.", s)

    # Section 4
    story += _section("4","Height Restrictions &amp; Structural Requirements", s)
    story += _clause("4.1","Maximum Permissible Height",
        "Maximum building height approved: 72.5 metres (Tower A &amp; B, G+22 floors). "
        "Tower C maximum height: 62.0 metres (G+18 floors). Heights are measured from "
        "finished road level to topmost habitable floor slab. Terrace water tanks, "
        "lift machine rooms, and architectural features may project up to 4.5 metres "
        "above the approved maximum height.", s)
    story += _clause("4.2","Structural Safety Certificate",
        "A Structural Safety Certificate from a Qualified Structural Engineer must be "
        "submitted at: (a) plinth level, (b) every 5th floor, (c) roof slab level, and "
        "(d) prior to Occupancy Certificate application. Certificate format as per "
        "BBMP Circular No. CE/BP/2023/114 dated 08-Sep-2023.", s)
    story += _clause("4.3","Seismic Design Requirements",
        "The structure must comply with IS 1893:2016 (Part 1) for Seismic Zone III. "
        "Special Moment Resisting Frame (SMRF) or equivalent system required. "
        "Soil investigation report (Ref: GEO/2023/MH2/001) confirms medium dense sand "
        "with safe bearing capacity of 18 T/sq.m at 2.5 m depth.", s)

    # Section 5
    story += _section("5","Construction Permit Conditions", s)
    story += _clause("5.1","Commencement Notice",
        "The developer must submit a written Commencement Notice to BBMP at least "
        "7 working days before beginning any excavation or construction activity. "
        "Commencement Notice must be accompanied by: proof of appointment of Licensed "
        "Site Supervisor, copy of approved building plans, and payment receipt for "
        "scrutiny fees (₹18,42,000 paid vide DD No. 847291 dated 10-Mar-2024).", s)
    story += _clause("5.2","Hoarding and Site Protection",
        "Adequate hoarding of minimum 2.4 m height must be erected along all boundaries "
        "before commencement. Anti-dust nets, wheel wash facilities, and debris chutes "
        "must be in place before any construction above ground floor level.", s)
    story += _clause("5.3","Construction Hours",
        "Construction activities are permitted only between 07:00 and 20:00 on weekdays "
        "and 07:00 to 17:00 on Saturdays. No construction activity is permitted on Sundays "
        "and public holidays without prior written permission from BBMP.", s)
    story += _clause("5.4","Rain Water Harvesting",
        "Rain Water Harvesting system of minimum capacity 112,000 litres must be installed "
        "as per BBMP Rainfall Harvesting Rules 2009. Completion certificate for RWH system "
        "required before Occupancy Certificate is issued.", s)

    # Section 6
    story += _section("6","Inspection Schedule &amp; Requirements", s)
    story += _clause("6.1","Mandatory Inspections",
        "BBMP inspections are mandatory at the following stages: "
        "(i) Post-foundation: within 7 days of completing foundation, "
        "(ii) Plinth level: before commencing superstructure, "
        "(iii) Every alternate floor, "
        "(iv) Roof level, "
        "(v) Pre-occupancy: 15 days before OC application. "
        "Developer must provide 5 working days notice for each inspection.", s)
    story += _clause("6.2","Third Party Quality Inspection",
        "An independent Third Party Quality Inspection agency (approved by BBMP) must "
        "be appointed within 30 days of commencement. Quarterly inspection reports must "
        "be submitted to BBMP. Agency: M/s QualCheck Engineers Pvt Ltd (BBMP Reg. No. "
        "BBMP/TPIA/2022/078).", s)

    # Section 7
    story += _section("7","Approval Validity &amp; Renewal", s)
    story += _clause("7.1","Validity Period",
        "This Building Plan Approval is valid until <b>11-March-2027</b>. "
        "Renewal application must be submitted at least 90 days before expiry "
        "along with construction progress photographs, structural safety certificate, "
        "and renewal fee of ₹5,20,000.", s)
    story += _clause("7.2","Lapse Conditions",
        "This approval shall lapse if: (a) construction is not commenced within 12 months, "
        "(b) construction is abandoned for a continuous period exceeding 24 months, "
        "(c) material deviation from approved plans is detected.", s)

    # Section 8 — Fire Safety Pre-Conditions
    story += _section("8","Fire Safety Pre-Approval Conditions", s)
    story += _clause("8.1","NOC from Karnataka Fire Services",
        "No Objection Certificate from the Karnataka Fire and Emergency Services (Ref: "
        "FSC/2024/CFO/078) must be obtained before commencing construction above "
        "10 metres height. Fire NOC validity: 36 months.", s)
    story += _clause("8.2","Fire Escape Staircase",
        "Minimum 2 fire escape staircases per tower, each of minimum 1.5 m width, "
        "pressurised, with self-closing fire-rated doors (2-hour rated) at every floor. "
        "Staircases must be accessible from every dwelling unit within 30 metres travel.", s)

    # Section 9 — Environmental
    story += _section("9","Environmental Compliance Pre-Conditions", s)
    story += _clause("9.1","Environmental Clearance",
        "Environmental Clearance from MoEF&amp;CC (Ref: EC/2024/MoEF/045) must be "
        "maintained valid throughout the construction period. Any activity in violation "
        "of EC conditions will result in automatic suspension of this Building Plan Approval.", s)
    story += _clause("9.2","Sewage Treatment Plant",
        "An on-site Sewage Treatment Plant of minimum 300 KLD capacity must be commissioned "
        "before first Occupancy Certificate is issued. STP must comply with Karnataka "
        "State Pollution Control Board standards (KSPCB/ENV/2024/STDWQ/012).", s)

    # Section 10 — Checklist
    story += _section("10","Compliance Checklist", s)
    story += _checklist([
        ("Structural Safety Certificate — Plinth Level","Site Engineer","Required"),
        ("Commencement Notice to BBMP","Project Manager","Required"),
        ("Site Hoarding &amp; Safety Measures","Safety Officer","Required"),
        ("Fire NOC from Karnataka Fire Services","Legal &amp; Compliance","Pending"),
        ("Third Party Quality Inspector Appointment","QA Manager","Pending"),
        ("Rain Water Harvesting System Installation","MEP Team","Pending"),
        ("Environmental Clearance Validity Check","Environment Team","Compliant"),
        ("Structural Safety Cert — Every 5th Floor","Structural Engg.","Required"),
        ("As-Built Drawing Submission Post-OC","Architect","Pending"),
        ("Occupancy Certificate Application","Legal Team","Pending"),
        ("STP Commissioning","MEP Team","Pending"),
        ("IGBC Gold Rating Submission","Green Building Consultant","Pending"),
    ], s)

    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    print(f"  ✓ Generated: {path}")
    return path


# ═══════════════════════════════════════════════════════════════════════════
# DOCUMENT 2 — Environmental Clearance
# ═══════════════════════════════════════════════════════════════════════════
def gen_doc2():
    s = _styles()
    path = str(UPLOAD_DIR / "DOC2_Environmental_Clearance.pdf")
    doc = SimpleDocTemplate(path, pagesize=A4,
                            topMargin=2*cm, bottomMargin=1.8*cm,
                            leftMargin=2*cm, rightMargin=2*cm)
    story = []
    story += _cover_page(2,
        "Environmental Clearance &amp;<br/>Environmental Management Plan",
        "Ministry of Environment, Forest &amp; Climate Change",
        "EC/2024/MoEF/045", "28-February-2024", s)
    story += _toc([
        ("1","Project Description","3"),("2","Environmental Clearance Conditions","4"),
        ("3","Air Quality Management","5"),("4","Water Resources Management","6"),
        ("5","Solid Waste Management","7"),("6","Green Building Requirements","8"),
        ("7","Environmental Monitoring Plan","9"),("8","Reporting Obligations","10"),
        ("9","Compliance Deadlines","11"),("10","Penalty Provisions","12"),
        ("11","Environmental Management Checklist","13"),
    ], s)

    story += _section("1","Project Description", s)
    story += _clause("1.1","Project Category",
        "The project falls under Category B1 as per EIA Notification 2006 "
        "(S.O. 1533(E)) — Construction of residential apartment complex with built-up "
        "area exceeding 20,000 sq.m. Total built-up area: 54,860 sq.m. "
        "Project Proponent: Purvankara Limited, CIN: L45200KA1986PLC006877.", s)
    story += _clause("1.2","Site Ecology",
        "Site is previously disturbed agricultural land. No primary forest, wetlands, "
        "or notified wildlife areas within 10 km radius. Nearest water body: "
        "Varthur Lake (3.2 km). No protected species habitat identified in ecological survey "
        "conducted by M/s EcoSurvey India (Report No. ESI/2023/BLR/0892, Oct 2023).", s)

    story += _section("2","Environmental Clearance Conditions", s)
    story += _clause("2.1","General Conditions",
        "This Environmental Clearance is granted subject to strict compliance with all "
        "conditions specified herein and the EIA Notification 2006, as amended. "
        "The EC is project-specific and site-specific. Any expansion or change in project "
        "scope requires fresh EC application.", s)
    story += _clause("2.2","EC Validity",
        "This Environmental Clearance is valid for <b>7 years</b> from the date of issue "
        "(i.e., until 27-February-2031). The project must be completed or substantially "
        "completed within this period.", s)
    story += _clause("2.3","Disclosure Requirements",
        "The EC number and conditions must be prominently displayed at the construction "
        "site. All marketing materials, brochures, and advertisements must carry the "
        "EC reference number. Non-disclosure is a punishable offence under EPA 1986.", s)

    story += _section("3","Air Quality Management", s)
    story += _clause("3.1","Dust Suppression",
        "Water sprinkling must be carried out at the construction site at least "
        "3 times daily during dry weather. All vehicles carrying construction material "
        "must be covered. Diesel generators must comply with CPCB emission norms and "
        "must use Ultra Low Sulphur Diesel (ULSD) only.", s)
    story += _clause("3.2","Ambient Air Quality Monitoring",
        "Ambient air quality monitoring (PM10, PM2.5, NOx, SOx) must be conducted "
        "quarterly at 2 locations: construction site boundary and nearest sensitive "
        "receptor (school/hospital). Reports to be submitted to KSPCB within 15 days "
        "of each monitoring cycle.", s)
    story += _clause("3.3","Emission Standards",
        "PM10 must not exceed 100 µg/m³ (24-hour average). PM2.5 must not exceed "
        "60 µg/m³ (24-hour average) as per CPCB National Ambient Air Quality "
        "Standards 2009. Exceedance triggers immediate remedial action.", s)

    story += _section("4","Water Resources Management", s)
    story += _clause("4.1","Water Source Approval",
        "Construction water must be sourced from BWSSB-approved connection or approved "
        "tanker suppliers. No extraction from open wells or borewells without CGWB "
        "permission. Daily water consumption must not exceed 125 KLD during construction.", s)
    story += _clause("4.2","Construction Wastewater",
        "All construction wastewater including cement wash, concrete washout, and "
        "dewatering must be collected in sedimentation tanks and treated before "
        "disposal. Zero liquid discharge from construction site. "
        "pH of treated water must be 6.5–8.5 before discharge.", s)
    story += _clause("4.3","Sewage Treatment",
        "During operational phase, Sewage Treatment Plant (300 KLD capacity) must "
        "treat all wastewater to Tertiary level. Treated water to be reused for "
        "landscaping (minimum 80%) and flushing (minimum 20%). "
        "No treated wastewater to be discharged into storm water drains.", s)

    story += _section("5","Solid Waste Management", s)
    story += _clause("5.1","Construction Waste",
        "Construction and Demolition (C&amp;D) waste must be managed as per C&amp;D "
        "Waste Management Rules 2016. Inert waste (concrete, bricks, sand): recycling "
        "facility on-site or authorised recycling centre. Hazardous waste "
        "(paint, chemicals): authorised TSDF facility only.", s)
    story += _clause("5.2","Operational Municipal Solid Waste",
        "Municipal Solid Waste from operational phase: wet waste — composting on-site "
        "(biogas plant recommended); dry waste — segregated collection and handover to "
        "authorised recyclers. E-waste collection points in common areas.", s)

    story += _section("6","Green Building Requirements", s)
    story += _clause("6.1","IGBC Compliance",
        "Project has pre-committed to IGBC Green Homes Gold Rating. "
        "IGBC registration (Ref: IGBC/GH/2023/BLR/0441) confirmed. "
        "Final IGBC certification must be obtained within 12 months of Occupancy "
        "Certificate. Failure to obtain certification will result in EC violation notice.", s)
    story += _clause("6.2","Energy Efficiency",
        "Building envelope to comply with ECBC 2017 requirements. "
        "Solar water heating system for minimum 50% of hot water requirement "
        "must be installed. Solar PV panels of minimum 150 kWp capacity "
        "must be installed on rooftop.", s)

    story += _section("7","Environmental Monitoring Plan", s)
    story += _clause("7.1","Monitoring Frequency",
        "Air quality: quarterly. Water quality (groundwater): half-yearly. "
        "Noise levels: quarterly. Soil quality: annually. "
        "All monitoring by NABL accredited laboratory. Reports to KSPCB within 15 days.", s)
    story += _clause("7.2","Environment Management Cell",
        "A dedicated Environment Management Cell must be established with minimum "
        "1 Environmental Officer (qualification: M.Sc. Environmental Science or equivalent). "
        "Contact details of Environmental Officer must be submitted to MoEF and KSPCB.", s)

    story += _section("8","Reporting Obligations", s)
    story += _clause("8.1","Half-Yearly Compliance Reports",
        "Half-yearly Environmental Compliance Reports (ECR) must be submitted to "
        "MoEF Regional Office, Bengaluru, and KSPCB by 30-June and 31-December every year. "
        "ECR format as specified in MoEF OM No. J-11013/41/2006-IA.II(I) dated 04-Aug-2009.", s)
    story += _clause("8.2","Incident Reporting",
        "Any environmental incident (oil spill, air quality exceedance, water contamination) "
        "must be reported to KSPCB within 24 hours and to MoEF within 48 hours. "
        "Written incident report within 7 days.", s)

    story += _section("9","Compliance Deadlines", s)
    rows = [["Obligation","Deadline","Authority"],
            ["Environmental Officer Appointment","30-April-2024","KSPCB"],
            ["First Air Quality Monitoring Report","30-June-2024","KSPCB"],
            ["C&D Waste Management Plan Submission","30-April-2024","BBMP"],
            ["First Half-Yearly ECR","30-June-2024","MoEF"],
            ["IGBC Registration Confirmation","30-March-2024","IGBC"],
            ["STP Commissioning","Before 1st OC","KSPCB"],
            ["IGBC Gold Certification","12 months post-OC","IGBC"],
            ["Solar PV Installation","Before 1st OC","BESCOM"],]
    dt = Table(rows, colWidths=[8*cm, 4*cm, 4*cm])
    dt.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),WHITE),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),9),
        ("GRID",(0,0),(-1,-1),0.5,colors.HexColor("#E5E7EB")),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[WHITE,LIGHT]),
        ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5),
    ]))
    story.append(dt)

    story += _section("10","Penalty Provisions", s)
    story += _clause("10.1","Non-Compliance Consequences",
        "Non-compliance with EC conditions may result in: (a) Closure notice by KSPCB, "
        "(b) Suspension or revocation of EC by MoEF, (c) Prosecution under EPA 1986 "
        "(penalty up to ₹1,00,000 for first offence, up to ₹5,000 per day for continuing "
        "offence), (d) Publication in Official Gazette as defaulter.", s)

    story += _section("11","Environmental Management Checklist", s)
    story += _checklist([
        ("Environmental Officer Appointment","HR &amp; Compliance","Pending"),
        ("NABL Lab Contract for Monitoring","Environment Team","Pending"),
        ("Dust Suppression System Installation","Site Manager","Required"),
        ("C&D Waste Management Contract","Procurement","Pending"),
        ("IGBC Registration Confirmed","Green Building Team","Compliant"),
        ("Solar PV Design Approved","MEP Team","Pending"),
        ("STP Design Submitted to KSPCB","MEP Team","Pending"),
        ("First Air Quality Monitoring","Environment Officer","Pending"),
        ("Half-Yearly ECR — June 2024","Environment Officer","Pending"),
    ], s)

    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    print(f"  ✓ Generated: {path}")
    return path


# ═══════════════════════════════════════════════════════════════════════════
# DOCUMENT 3 — Fire Safety
# ═══════════════════════════════════════════════════════════════════════════
def gen_doc3():
    s = _styles()
    path = str(UPLOAD_DIR / "DOC3_Fire_Safety_Compliance.pdf")
    doc = SimpleDocTemplate(path, pagesize=A4,
                            topMargin=2*cm, bottomMargin=1.8*cm,
                            leftMargin=2*cm, rightMargin=2*cm)
    story = []
    story += _cover_page(3,
        "Fire &amp; Life Safety<br/>Compliance Document",
        "Karnataka Fire &amp; Emergency Services — NOC Conditions",
        "FSC/2024/CFO/BLR/078", "15-February-2024", s)
    story += _toc([
        ("1","Scope and Applicability","3"),("2","Fire Exit and Escape Routes","4"),
        ("3","Fire Detection and Alarm Systems","5"),("4","Fire Suppression Systems","6"),
        ("5","Emergency Evacuation Plan","7"),("6","Fire Department Inspection Schedule","8"),
        ("7","Fire Safety Certificate Conditions","9"),("8","Maintenance Requirements","10"),
        ("9","Fire Safety Training Obligations","11"),("10","Compliance Checklist","12"),
    ], s)

    story += _section("1","Scope and Applicability", s)
    story += _clause("1.1","Legal Basis",
        "This Fire Safety Compliance Document is issued pursuant to the Karnataka Fire "
        "Services Act 1964, as amended, and the National Building Code of India 2016 "
        "Part 4 (Fire and Life Safety). This NOC is mandatory before commencement of "
        "construction above 15 metres height.", s)
    story += _clause("1.2","Building Classification",
        "Building Type: Residential High-Rise (Group A — Residential, Sub-Group A-2). "
        "Height: 72.5 m (Tower A &amp; B), 62.0 m (Tower C). "
        "Occupancy Load: 1,296 persons (Tower A&amp;B), 648 persons (Tower C). "
        "Fire Resistance Required: 2 hours minimum for all structural elements.", s)

    story += _section("2","Fire Exit and Escape Routes", s)
    story += _clause("2.1","Number of Fire Exits",
        "Each tower must have minimum 2 protected fire escape staircases. "
        "Maximum travel distance from any point to nearest fire exit: 30 metres. "
        "Minimum staircase width: 1.5 metres clear. No obstruction permitted in "
        "escape routes at any time.", s)
    story += _clause("2.2","Exit Signage",
        "Illuminated exit signs (minimum 50 lux) must be installed above all fire exit "
        "doors and at every change of direction in escape routes. Signs must remain "
        "illuminated for minimum 90 minutes on battery backup.", s)
    story += _clause("2.3","Fire Doors",
        "All fire exit doors must be 2-hour fire-rated (IS 3614 compliant), "
        "self-closing, outward-opening, with panic hardware. Doors must not be locked "
        "or obstructed. Monthly inspection log must be maintained.", s)

    story += _section("3","Fire Detection and Alarm Systems", s)
    story += _clause("3.1","Addressable Fire Alarm System",
        "An addressable analogue fire detection and alarm system must be installed "
        "throughout all towers, basements, and common areas. Minimum 1 smoke detector "
        "per 60 sq.m in common areas. Heat detectors in kitchen areas. "
        "System must comply with IS 2189:2008.", s)
    story += _clause("3.2","Fire Control Room",
        "A 24×7 staffed Fire Control Room must be established with annunciator panel, "
        "CCTV monitoring, intercom system, and direct connection to Karnataka Fire "
        "Services emergency line. Control room area: minimum 20 sq.m.", s)
    story += _clause("3.3","Public Address System",
        "A voice evacuation system integrated with fire alarm must be installed. "
        "Pre-recorded evacuation messages in Kannada and English. "
        "System must cover all occupied areas including basements.", s)

    story += _section("4","Fire Suppression Systems", s)
    story += _clause("4.1","Automatic Sprinkler System",
        "Wet pipe automatic sprinkler system to be installed in all floors including "
        "basements, podium, amenity areas, and car parks. Sprinkler density: "
        "5 mm/min over 260 sq.m (Light Hazard) for residential floors; "
        "7.5 mm/min over 260 sq.m (Ordinary Hazard Group 1) for basements/car parks. "
        "System per IS 15105:2002.", s)
    story += _clause("4.2","Fire Hydrant System",
        "External hydrant system: minimum 1 hydrant per 45 metres of building perimeter. "
        "Internal wet riser system in all staircase shafts: 100 mm dia rising main, "
        "single-headed landing valve at every floor. Terrace hydrant outlet required. "
        "Water storage: minimum 100 KL exclusive fire reserve.", s)
    story += _clause("4.3","Portable Fire Extinguishers",
        "Portable ABC-type dry powder extinguishers (6 kg): 1 per 100 sq.m in common "
        "areas, 1 per 300 sq.m in car parks. CO2 extinguishers (4.5 kg) in electrical "
        "rooms and generator areas. All extinguishers refilled annually.", s)

    story += _section("5","Emergency Evacuation Plan", s)
    story += _clause("5.1","Evacuation Plan Document",
        "Site-specific Emergency Evacuation Plan (EEP) must be prepared and approved "
        "by Karnataka Fire Services before Occupancy Certificate. EEP to include: "
        "floor-wise evacuation routes, assembly points (minimum 2), emergency contact "
        "directory, and roll-call procedure.", s)
    story += _clause("5.2","Assembly Points",
        "Minimum 2 clearly marked assembly points in open areas away from building "
        "entrances. Each assembly point must accommodate all occupants from 1 tower. "
        "Assembly points to be shown on site plan submitted to Fire Department.", s)
    story += _clause("5.3","Mock Drills",
        "Fire evacuation mock drills must be conducted at least twice per year for "
        "construction workers during construction phase and twice per year for "
        "residents during operational phase. Drill reports submitted to Karnataka "
        "Fire Services within 7 days.", s)

    story += _section("6","Fire Department Inspection Schedule", s)
    story += _clause("6.1","Construction Phase Inspections",
        "Mandatory Karnataka Fire Services inspections at: "
        "(i) Completion of fire staircase structure — before casting, "
        "(ii) Installation of sprinkler mains — before concealment, "
        "(iii) Fire hydrant system commissioning test, "
        "(iv) Fire alarm system commissioning test, "
        "(v) Pre-OC inspection. Developer to request inspection 7 working days in advance.", s)
    story += _clause("6.2","Annual NOC Renewal",
        "Fire Safety NOC must be renewed annually after Occupancy Certificate. "
        "Renewal inspection by Karnataka Fire Services required. Renewal fee: ₹45,000. "
        "Lapsed NOC attracts penalty of ₹5,000 per day.", s)

    story += _section("7","Fire Safety Certificate Conditions", s)
    story += _clause("7.1","Pre-Occupancy Requirements",
        "Fire Safety Certificate will be issued only after: "
        "(a) all systems commissioned and tested, "
        "(b) third-party commissioning report submitted, "
        "(c) fire control room operationalised, "
        "(d) emergency evacuation plan approved, "
        "(e) fire safety staff (minimum 3 trained fire wardens per tower) appointed.", s)

    story += _section("8","Maintenance Requirements", s)
    story += _clause("8.1","Annual Maintenance Contract",
        "Mandatory Annual Maintenance Contract (AMC) with KSIIDC-registered fire system "
        "maintenance agency for all fire protection systems. AMC to cover quarterly "
        "inspection, testing, and maintenance. Maintenance log to be maintained on-site "
        "and produced on demand.", s)
    story += _clause("8.2","System Testing",
        "Sprinkler system: annual hydrostatic test. Fire pump: monthly test run. "
        "Fire alarm panel: monthly functional test. Fire extinguishers: annual "
        "inspection and refilling. Hydrant system: bi-annual full flow test.", s)

    story += _section("9","Fire Safety Training", s)
    story += _clause("9.1","Fire Warden Training",
        "Minimum 3 trained fire wardens per tower required before OC. "
        "Training by Karnataka Fire Services Training Academy or accredited agency. "
        "Refresher training every 2 years. Training certificates to be maintained.", s)

    story += _section("10","Compliance Checklist", s)
    story += _checklist([
        ("Fire Escape Staircases — 2 per tower","Structural Team","Required"),
        ("Exit Signage — All Floors","MEP Team","Pending"),
        ("2-Hour Fire-Rated Doors","Procurement","Pending"),
        ("Addressable Fire Alarm System","MEP Contractor","Pending"),
        ("Sprinkler System Installation","Fire System Contractor","Pending"),
        ("Fire Hydrant System","MEP Contractor","Pending"),
        ("Fire Extinguishers — All Areas","Facility Manager","Pending"),
        ("Emergency Evacuation Plan","Safety Officer","Pending"),
        ("Fire Control Room Setup","Facility Manager","Pending"),
        ("Mock Drill — Construction Phase","Safety Officer","Required"),
        ("AMC with Registered Agency","Facility Manager","Pending"),
        ("Fire Warden Training","HR Department","Pending"),
    ], s)

    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    print(f"  ✓ Generated: {path}")
    return path


# ═══════════════════════════════════════════════════════════════════════════
# DOCUMENT 4 — Labour Safety Compliance
# ═══════════════════════════════════════════════════════════════════════════
def gen_doc4():
    s = _styles()
    path = str(UPLOAD_DIR / "DOC4_Labour_Safety_Compliance.pdf")
    doc = SimpleDocTemplate(path, pagesize=A4,
                            topMargin=2*cm, bottomMargin=1.8*cm,
                            leftMargin=2*cm, rightMargin=2*cm)
    story = []
    story += _cover_page(4,
        "Construction Labour &amp;<br/>Occupational Safety Compliance",
        "Department of Labour, Government of Karnataka",
        "LSC/2024/DISH/KA/023", "20-January-2024", s)
    story += _toc([
        ("1","Legal Framework &amp; Applicability","3"),
        ("2","Labour Licence and Registration","4"),
        ("3","Worker Safety Requirements","5"),
        ("4","Personal Protective Equipment (PPE)","6"),
        ("5","Construction Site Safety Measures","7"),
        ("6","Working at Heights","8"),
        ("7","Accident Reporting and Investigation","9"),
        ("8","Labour Welfare Facilities","10"),
        ("9","Contractor Responsibilities","11"),
        ("10","Safety Inspection Schedule","12"),
        ("11","Labour Safety Compliance Checklist","13"),
    ], s)

    story += _section("1","Legal Framework &amp; Applicability", s)
    story += _clause("1.1","Applicable Acts and Rules",
        "This compliance document is issued under the following legislation: "
        "Building and Other Construction Workers (Regulation of Employment and Conditions "
        "of Service) Act 1996 (BOCW Act), Building and Other Construction Workers' Welfare "
        "Cess Act 1996, Factories Act 1948 (as applicable to construction sites), "
        "Contract Labour (Regulation and Abolition) Act 1970, and the Karnataka "
        "BOCW Rules 2006.", s)
    story += _clause("1.2","Scope",
        "These requirements apply to all construction activities at the Purvankara "
        "Meridian Heights Phase II project site, Sarjapur Road, Bengaluru. All "
        "contractors, sub-contractors, and their employees working on the project "
        "are covered under this compliance framework.", s)

    story += _section("2","Labour Licence and Registration", s)
    story += _clause("2.1","Principal Employer Registration",
        "Purvankara Limited is registered as Principal Employer under BOCW Act "
        "(Registration No. DISH/KA/PE/2024/BLR/0892). "
        "Annual renewal due by 31-March each year. Renewal fee: ₹2,500.", s)
    story += _clause("2.2","Contractor Labour Licence",
        "All contractors employing more than 20 construction workers must hold a valid "
        "Labour Licence under Contract Labour Act. Licence to be obtained from "
        "Deputy Labour Commissioner, Bengaluru Urban. Copy to be submitted to "
        "Purvankara compliance team before mobilisation.", s)
    story += _clause("2.3","BOCW Cess",
        "Construction Workers Welfare Cess at 1% of construction cost must be paid "
        "to Karnataka Building and Other Construction Workers Welfare Board "
        "(KBOCWWB). Proof of payment to be submitted quarterly.", s)

    story += _section("3","Worker Safety Requirements", s)
    story += _clause("3.1","Safety Induction",
        "All construction workers must undergo site-specific safety induction training "
        "before commencing work. Induction minimum 4 hours covering: site rules, "
        "emergency procedures, PPE usage, hazard identification. "
        "Attendance register maintained and available for inspection.", s)
    story += _clause("3.2","Safety Signage",
        "Safety signs in Kannada, Hindi, and English must be displayed at: "
        "site entrance, all hazardous areas, chemical storage, electrical panels, "
        "and emergency assembly points. Signs to comply with IS 9457.", s)
    story += _clause("3.3","Working Hours",
        "Maximum working hours: 9 hours per day, 48 hours per week. "
        "Overtime: not more than 2 hours per day, compensated at double rate. "
        "Mandatory rest: minimum 30 minutes break after 5 continuous hours. "
        "Night work (20:00–06:00) requires specific written authorisation.", s)

    story += _section("4","Personal Protective Equipment", s)
    story += _clause("4.1","Mandatory PPE",
        "The following PPE is mandatory for all workers: "
        "(a) Safety helmet (IS 2925 — Class A), "
        "(b) Safety footwear — steel-toe boots (IS 15298), "
        "(c) High-visibility reflective jacket, "
        "(d) Safety harness for work above 2 metres (IS 3521), "
        "(e) Eye protection for grinding/welding, "
        "(f) Ear protection in high-noise areas (above 85 dB). "
        "Principal employer must provide PPE free of cost.", s)
    story += _clause("4.2","PPE Inspection and Replacement",
        "Safety helmets to be replaced every 2 years or immediately after any impact. "
        "Safety harnesses: 6-monthly inspection, replaced every 5 years. "
        "PPE inspection register maintained by Safety Officer.", s)

    story += _section("5","Construction Site Safety Measures", s)
    story += _clause("5.1","Excavation Safety",
        "Excavations deeper than 1.5 metres must be shored or battered. "
        "Barriers minimum 1 metre from edge. Daily inspection by Safety Officer before "
        "workers enter. Permit to Work system for all deep excavations.", s)
    story += _clause("5.2","Electrical Safety",
        "All temporary electrical installations must comply with IE Rules 1956. "
        "ELCB/RCCB protection for all circuits. Cables routed overhead (minimum 5.5 m) "
        "or underground (minimum 0.5 m). No bare conductors. "
        "Licensed Electrical Contractor for all installations.", s)
    story += _clause("5.3","Material Handling",
        "Tower cranes: annual load test certificate from competent person. "
        "Lifting equipment inspection log maintained. No person to stand below suspended "
        "load. Banksman to be deployed for all crane operations.", s)

    story += _section("6","Working at Heights", s)
    story += _clause("6.1","Fall Prevention",
        "Guard rails (height 1.0–1.2 m with mid-rail and toe board) on all open edges "
        "above 2 metres. Full-body harness with double lanyard for work above 3 metres "
        "where guard rails are not feasible. Safety nets below formwork.", s)
    story += _clause("6.2","Scaffolding",
        "All scaffolding erected and dismantled under supervision of competent scaffolder. "
        "Scaffolding inspection by Safety Officer: before first use, weekly, after "
        "adverse weather. Green tag: safe to use. Red tag: unsafe — do not use.", s)

    story += _section("7","Accident Reporting", s)
    story += _clause("7.1","Reporting Requirements",
        "Fatal accident: immediate verbal report to DISH; written report within 12 hours. "
        "Serious (hospitalisation) accident: report to DISH within 24 hours. "
        "Minor accident (first aid only): recorded in accident register. "
        "All accidents investigated; root cause and corrective action documented.", s)

    story += _section("8","Labour Welfare Facilities", s)
    story += _clause("8.1","Mandatory Facilities",
        "For more than 250 workers: welfare officer required. "
        "Drinking water: minimum 4.5 litres per worker per shift. "
        "Toilets: 1 per 25 workers (separate for male/female). "
        "First aid: trained first aider, stocked first aid box for every 50 workers. "
        "Canteen required for more than 250 workers.", s)
    story += _clause("8.2","Crèche Facility",
        "If more than 50 women workers employed, a crèche for children below 6 years "
        "must be provided within the site or nearby. Crèche to be maintained by trained "
        "attendant and registered under BOCW Act.", s)

    story += _section("9","Contractor Responsibilities", s)
    story += _clause("9.1","Site Safety Plan",
        "Each main contractor must submit a Site Safety Plan to Purvankara Safety Team "
        "before mobilisation. Plan to include: hazard identification, risk assessment, "
        "emergency response plan, and site-specific safety rules.", s)
    story += _clause("9.2","Safety Committee",
        "Site Safety Committee (SSC) with representatives from management, contractors, "
        "and workers to be constituted within 30 days of commencement. "
        "SSC meets monthly. Minutes recorded and available for DISH inspection.", s)

    story += _section("10","Safety Inspection Schedule", s)
    story += _clause("10.1","Internal Inspections",
        "Daily toolbox talks by supervisors. Weekly safety walkthrough by Safety Officer. "
        "Monthly site safety audit by Project Manager. Quarterly audit by Purvankara "
        "Corporate Safety Team. Annual third-party safety audit.", s)
    story += _clause("10.2","Statutory Inspections",
        "DISH inspections accepted at any time without prior notice. "
        "All records (accident register, PPE log, training attendance, licence copies) "
        "to be maintained on-site and produced on demand.", s)

    story += _section("11","Labour Safety Compliance Checklist", s)
    story += _checklist([
        ("Principal Employer Registration (BOCW)","Legal &amp; Compliance","Compliant"),
        ("All Contractor Labour Licences Obtained","Procurement","Pending"),
        ("Safety Induction Programme in Place","Safety Officer","Required"),
        ("PPE Provided to All Workers","Safety Officer","Required"),
        ("Site Safety Plan from Each Contractor","Safety Officer","Pending"),
        ("BOCW Cess Payment — Quarterly","Finance Team","Pending"),
        ("Accident Register Maintained","Site Manager","Required"),
        ("Safety Committee Constituted","HR &amp; Safety","Pending"),
        ("Tower Crane Load Test Certificate","Site Engineer","Pending"),
        ("Welfare Facilities — 250+ Workers","Facility Manager","Required"),
        ("Monthly Safety Audit Conducted","Project Manager","Required"),
        ("Annual Third-Party Safety Audit","Safety Officer","Pending"),
    ], s)

    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    print(f"  ✓ Generated: {path}")
    return path


# ═══════════════════════════════════════════════════════════════════════════
# DOCUMENT 5 — Construction Contract Compliance
# ═══════════════════════════════════════════════════════════════════════════
def gen_doc5():
    s = _styles()
    path = str(UPLOAD_DIR / "DOC5_Construction_Contract_Compliance.pdf")
    doc = SimpleDocTemplate(path, pagesize=A4,
                            topMargin=2*cm, bottomMargin=1.8*cm,
                            leftMargin=2*cm, rightMargin=2*cm)
    story = []
    story += _cover_page(5,
        "Construction Contract &amp;<br/>Project Compliance Agreement",
        "Main Civil Works — Towers A, B &amp; C",
        "CC/2024/PUR/CONT/MH2/001", "01-April-2024", s)
    story += _toc([
        ("1","Parties and Contract Scope","3"),("2","Project Milestones and Schedule","4"),
        ("3","Contractor Responsibilities","5"),("4","Quality Assurance Requirements","6"),
        ("5","Material Specifications","7"),("6","Payment Conditions","8"),
        ("7","Delay Penalties and Incentives","9"),("8","Inspection and Approval Procedures","10"),
        ("9","Documentation Requirements","11"),("10","Dispute Resolution","12"),
        ("11","Health, Safety and Environment","13"),("12","Contract Compliance Checklist","14"),
    ], s)

    story += _section("1","Parties and Contract Scope", s)
    story += _clause("1.1","Parties to the Contract",
        "<b>Employer:</b> Purvankara Limited, 130/1, Ulsoor Road, Bengaluru — 560 042. "
        "CIN: L45200KA1986PLC006877. Represented by: Chief Project Officer. "
        "<b>Contractor:</b> M/s Buildwell Infrastructure Pvt Ltd, Reg. No. KA/MSME/2018/4521. "
        "Represented by: Managing Director. "
        "<b>Engineer:</b> M/s Apex Project Management Consultants LLP.", s)
    story += _clause("1.2","Contract Value and Scope",
        "Lump-sum contract value: ₹187,45,00,000 (Rupees One Hundred Eighty-Seven Crores "
        "Forty-Five Lakhs only). Scope: complete civil, structural, finishing, MEP, "
        "and external development works for Towers A, B, and C, podium, basement "
        "(3 levels), and clubhouse as per approved drawings and specifications.", s)
    story += _clause("1.3","Contract Duration",
        "Contract duration: 42 months from site handover date (01-April-2024). "
        "Scheduled completion date: <b>30-September-2027</b>. "
        "Defects Liability Period: 24 months from practical completion certificate.", s)

    story += _section("2","Project Milestones", s)
    rows = [["Milestone","Description","Target Date","Weight"],
            ["M-01","Site Handover and Mobilisation","01-April-2024","—"],
            ["M-02","Piling Completion — All Towers","15-July-2024","5%"],
            ["M-03","Foundation Completion","30-September-2024","8%"],
            ["M-04","Basement Slab — B3 Level","15-November-2024","5%"],
            ["M-05","Plinth Level — All Towers","31-January-2025","7%"],
            ["M-06","Tower A — 10th Floor Slab","30-June-2025","10%"],
            ["M-07","Tower B — 10th Floor Slab","31-August-2025","10%"],
            ["M-08","Tower C — 10th Floor Slab","31-October-2025","8%"],
            ["M-09","All Towers — Roof Level","31-March-2026","12%"],
            ["M-10","External Finishing Completion","31-December-2026","10%"],
            ["M-11","MEP Completion &amp; Testing","31-May-2027","10%"],
            ["M-12","Practical Completion","30-September-2027","15%"],]
    mt = Table(rows, colWidths=[1.5*cm, 7*cm, 4*cm, 2*cm])
    mt.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),WHITE),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),9),
        ("GRID",(0,0),(-1,-1),0.5,colors.HexColor("#E5E7EB")),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[WHITE,LIGHT]),
        ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
    ]))
    story.append(mt)

    story += _section("3","Contractor Responsibilities", s)
    story += _clause("3.1","Statutory Compliance",
        "The Contractor is solely responsible for obtaining and maintaining all statutory "
        "licences, permits, and approvals required for the execution of works including "
        "BOCW registration, EPF and ESI registration, GST registration, and all "
        "environmental compliance as directed by the Engineer.", s)
    story += _clause("3.2","Nominated Subcontractors",
        "The following works are reserved for Employer-nominated subcontractors: "
        "Lifts (KONE India Ltd), Fire suppression system (Minimax India Pvt Ltd), "
        "Smart home systems (Legrand India Pvt Ltd). "
        "Contractor to coordinate and interface with nominated subcontractors.", s)

    story += _section("4","Quality Assurance", s)
    story += _clause("4.1","Quality Management System",
        "Contractor must maintain ISO 9001:2015 certified Quality Management System. "
        "Site-specific Quality Assurance Plan to be submitted within 30 days of "
        "commencement and approved by Engineer before execution of any structural works.", s)
    story += _clause("4.2","Material Testing",
        "Concrete: cube testing per IS 456 (minimum 3 cubes per 30 m³). "
        "Reinforcement steel: mill certificates + independent test per 25 MT. "
        "All test results maintained in Material Test Register. "
        "Failing tests: batch rejected, Engineer notified immediately.", s)
    story += _clause("4.3","Mock-Up Requirements",
        "Full-scale mock-ups required before proceeding with: typical floor finishing, "
        "external facade (1 bay × 2 floors), bathroom pod (1 unit). "
        "Engineer's written approval required for each mock-up.", s)

    story += _section("5","Material Specifications", s)
    story += _clause("5.1","Structural Concrete",
        "Foundation: M30 concrete (OPC 53 grade cement, IS 269). "
        "Superstructure columns/shear walls: M40 concrete. "
        "Slabs and beams: M35 concrete. All concrete mix designs approved by "
        "Structural Engineer before placement. Ready Mix Concrete (RMC) preferred.", s)
    story += _clause("5.2","Reinforcement Steel",
        "High-strength deformed (HSD) bars Fe500D (IS 1786) throughout. "
        "Only SAIL, TISCO, RINL, or JSW steel accepted — no secondary manufacturers. "
        "Coupler system for column splices above 5th floor.", s)
    story += _clause("5.3","Finishing Materials",
        "External wall: texture paint — Asian Paints Apex Ultima or approved equivalent. "
        "Internal wall: OBD — Asian Paints or Berger equivalent. "
        "Floor tiles: Kajaria or Somany (minimum Grade A). "
        "Kitchen/bathroom fittings: Kohler, Roca, or Jaquar series.", s)

    story += _section("6","Payment Conditions", s)
    story += _clause("6.1","Interim Payments",
        "Interim Payment Certificates (IPC) issued monthly based on Engineer's measurement "
        "and certification. Payment within 28 days of IPC issuance. "
        "Retention: 5% deducted from each IPC (maximum retention: 5% of contract value). "
        "50% retention released on Practical Completion; balance on DLP expiry.", s)
    story += _clause("6.2","Price Adjustment",
        "Contract price is firm for first 24 months. Price adjustment for subsequent "
        "months per CPWD price adjustment formula based on approved indices "
        "(Steel: CPWD Index, Cement: WPI, Labour: CPI-Industrial Workers). "
        "Adjustment limited to ±15% of base contract value.", s)

    story += _section("7","Delay Penalties and Incentives", s)
    story += _clause("7.1","Liquidated Damages",
        "Liquidated Damages (LD) for delay beyond scheduled completion: "
        "₹8,50,000 per week (0.045% of contract value per week). "
        "Maximum LD: 10% of contract value (₹18,74,50,000). "
        "LD to be deducted from retention or final payment. "
        "No LD for delays due to Force Majeure or Employer-caused delays.", s)
    story += _clause("7.2","Early Completion Bonus",
        "Early completion bonus: ₹5,00,000 per week of early completion "
        "up to a maximum of 8 weeks (₹40,00,000 total). "
        "Payable within 30 days of Practical Completion Certificate.", s)

    story += _section("8","Inspection and Approval", s)
    story += _clause("8.1","Pre-Pour Inspection",
        "Engineer's written approval required before: (a) concreting any structural member, "
        "(b) covering any reinforcement. Minimum 24 hours notice for inspection request. "
        "Failure to obtain approval: Engineer may direct removal of concrete at "
        "Contractor's cost.", s)
    story += _clause("8.2","Practical Completion",
        "Practical Completion Certificate issued when: all works substantially complete, "
        "all statutory approvals obtained (OC, fire NOC, lift clearance), "
        "as-built drawings submitted, operation and maintenance manuals submitted, "
        "outstanding defects list agreed by Engineer.", s)

    story += _section("9","Documentation Requirements", s)
    story += _clause("9.1","Site Records",
        "Contractor must maintain: daily site diary, concrete pour records, material "
        "delivery challans, test reports, inspection request/approval records, "
        "subcontractor attendance, accident records, training records. "
        "All records available for Engineer's inspection at any time.", s)

    story += _section("10","Dispute Resolution", s)
    story += _clause("10.1","Dispute Resolution Process",
        "Step 1: Amicable resolution within 28 days. "
        "Step 2: Adjudication by Engineer — decision within 42 days. "
        "Step 3: Reference to Dispute Resolution Board (DRB) — 3 members. "
        "Step 4: Arbitration under Indian Arbitration Act 1996 (seat: Bengaluru). "
        "No claim for additional payment unless notified within 28 days of event.", s)

    story += _section("11","Health, Safety and Environment", s)
    story += _clause("11.1","HSE Plan",
        "Contractor must comply with Purvankara HSE Policy and applicable BOCW "
        "regulations. Zero tolerance for: working without PPE, working at heights "
        "without harness, drunk/drugged work. "
        "Three HSE violations by same person: termination of employment. "
        "Three violations by contractor: potential contract termination.", s)

    story += _section("12","Contract Compliance Checklist", s)
    story += _checklist([
        ("Contractor Insurance Certificates","Legal Team","Compliant"),
        ("BOCW Registration — Contractor","Procurement","Pending"),
        ("Quality Assurance Plan Approved","QA Manager","Required"),
        ("Material Test Register Established","Site Engineer","Required"),
        ("Milestone M-01: Site Handover","Project Manager","Compliant"),
        ("Milestone M-02: Piling Completion","Site Engineer","Pending"),
        ("Interim Payment Certificate — April","Finance","Pending"),
        ("BOCW Cess Payment","Finance","Pending"),
        ("Monthly Safety Audit","Safety Officer","Required"),
        ("Engineer's Approval — Pre-Pour","Site Engineer","Required"),
        ("Nominated Subcontractor Coordination","Project Manager","Pending"),
        ("Monthly Progress Report","Project Manager","Required"),
        ("Test Reports — Concrete &amp; Steel","QA Engineer","Required"),
    ], s)

    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    print(f"  ✓ Generated: {path}")
    return path


if __name__ == "__main__":
    print("\n🏗  Generating Purvankara sample compliance documents...\n")
    paths = []
    paths.append(gen_doc1())
    paths.append(gen_doc2())
    paths.append(gen_doc3())
    paths.append(gen_doc4())
    paths.append(gen_doc5())
    print(f"\n✅ All {len(paths)} documents generated in: {UPLOAD_DIR}\n")
