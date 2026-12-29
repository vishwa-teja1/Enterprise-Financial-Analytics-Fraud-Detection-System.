from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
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
