"""
main.py
FastAPI application entrypoint for H-BRIDGE.
Configures CORS, database lifespans, router endpoints, and structured exception handlers.
"""

import sys
from pathlib import Path

# Ensure H-BRIDGE project root is on sys.path for sibling agent package imports regardless of uvicorn invocation
_PROJECT_ROOT = str(Path(__file__).resolve().parents[2])
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.api import (
    accounts_router,
    admin_router,
    agent_router,
    auth_router,
    enrollment_router,
    health_router,
    transfers_router,
    verification_router
)
from app.database.seed import seed_database
from app.database.session import Base, engine

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure tables exist and seed baseline demo state.
    # Restricted to the 20 baseline tables (see app.models.BASELINE_TABLE_NAMES):
    # adaptive and receipt-lifecycle tables are owned by the alembic revision
    # chain (rev_002/rev_003) and are created with their indexes and triggers
    # only by the migrations - a full-metadata create_all here would break the
    # seed-first -> alembic workflow on fresh databases.
    print("[H-BRIDGE Backend] Initializing database and verifying model dependencies...")
    from app.models import BASELINE_TABLE_NAMES
    Base.metadata.create_all(
        bind=engine,
        tables=[Base.metadata.tables[n] for n in BASELINE_TABLE_NAMES
                if n in Base.metadata.tables],
    )
    seed_database()
    yield
    print("[H-BRIDGE Backend] Gracefully shutting down...", flush=True)
    # Shutdown: fold the WAL back into the main database file so the .db at
    # rest is ALWAYS self-contained. Real incident (2026-11-12): the project
    # folder was moved while a previous server instance still held the live
    # WAL, and the copied database caught a partially-checkpointed state -
    # a real DeviceCredential was lost while sibling rows survived. A
    # checkpoint at exit makes every later move/copy of a STOPPED stack safe.
    try:
        with engine.connect() as conn:
            conn.exec_driver_sql("PRAGMA wal_checkpoint(TRUNCATE)")
        print("[H-BRIDGE Backend] SQLite WAL checkpointed; database file is self-contained at rest.", flush=True)
    except Exception as exc:
        print(f"[H-BRIDGE Backend] Shutdown WAL checkpoint skipped (non-fatal): {exc}", flush=True)

app = FastAPI(
    title="H-BRIDGE: Hybrid Behavioral Recognition Engine",
    description="Desktop Banking Simulation with BHS, BDS, and Feature-Level Multimodal Fusion",
    version="2.0.0",
    lifespan=lifespan
)

# CORS Middleware for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(auth_router)
app.include_router(enrollment_router)
app.include_router(accounts_router)
app.include_router(transfers_router)
app.include_router(verification_router)
app.include_router(agent_router)
app.include_router(admin_router)
app.include_router(health_router)

from fastapi.exceptions import HTTPException as FastAPIHTTPException
from starlette.exceptions import HTTPException as StarletteHTTPException

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    if isinstance(exc, (FastAPIHTTPException, StarletteHTTPException)):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail}
        )
    print(f"[Global Exception Handler] Unhandled error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Transaction safely held in current state."}
    )

from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# Mount pre-built React frontend if available for zero-config single-port execution
frontend_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    assets_dir = frontend_dist / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/")
    async def serve_root():
        return FileResponse(frontend_dist / "index.html")

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        # API namespace must fail honestly: an unknown /api path is a 404 JSON,
        # never a 200 HTML page (a fabricated-looking success breaks clients).
        if full_path == "api" or full_path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Not Found"})
        target_file = frontend_dist / full_path
        if full_path and target_file.is_file():
            return FileResponse(target_file)
        return FileResponse(frontend_dist / "index.html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)

