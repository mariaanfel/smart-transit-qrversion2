"""Validation service - validates QR tickets and allows each ticket to be used only once."""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from .db import engine
from .models.models import Base
from .routes import validate


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # In Docker/Kubernetes the schema is created by database/init.sql. Only create tables when asked (tests, local dev).
    if os.getenv("AUTO_CREATE_TABLES", "false").lower() == "true":
        Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Validation Service", version=os.getenv("APP_VERSION", "1.0.0"), lifespan=lifespan,
              description="Smart Transit and QR Ticketing - ticket validation (single use)")

origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",")]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])
app.include_router(validate.router)


@app.get("/health", tags=["health"])
def health():
    """Liveness probe: the process is running."""
    return {"status": "ok", "service": "validation-service", "version": app.version}


@app.get("/ready", tags=["health"])
def ready():
    """Readiness probe: the database is reachable."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ready"}
