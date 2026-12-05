import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "app"))

from database import init_db, get_all_documents, get_all_requirements
from collections import Counter

init_db()
docs = get_all_documents()
reqs = get_all_requirements()

print(f"Documents    : {len(docs)}")
print(f"Requirements : {len(reqs)}")

statuses = Counter(r["status"] for r in reqs)
print("\nStatus breakdown:")
for s, c in statuses.items():
    print(f"  {s:20s}: {c}")

print("\nPer-document:")
for d in docs:
    dr = [r for r in reqs if r["document_id"] == d["id"]]
    print(f"  {d['filename']}: {len(dr)} requirements  [{d.get('processing_stage','?')}]")
