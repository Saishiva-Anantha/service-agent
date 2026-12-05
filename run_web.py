"""
run_web.py — Launch Puravankara Compliance Intelligence Website.
Usage: python run_web.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP_DIR = ROOT / "app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import uvicorn


def main() -> None:
    print("=" * 64)
    print("  PURAVANKARA LIMITED — Compliance Intelligence Portal")
    print("  Web URL : http://127.0.0.1:8000")
    print("  API Docs: http://127.0.0.1:8000/api/health")
    print("=" * 64)
    uvicorn.run("web_server:app", host="127.0.0.1", port=8000, reload=False, log_level="info")


if __name__ == "__main__":
    main()
