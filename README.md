# Agentic Compliance Tracking Framework

> **Paper:** *An Agentic Document Intelligence Framework for Automated Compliance Tracking Using Retrieval-Augmented Generation*
> **Author:** Sai Shiva Anantha · M.Tech AI · Dayananda Sagar University

---

## 📋 Overview

An end-to-end AI system that transforms unstructured construction and real-estate compliance PDFs into a structured, traceable compliance tracker. It uses OCR, LLMs (Gemini), RAG (FAISS), and a Streamlit dashboard.

---

## 🗂️ Project Structure

```
service agent/
├── app/
│   ├── main.py          # Streamlit dashboard (Layer 6)
│   ├── agent.py         # Service agent orchestrator (Layer 5)
│   ├── ingestion.py     # File upload handler (Layer 1)
│   ├── ocr.py           # PyMuPDF + Tesseract OCR (Layer 2)
│   ├── extractor.py     # Gemini LLM extraction (Layer 3)
│   ├── rag.py           # FAISS vector store + RAG (Layer 4)
│   ├── validator.py     # Status rules engine (Layer 5)
│   ├── database.py      # SQLite structured storage
│   └── utils.py         # Shared helpers
├── data/
│   ├── uploads/         # Uploaded PDFs
│   ├── vector_store/    # FAISS index files
│   └── compliance.db    # SQLite database (auto-created)
├── .env.example
├── requirements.txt
└── README.md
```

---

## ⚡ Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

> **Tesseract OCR** (optional, for scanned PDFs):
> - Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki
> - macOS: `brew install tesseract`
> - Linux: `sudo apt install tesseract-ocr`

### 2. Set your Gemini API key

```bash
copy .env.example .env
# Edit .env and add your key:
# GOOGLE_API_KEY=your_key_here
```

Get a free key at: https://aistudio.google.com/app/apikey

### 3. Run the dashboard

```bash
cd app
streamlit run main.py
```

---

## 🔲 Six-Layer Architecture

| Layer | Component | Technology |
|---|---|---|
| 1 | Document Input | Streamlit file uploader |
| 2 | Document Intelligence | PyMuPDF + Tesseract OCR |
| 3 | Information Extraction | Gemini 1.5 Flash (LLM) |
| 4 | Knowledge Retrieval | Sentence Transformers + FAISS + RAG |
| 5 | Agentic Validation | Service Agent + Rules Engine |
| 6 | Presentation | Streamlit Dashboard |

---

## 📌 Compliance Status Categories

| Status | Meaning |
|---|---|
| ✅ Completed | Evidence present + issue date found |
| ⏳ Pending | Requirement identified, awaiting evidence |
| ❌ Missing | Required evidence not found |
| 🔴 Expired | Expiry date has passed |

---

## 🧪 Supported Document Types

- Building Approvals
- Environmental Clearances
- Fire Safety Certificates
- Pollution Control Certificates
- Labour Compliance Records
- Contracts & Agreements
- Government Regulations

---

## 📊 Evaluation Metrics (from paper)

- **Requirement Extraction:** Precision, Recall, F1-score
- **Date Extraction:** Exact-match accuracy
- **Retrieval (RAG):** Precision@K, Recall@K, MRR
- **Evidence Matching:** Precision, Recall, F1-score
- **Processing Time:** Avg. seconds/document vs manual baseline
