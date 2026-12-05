"""
process_samples.py — Run all 5 sample PDFs through the full AI pipeline.
Run from project root: python process_samples.py
"""
import sys, os
from pathlib import Path

# Add app directory to path
APP_DIR = Path(__file__).parent / "app"
sys.path.insert(0, str(APP_DIR))

# Load environment variables
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

from database import init_db, get_all_documents
from agent import ServiceAgent

UPLOADS = Path(__file__).parent / "data" / "uploads"

SAMPLE_DOCS = [
    "DOC1_Building_Plan_Approval.pdf",
    "DOC2_Environmental_Clearance.pdf",
    "DOC3_Fire_Safety_Compliance.pdf",
    "DOC4_Labour_Safety_Compliance.pdf",
    "DOC5_Construction_Contract_Compliance.pdf",
]

def main():
    print("\n🏗  Purvankara AI Compliance Platform — Sample Document Processor")
    print("=" * 60)

    # Init DB
    init_db()
    print("✅ Database initialised")

    # Init agent
    agent = ServiceAgent()

    # Check which docs already processed
    existing = {doc["filename"] for doc in get_all_documents()}
    print(f"📂 Already processed: {len(existing)} document(s)")

    total = 0
    for fname in SAMPLE_DOCS:
        pdf_path = UPLOADS / fname
        if not pdf_path.exists():
            print(f"  ⚠️  File not found: {fname}")
            continue

        if fname in existing:
            print(f"  ⏭️  Already indexed: {fname}")
            continue

        print(f"\n  🔄 Processing: {fname}")
        try:
            result = agent.process_document(str(pdf_path))
            reqs = result.get("requirements_count", len(result.get("requirements", [])))
            pages = result.get("page_count", 0)
            elapsed = result.get("processing_time_sec", 0)
            print(f"     ✅ Done — {pages} pages, {reqs} requirements extracted in {elapsed}s")
            total += 1
        except Exception as e:
            import traceback
            print(f"     ❌ Error: {e}")
            traceback.print_exc()

    print(f"\n{'=' * 60}")
    print(f"✅ Processing complete — {total} new document(s) processed")

    # Summary
    all_docs = get_all_documents()
    print(f"\n📊 Database Summary:")
    print(f"   Total documents : {len(all_docs)}")
    for d in all_docs:
        print(f"   • {d['filename']}  ({d.get('processing_stage','?')})")

if __name__ == "__main__":
    main()
