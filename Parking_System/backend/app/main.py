from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse

from .config import settings
from .db import Base, engine
from .routers import admin, auth, lots, me, reservations

STATIC = Path(__file__).parent / "static"


def create_app() -> FastAPI:
    app = FastAPI(title="Parking System API", version="1.0.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for r in (auth.router, me.router, lots.router, reservations.router, admin.router):
        app.include_router(r, prefix="/api")

    @app.get("/", include_in_schema=False)
    def root():
        return RedirectResponse("/docs")

    @app.get("/admin", include_in_schema=False)
    def admin_dashboard():
        return FileResponse(STATIC / "admin" / "index.html")

    @app.get("/api/health", tags=["meta"])
    def health():
        return {"ok": True}

    return app


Base.metadata.create_all(bind=engine)
app = create_app()
