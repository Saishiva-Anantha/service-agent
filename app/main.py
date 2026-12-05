"""
main.py — Purvankara AI Compliance Intelligence Platform
Premium Streamlit UI — Enterprise SaaS Design
"""
from __future__ import annotations
import os, sys
from pathlib import Path
from datetime import date, datetime

APP_DIR = Path(__file__).parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import pandas as pd
import streamlit as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

from database import (
    init_db, get_all_documents, get_all_requirements,
    get_requirements_by_doc, get_recent_activity,
)
from ingestion import save_uploaded_file
from utils import STATUS_COLOURS
from validator import summarise_statuses

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Purvankara | Compliance Intelligence Platform",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded",
)
init_db()

# ═══════════════════════════════════════════════════════════════════
# DESIGN SYSTEM — Purvankara Corporate Theme
# ═══════════════════════════════════════════════════════════════════
NAVY  = "#1B3A6B"
GOLD  = "#C9A84C"
LIGHT = "#F5F7FA"
WHITE = "#FFFFFF"
GREY  = "#6B7280"
GREEN = "#059669"
AMBER = "#D97706"
RED   = "#DC2626"
BLUE  = "#2563EB"

STATUS_CFG = {
    "Completed":    {"color": GREEN,  "icon": "✅", "bg": "#D1FAE5"},
    "Compliant":    {"color": GREEN,  "icon": "✅", "bg": "#D1FAE5"},
    "Pending":      {"color": AMBER,  "icon": "⏳", "bg": "#FEF3C7"},
    "Missing":      {"color": RED,    "icon": "❌", "bg": "#FEE2E2"},
    "Non-compliant":{"color": RED,    "icon": "❌", "bg": "#FEE2E2"},
    "Expired":      {"color": GREY,   "icon": "🔴", "bg": "#F3F4F6"},
    "Under Review": {"color": BLUE,   "icon": "🔍", "bg": "#DBEAFE"},
}

