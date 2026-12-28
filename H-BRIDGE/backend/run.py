"""
run.py
Convenience runner to start the H-BRIDGE FastAPI backend on http://127.0.0.1:8000.
"""

import sys
from pathlib import Path
import uvicorn

# Ensure backend root is in PYTHONPATH
sys.path.insert(0, str(Path(__file__).resolve().parent))

if __name__ == "__main__":
    print("=" * 65)
    print("Starting H-BRIDGE Backend API on http://127.0.0.1:8000")
    print("Documentation available at http://127.0.0.1:8000/docs")
    print("=" * 65)
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=False)
