"""FastAPI main application with MySQL startup, seeding, and real-time background stream."""
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.config import get_settings
from app.database import Base, SessionLocal, check_mysql_connection, engine
from app.realtime import market_stream_loop
from app.routers import advisory, auth_farms, expert_admin, realtime_routes
from app.seed import seed_database

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables if not present & seed demo data
    try:
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            seed_database(db)
        finally:
            db.close()
    except Exception as exc:
        print(f"[Startup warning] MySQL init skipped or failed: {exc}")

    stream_task = asyncio.create_task(market_stream_loop())
    try:
        yield
    finally:
        stream_task.cancel()


app = FastAPI(
    title="AI Crop Profitability & Smart Advisory API",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_farms.router)
app.include_router(advisory.router)
app.include_router(expert_admin.router)
app.include_router(realtime_routes.router)


@app.get("/health")
def health():
    db_ok = check_mysql_connection()
    db_kind = "SQLite" if settings.DATABASE_URL.startswith("sqlite") else "MySQL"
    return {
        "status": "ok" if db_ok else "degraded",
        "api": "API OK",
        "mysql": f"{db_kind} OK" if db_ok else f"{db_kind} ERROR",
        "mysql_connected": db_ok,
    }


WEB_DIST = Path("web/dist")
if (WEB_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(WEB_DIST / "assets")), name="assets")


@app.get("/")
def serve_spa():
    index_file = WEB_DIST / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": "API running. Build web/dist or open /docs."}