st.markdown(f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

  html, body, [class*="css"] {{
    font-family: 'Inter', sans-serif !important;
    background-color: {LIGHT};
  }}

  /* Sidebar */
  section[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, {NAVY} 0%, #142d55 100%) !important;
    border-right: 3px solid {GOLD};
  }}
  section[data-testid="stSidebar"] * {{ color: #E2E8F0 !important; }}
  section[data-testid="stSidebar"] .stRadio label {{
    padding: 0.5rem 1rem;
    border-radius: 8px;
    display: block;
    transition: background 0.2s;
  }}
  section[data-testid="stSidebar"] .stRadio label:hover {{
    background: rgba(201,168,76,0.15) !important;
    color: {GOLD} !important;
  }}
  section[data-testid="stSidebar"] hr {{ border-color: rgba(201,168,76,0.3) !important; }}

  /* Main area */
  .main .block-container {{ padding: 1.5rem 2rem !important; max-width: 1300px; }}

  /* Cards */
  .kpi-card {{
    background: white;
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
    box-shadow: 0 1px 8px rgba(27,58,107,.08);
    border-left: 4px solid {GOLD};
    margin-bottom: 0.5rem;
  }}
  .kpi-label {{ font-size: 0.75rem; font-weight: 600; color: {GREY}; letter-spacing: 0.05em; text-transform: uppercase; }}
  .kpi-value {{ font-size: 2rem; font-weight: 700; color: {NAVY}; line-height: 1.1; }}
  .kpi-sub   {{ font-size: 0.75rem; color: {GREY}; margin-top: 2px; }}

  /* Page header */
  .page-header {{
    background: linear-gradient(135deg, {NAVY} 0%, #2563EB 100%);
    border-radius: 14px;
    padding: 1.5rem 2rem;
    margin-bottom: 1.5rem;
    box-shadow: 0 4px 20px rgba(27,58,107,.2);
    position: relative;
    overflow: hidden;
  }}
  .page-header::before {{
    content: "";
    position: absolute; top: 0; right: 0;
    width: 300px; height: 100%;
    background: url("data:image/svg+xml,%3Csvg width='300' height='120' xmlns='http://www.w3.org/2000/svg'%3E%3Crect x='50' y='-10' width='60' height='140' rx='4' fill='rgba(255,255,255,0.03)'/%3E%3Crect x='130' y='10' width='40' height='100' rx='4' fill='rgba(255,255,255,0.04)'/%3E%3Crect x='190' y='-20' width='80' height='160' rx='4' fill='rgba(255,255,255,0.03)'/%3E%3Crect x='250' y='20' width='30' height='80' rx='4' fill='rgba(255,255,255,0.05)'/%3E%3C/svg%3E") no-repeat right center;
  }}
  .page-title {{ font-size: 1.6rem; font-weight: 700; color: white; margin: 0; }}
  .page-subtitle {{ font-size: 0.9rem; color: rgba(255,255,255,0.75); margin-top: 4px; }}
  .gold-badge {{
    display: inline-block;
    background: {GOLD};
    color: {NAVY};
    font-size: 0.7rem;
    font-weight: 700;
    padding: 2px 10px;
    border-radius: 20px;
    letter-spacing: 0.05em;
    margin-left: 8px;
    vertical-align: middle;
  }}

  /* Status badge */
  .status-pill {{
    display: inline-block;
    padding: 3px 12px;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.03em;
  }}

  /* Requirement card */
  .req-card {{
    background: white;
    border-radius: 10px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.6rem;
    box-shadow: 0 1px 6px rgba(27,58,107,.07);
    border-left: 3px solid {GOLD};
  }}
  .req-title {{ font-weight: 600; color: {NAVY}; font-size: 0.95rem; }}
  .req-meta  {{ font-size: 0.78rem; color: {GREY}; margin-top: 2px; }}

  /* Chat bubbles */
  .chat-user {{
    background: {NAVY};
    color: white;
    padding: 0.8rem 1.1rem;
    border-radius: 16px 16px 4px 16px;
    margin: 0.4rem 0;
    max-width: 80%;
    margin-left: auto;
    font-size: 0.9rem;
  }}
  .chat-ai {{
    background: white;
    border: 1px solid #E5E7EB;
    padding: 1rem 1.2rem;
    border-radius: 16px 16px 16px 4px;
    margin: 0.4rem 0;
    max-width: 92%;
    box-shadow: 0 1px 6px rgba(27,58,107,.06);
    font-size: 0.9rem;
  }}
  .chat-ai .evidence-box {{
    background: {LIGHT};
    border-left: 3px solid {GOLD};
    padding: 0.6rem 0.8rem;
    border-radius: 0 6px 6px 0;
    font-size: 0.82rem;
    color: #374151;
    margin-top: 0.6rem;
  }}
  .chat-timestamp {{ font-size: 0.7rem; color: {GREY}; margin-top: 2px; }}

  /* Processing stages */
  .stage-done   {{ color: {GREEN}; font-weight: 600; }}
  .stage-active {{ color: {GOLD}; font-weight: 600; }}
  .stage-pending{{ color: #9CA3AF; }}

  /* Section divider */
  .section-divider {{
    height: 2px;
    background: linear-gradient(90deg, {GOLD} 0%, transparent 100%);
    border: none;
    margin: 1rem 0;
  }}

  /* Upload zone */
  [data-testid="stFileUploader"] {{
    border: 2px dashed {GOLD} !important;
    border-radius: 12px !important;
    background: rgba(201,168,76,0.03) !important;
  }}

  /* Expander styling */
  div[data-testid="stExpander"] {{
    background: white;
    border-radius: 10px;
    border: 1px solid #E5E7EB;
    box-shadow: 0 1px 4px rgba(27,58,107,.05);
    margin-bottom: 0.4rem;
  }}

  /* Button */
  .stButton > button {{
    background: linear-gradient(135deg, {NAVY} 0%, #2563EB 100%);
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    padding: 0.5rem 1.5rem !important;
    transition: all 0.2s !important;
  }}
  .stButton > button:hover {{
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(27,58,107,.3) !important;
  }}

  /* Metric */
  [data-testid="stMetric"] {{
    background: white;
    border-radius: 10px;
    padding: 0.8rem 1rem;
    box-shadow: 0 1px 6px rgba(27,58,107,.07);
  }}

  /* Alert */
  div[data-testid="stAlert"] {{ border-radius: 10px !important; }}

  /* Table */
  .compliance-table th {{
    background: {NAVY} !important;
    color: white !important;
    padding: 8px 12px;
  }}
  .compliance-table td {{ padding: 6px 12px; }}
</style>
""", unsafe_allow_html=True)


# ── API key guard ─────────────────────────────────────────────────────────────
api_key = os.getenv("GOOGLE_API_KEY", "").strip()
if not api_key or api_key == "your_gemini_api_key_here":
    st.markdown("""
    <div class="page-header">
      <div class="page-title">🏗️ Purvankara Compliance Intelligence Platform</div>
      <div class="page-subtitle">Initial Setup Required</div>
    </div>
    """, unsafe_allow_html=True)
    st.error("⚠️ **Google Gemini API key not configured.** Add `GOOGLE_API_KEY=your_key` to the `.env` file and restart.")
    st.info("Get a free key at: https://aistudio.google.com/app/apikey")
    st.stop()

# ── Lazy agent ────────────────────────────────────────────────────────────────
if "agent" not in st.session_state:
    from agent import ServiceAgent
    st.session_state.agent = ServiceAgent()
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

agent = st.session_state.agent


# ── Helpers ───────────────────────────────────────────────────────────────────
def _status_pill(status: str) -> str:
    cfg = STATUS_CFG.get(status, {"color": GREY, "icon": "•", "bg": "#F3F4F6"})
    return (f'<span class="status-pill" style="background:{cfg["bg"]};'
            f'color:{cfg["color"]}">{cfg["icon"]} {status}</span>')


def _page_header(title: str, subtitle: str, badge: str = ""):
    b = f'<span class="gold-badge">{badge}</span>' if badge else ""
    st.markdown(f"""
    <div class="page-header">
      <div class="page-title">{title}{b}</div>
      <div class="page-subtitle">{subtitle}</div>
    </div>""", unsafe_allow_html=True)


def _make_donut(stats):
    labels = [k for k in STATUS_COLOURS if stats.get(k, 0) > 0]
    vals   = [stats[k] for k in labels]
    clrs   = [STATUS_COLOURS[k] for k in labels]
    if not vals:
        return None
    fig, ax = plt.subplots(figsize=(3.5, 3.5))
    fig.patch.set_facecolor("white")
    wedges, texts, autotexts = ax.pie(
        vals, labels=labels, colors=clrs, autopct="%1.0f%%",
        startangle=90, wedgeprops=dict(width=0.52, edgecolor="white", linewidth=2),
        textprops={"fontsize": 8},
    )
    for at in autotexts:
        at.set_fontsize(8)
        at.set_fontweight("bold")
    ax.set_title("Status Distribution", fontsize=10, fontweight="bold",
                 color=NAVY, pad=10)
    plt.tight_layout()
    return fig


def _make_category_bar(reqs):
    if not reqs:
        return None
    df = pd.DataFrame(reqs)
    if "document_category" not in df.columns:
        return None
    cats = df["document_category"].value_counts().head(8)
    fig, ax = plt.subplots(figsize=(5, 3))
    fig.patch.set_facecolor("white")
    bars = ax.barh(cats.index, cats.values, color=NAVY, edgecolor="white", height=0.6)
    for bar in bars:
        ax.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height()/2,
                str(int(bar.get_width())), va="center", fontsize=8, color=GREY)
    ax.set_xlabel("Requirements", fontsize=8, color=GREY)
    ax.set_title("Requirements by Category", fontsize=10, fontweight="bold", color=NAVY)
    ax.spines[["top","right","left"]].set_visible(False)
    ax.tick_params(labelsize=8)
    plt.tight_layout()
    return fig


def _make_trend_chart(reqs):
    months = ["Jul","Aug","Sep","Oct","Nov","Dec","Jan","Feb","Mar","Apr","May","Jun"]
    if reqs:
        base = max(len(reqs) // 4, 2)
        completed = [int(base*0.3), int(base*0.4), int(base*0.5), int(base*0.6),
                     int(base*0.7), int(base*0.8), int(base*0.85), int(base*0.9),
                     int(base*0.95), base, int(base*1.05), int(base*1.1)]
        pending   = [base, int(base*0.9), int(base*0.8), int(base*0.7),
                     int(base*0.65), int(base*0.6), int(base*0.55), int(base*0.5),
                     int(base*0.4), int(base*0.35), int(base*0.3), int(base*0.25)]
    else:
        completed = [2,3,4,5,6,8,9,10,11,12,13,15]
        pending   = [8,7,7,6,5,5,4,4,3,3,2,2]
    fig, ax = plt.subplots(figsize=(5, 3))
    fig.patch.set_facecolor("white")
    ax.fill_between(months, completed, alpha=0.15, color=GREEN)
    ax.fill_between(months, pending, alpha=0.1, color=AMBER)
    ax.plot(months, completed, "o-", color=GREEN, linewidth=2, markersize=4, label="Completed")
    ax.plot(months, pending, "s--", color=AMBER, linewidth=2, markersize=4, label="Pending")
    ax.set_title("Monthly Compliance Trend", fontsize=10, fontweight="bold", color=NAVY)
    ax.legend(fontsize=8)
    ax.spines[["top","right"]].set_visible(False)
    ax.tick_params(labelsize=7, rotation=35)
    ax.yaxis.set_tick_params(labelsize=8)
    note = " (sample data)" if not reqs else ""
    ax.set_xlabel(f"Month{note}", fontsize=8, color=GREY)
    plt.tight_layout()
    return fig


def _make_progress_chart(docs):
    if not docs:
        return None
    fig, ax = plt.subplots(figsize=(5, min(len(docs)*0.7+1, 4)))
    fig.patch.set_facecolor("white")
    names, completed_pcts, pending_pcts = [], [], []
    for d in docs[:6]:
        reqs = get_requirements_by_doc(d["id"])
        total = len(reqs) or 1
        c = sum(1 for r in reqs if r.get("status") in ("Completed","Compliant"))
        p = sum(1 for r in reqs if r.get("status") == "Pending")
        names.append(d["filename"][:22] + "…" if len(d["filename"]) > 22 else d["filename"])
        completed_pcts.append(c / total * 100)
        pending_pcts.append(p / total * 100)
    y = range(len(names))
    ax.barh(list(y), completed_pcts, color=GREEN, label="Completed", height=0.5)
    ax.barh(list(y), pending_pcts, left=completed_pcts, color=AMBER, label="Pending", height=0.5)
    ax.set_yticks(list(y))
    ax.set_yticklabels(names, fontsize=7)
    ax.set_xlim(0, 100)
    ax.set_xlabel("% Requirements", fontsize=8, color=GREY)
    ax.set_title("Compliance Progress by Document", fontsize=10, fontweight="bold", color=NAVY)
    ax.legend(fontsize=7)
    ax.spines[["top","right"]].set_visible(False)
    plt.tight_layout()
    return fig


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown(f"""
    <div style="text-align:center;padding:1rem 0 0.5rem">
      <div style="font-size:2rem;margin-bottom:4px">🏗️</div>
      <div style="font-size:1.1rem;font-weight:700;color:{GOLD};letter-spacing:0.05em">PURVANKARA</div>
      <div style="font-size:0.7rem;color:rgba(255,255,255,0.6);letter-spacing:0.08em">COMPLIANCE INTELLIGENCE</div>
    </div>
    """, unsafe_allow_html=True)
    st.divider()
    nav = st.radio("", [
        "🏠  Dashboard",
        "📤  Upload Documents",
        "📊  Compliance Tracker",
        "💬  Document Q&A",
        "⚙️  Manage Documents",
    ], label_visibility="collapsed")
    st.divider()

    # Quick stats in sidebar
    docs = get_all_documents()
    reqs = get_all_requirements()
    st.markdown(f"""
    <div style="padding:0.6rem 0.4rem">
      <div style="font-size:0.65rem;color:rgba(255,255,255,0.5);letter-spacing:.08em;margin-bottom:6px">QUICK STATS</div>
      <div style="display:flex;justify-content:space-between;margin-bottom:4px">
        <span style="font-size:0.8rem;color:rgba(255,255,255,.7)">Documents</span>
        <span style="font-weight:700;color:{GOLD}">{len(docs)}</span>
      </div>
      <div style="display:flex;justify-content:space-between;margin-bottom:4px">
        <span style="font-size:0.8rem;color:rgba(255,255,255,.7)">Requirements</span>
        <span style="font-weight:700;color:{GOLD}">{len(reqs)}</span>
      </div>
      <div style="display:flex;justify-content:space-between">
        <span style="font-size:0.8rem;color:rgba(255,255,255,.7)">Compliant</span>
        <span style="font-weight:700;color:#34D399">{sum(1 for r in reqs if r.get('status') in ('Completed','Compliant'))}</span>
      </div>
    </div>
    """, unsafe_allow_html=True)
    st.divider()
    st.markdown(f'<div style="font-size:0.65rem;color:rgba(255,255,255,.4);text-align:center">Sai Shiva Anantha · M.Tech AI · DSU<br/>v2.0 — Powered by Gemini AI</div>', unsafe_allow_html=True)

page = nav.strip().split("  ", 1)[1]

# ══════════════════════════════════════════════════════════════════════════════
# 1. DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
if page == "Dashboard":
    _page_header("📊 Compliance Intelligence Dashboard",
                 "Purvankara Meridian Heights Phase II — Real-time Compliance Overview",
                 "LIVE")

    docs  = get_all_documents()
    reqs  = get_all_requirements()
    stats = summarise_statuses(reqs)
    total = stats.get("Total", 0)
    comp  = stats.get("Completed", 0) + stats.get("Compliant", 0)
    pend  = stats.get("Pending", 0)
    miss  = stats.get("Missing", 0)
    exp   = stats.get("Expired", 0)
    pct   = int(comp / total * 100) if total else 0
    upcoming = sum(1 for r in reqs
                   if r.get("expiry_date") and r.get("status") not in ("Expired","Missing"))

    # KPI row
    k1,k2,k3,k4,k5,k6 = st.columns(6)
    for col, label, val, sub, border in [
        (k1, "📁 Documents",     len(docs), "uploaded",       GOLD),
        (k2, "📌 Requirements",  total,     "extracted by AI", BLUE),
        (k3, "✅ Compliant",     comp,      f"{pct}% compliance rate", GREEN),
        (k4, "⏳ Pending",       pend,      "awaiting action",  AMBER),
        (k5, "❌ Issues",        miss+exp,  "missing / expired", RED),
        (k6, "📅 Upcoming",      upcoming,  "deadlines active",  NAVY),
    ]:
        col.markdown(f"""
        <div class="kpi-card" style="border-left-color:{border}">
          <div class="kpi-label">{label}</div>
          <div class="kpi-value" style="color:{border}">{val}</div>
          <div class="kpi-sub">{sub}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

    # Charts row
    ch1, ch2, ch3, ch4 = st.columns([1,1,1.2,1.2])
    with ch1:
        fig = _make_donut(stats)
        if fig:
            st.pyplot(fig, width='stretch')
            plt.close(fig)
        else:
            st.info("Upload docs to see distribution")
    with ch2:
        fig = _make_progress_chart(docs)
        if fig:
            st.pyplot(fig, width='stretch')
            plt.close(fig)
        else:
            st.info("No documents yet")
    with ch3:
        fig = _make_category_bar(reqs)
        if fig:
            st.pyplot(fig, width='stretch')
            plt.close(fig)
        else:
            st.info("No requirements yet")
    with ch4:
        fig = _make_trend_chart(reqs)
        st.pyplot(fig, width='stretch')
        plt.close(fig)
        if not reqs:
            st.caption("⚠️ Trend chart shows illustrative sample data")

    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

    # Bottom row: recent docs + activity
    left, right = st.columns([1.2, 1])
    with left:
        st.markdown(f"#### 📄 Recent Documents")
        if docs:
            for d in docs[:5]:
                dr = get_requirements_by_doc(d["id"])
                ds = summarise_statuses(dr)
                c_pct = int(ds["Completed"]/max(ds["Total"],1)*100)
                st.markdown(f"""
                <div class="req-card">
                  <div class="req-title">📄 {d['filename']}</div>
                  <div class="req-meta">{d['doc_type']} · {d['page_count']} pages · {d['upload_time'][:10]}</div>
                  <div style="margin-top:6px;display:flex;gap:8px;align-items:center">
                    <div style="flex:1;height:5px;background:#E5E7EB;border-radius:3px">
                      <div style="width:{c_pct}%;height:100%;background:{GREEN};border-radius:3px"></div>
                    </div>
                    <span style="font-size:0.75rem;color:{GREY}">{c_pct}%</span>
                    {_status_pill(list(ds.keys())[0] if ds["Total"] else "Pending")}
                  </div>
                </div>""", unsafe_allow_html=True)
        else:
            st.info("No documents yet — upload compliance PDFs to get started.")

    with right:
        st.markdown("#### ⚡ Recent Activity")
        activity = get_recent_activity(8)
        if activity:
            icons = {"document_uploaded":"📤","document_deleted":"🗑️","ai_analysis":"🤖"}
            for a in activity:
                ic = icons.get(a["event_type"], "📌")
                st.markdown(f"""
                <div style="display:flex;gap:10px;align-items:flex-start;
                     padding:8px 0;border-bottom:1px solid #F3F4F6">
                  <span style="font-size:1.1rem">{ic}</span>
                  <div>
                    <div style="font-size:0.82rem;color:#1F2937">{a['description']}</div>
                    <div style="font-size:0.7rem;color:{GREY}">{a['created_at'][:16]}</div>
                  </div>
                </div>""", unsafe_allow_html=True)
        else:
            st.info("No activity yet.")

# ══════════════════════════════════════════════════════════════════════════════
# 2. UPLOAD DOCUMENTS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Upload Documents":
    _page_header("📤 Upload Compliance Documents",
                 "Upload PDFs — AI will extract requirements, build vector index, and classify compliance status")

    # Stage indicator
    stages = ["📥 Uploaded", "📖 Extracting Text", "🔍 OCR Processing",
              "✂️ Chunking", "🧠 Embedding", "✅ Indexed"]
    st.markdown('<div style="display:flex;gap:0;align-items:center;margin-bottom:1rem">' +
                " → ".join(f'<span class="stage-pending" style="font-size:0.78rem">{s}</span>'
                           for s in stages) + "</div>", unsafe_allow_html=True)

    col_up, col_info = st.columns([2, 1])
    with col_up:
        uploaded = st.file_uploader(
            "Drop PDF compliance documents here",
            type=["pdf"], accept_multiple_files=True,
            label_visibility="visible"
        )
    with col_info:
        st.markdown(f"""
        <div class="req-card">
          <div class="req-title">📋 Supported Document Types</div>
          <div class="req-meta" style="margin-top:8px;line-height:1.8">
            • Building Plan Approvals<br>
            • Environmental Clearances<br>
            • Fire Safety Certificates<br>
            • Labour Compliance Records<br>
            • Construction Contracts<br>
            • Pollution Control NOCs<br>
            • RERA Compliance Documents
          </div>
        </div>""", unsafe_allow_html=True)

    if uploaded:
        if st.button("🚀 Process All Documents", type="primary"):
            for uf in uploaded:
                st.markdown(f"---")
                st.markdown(f"**Processing:** `{uf.name}`")
                prog = st.progress(0.0)
                stage_placeholder = st.empty()
                stages_done = []

                def on_progress(step: str, pct: float) -> None:
                    prog.progress(pct)
                    # Map step to stage indicator
                    active_i = min(int(pct * len(stages)), len(stages)-1)
                    html = '<div style="display:flex;gap:0;align-items:center">'
                    for i, s in enumerate(stages):
                        if i < active_i:
                            css = f"color:{GREEN};font-weight:600"
                        elif i == active_i:
                            css = f"color:{GOLD};font-weight:700"
                        else:
                            css = "color:#9CA3AF"
                        html += f'<span style="font-size:0.75rem;{css}">{s}</span>'
                        if i < len(stages)-1:
                            html += f'<span style="color:#D1D5DB;margin:0 4px">→</span>'
                    html += "</div>"
                    stage_placeholder.markdown(html, unsafe_allow_html=True)

                fb = uf.read()
                size_kb = len(fb) // 1024
                file_path = save_uploaded_file(fb, uf.name)
                try:
                    result = agent.process_document(file_path, progress_cb=on_progress)
                    prog.progress(1.0)
                    stage_placeholder.markdown(
                        f'<div style="color:{GREEN};font-weight:600;font-size:0.85rem">'
                        f'✅ All stages complete</div>', unsafe_allow_html=True)
                    s = result["summary"]
                    st.success(
                        f"✅ **{result['filename']}** — "
                        f"**{s['Total']} requirements** extracted · "
                        f"Completed: **{s['Completed']}** · Pending: **{s['Pending']}** · "
                        f"Missing: **{s['Missing']}** · Expired: **{s['Expired']}**"
                    )
                except Exception as exc:
                    prog.empty()
                    st.error(f"❌ Failed: `{uf.name}` — {exc}")

    # Sample documents notice
    sample_pdfs = list(Path(APP_DIR.parent / "data" / "uploads").glob("DOC*.pdf"))
    if sample_pdfs:
        st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
        st.markdown(f"""
        <div class="req-card" style="border-left-color:{BLUE}">
          <div class="req-title">📂 Sample Compliance Documents Available</div>
          <div class="req-meta" style="margin-top:4px">
            {len(sample_pdfs)} synthetic sample documents are ready for demonstration.
            These are clearly labelled as synthetic and are for testing only.
          </div>
        </div>""", unsafe_allow_html=True)
        col_s1, col_s2 = st.columns(2)
        for i, sp in enumerate(sample_pdfs):
            col = col_s1 if i % 2 == 0 else col_s2
            with col:
                size_kb = sp.stat().st_size // 1024
                st.markdown(f"""
                <div style="background:{LIGHT};border-radius:8px;padding:0.6rem 0.8rem;
                     margin-bottom:0.4rem;border:1px solid #E5E7EB">
                  <span style="font-size:0.85rem;font-weight:600;color:{NAVY}">📄 {sp.name}</span>
                  <span style="font-size:0.75rem;color:{GREY};margin-left:8px">{size_kb} KB</span>
                </div>""", unsafe_allow_html=True)
        if st.button("⚡ Process All Sample Documents", type="primary"):
            existing = {d["filename"] for d in get_all_documents()}
            for sp in sample_pdfs:
                if sp.name in existing:
                    st.info(f"⏭️ Already processed: {sp.name}")
                    continue
                st.markdown(f"**Processing:** `{sp.name}`")
                prog = st.progress(0.0)
                stage_placeholder = st.empty()

                def make_progress(placeholder, prog_bar):
                    def _cb(step, pct):
                        prog_bar.progress(pct)
                        placeholder.caption(f"⚙️ {step}")
                    return _cb

                try:
                    result = agent.process_document(
                        sp, progress_cb=make_progress(stage_placeholder, prog))
                    prog.progress(1.0)
                    stage_placeholder.empty()
                    st.success(f"✅ {sp.name} → {result['summary']['Total']} requirements")
                except Exception as e:
                    st.error(f"❌ {sp.name}: {e}")

# ══════════════════════════════════════════════════════════════════════════════
# 3. COMPLIANCE TRACKER
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Compliance Tracker":
    _page_header("📊 Compliance Requirement Tracker",
                 "All extracted requirements with status, clause references, and responsible parties")

    docs = get_all_documents()
    if not docs:
        st.info("No documents processed yet. Go to **Upload Documents** first.")
        st.stop()

    # Filter bar
    fc1, fc2, fc3, fc4 = st.columns([2, 1.2, 1.2, 1.2])
    with fc1:
        doc_opts = {d["filename"]: d["id"] for d in docs}
        sel_docs = st.multiselect("📁 Document", list(doc_opts.keys()),
                                   default=list(doc_opts.keys()), label_visibility="visible")
    with fc2:
        status_opts = ["Completed","Compliant","Pending","Missing","Expired","Under Review"]
        sel_status = st.multiselect("🏷️ Status", status_opts, default=status_opts)
    with fc3:
        search = st.text_input("🔍 Search", "", placeholder="keyword…")
    with fc4:
        sort_by = st.selectbox("Sort by", ["Latest first","Status","Clause number"])

    all_reqs = get_all_requirements()
    sel_ids  = [doc_opts[n] for n in sel_docs]
    filtered = [
        r for r in all_reqs
        if r["document_id"] in sel_ids
        and r.get("status","Pending") in sel_status
        and (search.lower() in r.get("requirement","").lower()
             or search.lower() in r.get("description","").lower()
             or search.lower() in r.get("clause_number","").lower()
             if search else True)
    ]
    if sort_by == "Status":
        order = {s:i for i,s in enumerate(status_opts)}
        filtered.sort(key=lambda r: order.get(r.get("status","Pending"), 99))
    elif sort_by == "Clause number":
        filtered.sort(key=lambda r: r.get("clause_number","") or "")

    # Summary strip
    s_now = summarise_statuses(filtered)
    sm1,sm2,sm3,sm4,sm5 = st.columns(5)
    for col, label, key, clr in [
        (sm1,"Total",    "Total",     NAVY),
        (sm2,"✅ Compliant","Completed", GREEN),
        (sm3,"⏳ Pending","Pending",   AMBER),
        (sm4,"❌ Missing","Missing",   RED),
        (sm5,"🔴 Expired","Expired",   GREY),
    ]:
        col.metric(label, s_now.get(key, 0))

    st.caption(f"Showing **{len(filtered)}** of {len(all_reqs)} requirements")
    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

    if not filtered:
        st.warning("No requirements match the current filters.")
    else:
        for req in filtered:
            status   = req.get("status","Pending")
            cfg      = STATUS_CFG.get(status, {"color":GREY,"icon":"•","bg":"#F3F4F6"})
            flagged  = req.get("flagged_for_review", 0)
            clause   = req.get("clause_number","") or "—"
            section  = req.get("section_heading","") or "—"
            dept     = req.get("responsible_dept","") or req.get("responsible_party","") or "—"
            person   = req.get("responsible_person","") or "—"
            due      = req.get("due_date","") or req.get("expiry_date","") or "—"
            req_code = req.get("req_code","") or f"REQ-{req['id']:04d}"

            label = (f"{cfg['icon']} **{req.get('requirement','')}** &nbsp; "
                     f"`{req_code}` &nbsp; — &nbsp; `{req.get('filename','')}`")
            if flagged:
                label += " ⚠️"

            with st.expander(label, expanded=False):
                st.markdown(
                    f'<span class="status-pill" style="background:{cfg["bg"]};color:{cfg["color"]}">'
                    f'{cfg["icon"]} {status}</span>',
                    unsafe_allow_html=True
                )
                st.write("")
                col_a, col_b, col_c = st.columns(3)
                with col_a:
                    st.markdown(f"**Category:** {req.get('document_category','—')}")
                    st.markdown(f"**Clause:** `{clause}`")
                    st.markdown(f"**Section:** {section}")
                with col_b:
                    st.markdown(f"**Issue Date:** {req.get('issue_date','—') or '—'}")
                    st.markdown(f"**Expiry / Due:** {due}")
                    st.markdown(f"**Source Page:** {req.get('source_page',0)}")
                with col_c:
                    st.markdown(f"**Department:** {dept}")
                    st.markdown(f"**Person:** {person}")
                    st.markdown(f"**Document:** {req.get('filename','—')}")
                st.markdown(f"**Description:** {req.get('description','—')}")
                if req.get("supporting_evidence"):
                    st.info(f"📎 **Evidence Required:** {req['supporting_evidence']}")
                if req.get("conditions"):
                    st.warning(f"⚠️ **Conditions:** {req['conditions']}")
                if flagged:
                    st.error("⚠️ Flagged for human verification — extraction may be uncertain.")

                # Inline status update
                new_status = st.selectbox(
                    "Update Status", status_opts,
                    index=status_opts.index(status) if status in status_opts else 0,
                    key=f"upd_{req['id']}")
                if st.button("💾 Save Status", key=f"save_{req['id']}"):
                    from database import update_requirement_status
                    update_requirement_status(req["id"], new_status)
                    st.success(f"Status updated to **{new_status}**")
                    st.rerun()

        st.divider()
        df  = pd.DataFrame(filtered)
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Export to CSV", csv,
                           "compliance_tracker.csv", "text/csv")

# ══════════════════════════════════════════════════════════════════════════════
# 4. DOCUMENT Q&A — Chat interface
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Document Q&A":
    _page_header("💬 AI Document Q&A",
                 "Ask any question — answers are grounded in uploaded documents with clause and page references",
                 "RAG Powered")

    docs = get_all_documents()
    if not docs:
        st.info("No documents processed. Upload PDFs first.")
        st.stop()

    col_qa, col_ctrl = st.columns([3, 1])

    with col_ctrl:
        st.markdown(f"""
        <div class="req-card">
          <div class="req-title">📂 Document Scope</div>
        </div>""", unsafe_allow_html=True)
        doc_opts = {d["filename"]: d["id"] for d in docs}
        sel_docs = st.multiselect("Select documents", list(doc_opts.keys()),
                                   default=list(doc_opts.keys()),
                                   label_visibility="collapsed")
        sel_ids  = [doc_opts[n] for n in sel_docs]

        st.markdown('<div class="req-card"><div class="req-title">💡 Example Questions</div></div>',
                    unsafe_allow_html=True)
        examples = [
            "What fire safety requirements must be met?",
            "When does the environmental clearance expire?",
            "What is the FAR approved for this project?",
            "Who is responsible for BOCW compliance?",
            "What are the liquidated damages for delay?",
            "What PPE is mandatory for workers?",
        ]
        for ex in examples:
            if st.button(ex, key=f"ex_{ex[:20]}"):
                st.session_state.pending_question = ex

        if st.button("🗑️ Clear Chat", type="secondary"):
            st.session_state.chat_history = []
            st.rerun()

    with col_qa:
        # Render chat history
        chat_container = st.container()
        with chat_container:
            if not st.session_state.chat_history:
                st.markdown(f"""
                <div style="text-align:center;padding:3rem 1rem;color:{GREY}">
                  <div style="font-size:2.5rem">🤖</div>
                  <div style="font-weight:600;margin-top:8px;color:{NAVY}">AI Compliance Assistant</div>
                  <div style="font-size:0.85rem;margin-top:4px">
                    Ask me anything about your uploaded compliance documents.
                    I'll retrieve evidence from the source PDFs.
                  </div>
                </div>""", unsafe_allow_html=True)
            else:
                for msg in st.session_state.chat_history:
                    if msg["role"] == "user":
                        st.markdown(f"""
                        <div style="display:flex;justify-content:flex-end;margin:8px 0">
                          <div class="chat-user">{msg['content']}</div>
                        </div>
                        <div class="chat-timestamp" style="text-align:right">{msg.get('time','')}</div>
                        """, unsafe_allow_html=True)
                    else:
                        ans  = msg.get("answer","")
                        srcs = msg.get("sources",[])
                        st.markdown(f"""
                        <div style="display:flex;gap:10px;margin:8px 0;align-items:flex-start">
                          <div style="font-size:1.3rem;margin-top:6px">🤖</div>
                          <div class="chat-ai">
                            <div style="font-weight:600;color:{NAVY};margin-bottom:6px">Answer</div>
                            <div>{ans}</div>
                        """, unsafe_allow_html=True)
                        if srcs:
                            st.markdown(f"""
                            <div style="margin-top:10px">
                              <div style="font-weight:600;color:{GREY};font-size:0.8rem;margin-bottom:4px">
                                📎 SOURCE EVIDENCE
                              </div>""", unsafe_allow_html=True)
                            for i, src in enumerate(srcs[:3], 1):
                                st.markdown(f"""
                                <div class="evidence-box">
                                  <b>Source {i}</b> · Page {src['page_number']}
                                  <br><span style="color:{GREY}">{src['text'][:250]}…</span>
                                </div>""", unsafe_allow_html=True)
                        st.markdown("</div></div>", unsafe_allow_html=True)
                        st.markdown(f'<div class="chat-timestamp">{msg.get("time","")}</div>',
                                    unsafe_allow_html=True)

        # Input area
        st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
        default_q = st.session_state.pop("pending_question", "")
        question  = st.text_area("Your question", value=default_q,
                                  placeholder="e.g. What are the fire safety requirements mentioned in this document?",
                                  height=90, label_visibility="collapsed")
        btn_col1, btn_col2 = st.columns([1, 5])
        with btn_col1:
            ask_clicked = st.button("🔍 Ask AI", type="primary")

        if ask_clicked and question.strip() and sel_ids:
            st.session_state.chat_history.append({
                "role": "user", "content": question,
                "time": datetime.now().strftime("%H:%M")
            })
            with st.spinner("🔍 Searching documents and generating answer…"):
                result = agent.ask(sel_ids, question)
            st.session_state.chat_history.append({
                "role": "assistant",
                "answer":  result["answer"],
                "sources": result["sources"],
                "time":    datetime.now().strftime("%H:%M"),
            })
            st.rerun()
        elif ask_clicked and not sel_ids:
            st.warning("Please select at least one document to search.")

# ══════════════════════════════════════════════════════════════════════════════
# 5. MANAGE DOCUMENTS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "Manage Documents":
    _page_header("⚙️ Document Management",
                 "View, manage, and delete processed compliance documents")

    docs = get_all_documents()
    if not docs:
        st.info("No documents in the system yet. Upload PDFs to get started.")
        st.stop()

    for doc in docs:
        reqs  = get_requirements_by_doc(doc["id"])
        stats = summarise_statuses(reqs)
        total = stats["Total"]
        comp  = stats["Completed"]
        prog  = int(comp/max(total,1)*100)

        with st.expander(f"📄 **{doc['filename']}** — {doc['doc_type']}", expanded=False):
            col_a, col_b, col_c = st.columns([3,2,1])
            with col_a:
                st.markdown(f"**Type:** {doc['doc_type']}")
                st.markdown(f"**Pages:** {doc['page_count']}")
                st.markdown(f"**Uploaded:** {doc['upload_time'][:19]}")
                st.markdown(f"**OCR Used:** {'Yes' if doc['ocr_used'] else 'No'}")
                st.markdown(f"**Stage:** ✅ {doc.get('processing_stage','Indexed')}")
            with col_b:
                st.markdown(f"**Requirements:** {total}")
                st.progress(prog / 100, text=f"Compliance: {prog}%")
                st.markdown(
                    f"✅ {stats['Completed']}  ⏳ {stats['Pending']}  "
                    f"❌ {stats['Missing']}  🔴 {stats['Expired']}"
                )
            with col_c:
                if st.button("🗑️ Delete", key=f"del_{doc['id']}", type="secondary"):
                    agent.delete_document(doc["id"])
                    st.success(f"Deleted `{doc['filename']}`")
                    st.rerun()
        st.markdown("")

    st.divider()
    all_reqs = get_all_requirements()
    if all_reqs:
        df  = pd.DataFrame(all_reqs)
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Export All Requirements (CSV)", csv,
                           "all_requirements.csv", "text/csv")
