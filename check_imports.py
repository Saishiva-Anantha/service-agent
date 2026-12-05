import sys
sys.path.insert(0, r"d:\dsu\project purvankara\service agent\app")

errors = []
modules = ["utils", "database", "ocr", "extractor", "rag", "validator", "agent", "ingestion"]
for m in modules:
    try:
        __import__(m)
        print(f"  OK  {m}")
    except Exception as e:
        print(f"  ERR {m}: {e}")
        errors.append((m, str(e)))

if not errors:
    print("\nALL MODULES IMPORTED SUCCESSFULLY")
else:
    print(f"\n{len(errors)} error(s) found")
