from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.core.config import settings
from app.database.session import Base, engine
from app.models import *  # noqa: F401, F403
from app.api import auth, transactions, datasets, fraud, analytics, investigations, reports, models_api, audit

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Enterprise Financial Analytics & Fraud Detection System (EFAD) REST API",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(transactions.router)
app.include_router(datasets.router)
app.include_router(fraud.router)
app.include_router(analytics.router)
app.include_router(investigations.router)
app.include_router(reports.router)
app.include_router(models_api.router)
app.include_router(audit.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
    }


frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
if frontend_dir.is_dir():
    app.mount("/assets", StaticFiles(directory=frontend_dir / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def serve_frontend(path: str):
        if path.startswith("api/") or Path(path).suffix:
            raise HTTPException(status_code=404)
        return FileResponse(frontend_dir / "index.html")
