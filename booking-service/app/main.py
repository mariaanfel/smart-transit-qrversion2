"""Booking service - creates bookings, tickets and QR codes."""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select, text

from .db import SessionLocal, engine
from .models.models import Base, Route
from .routes import bookings, routes, tickets

# Sample routes inserted on first start when AUTO_CREATE_TABLES is on (replaces database/init.sql
# for local/dev/test runs so the app is self-sufficient without the separate database folder).
_SAMPLE_ROUTES = [
    ("Tizi Ouzou", "Algiers", 300),
    ("Algiers", "Tizi Ouzou", 300),
    ("Tizi Ouzou", "Bejaia", 500),
    ("Algiers", "Oran", 1500),
    ("Algiers", "Constantine", 1800),
]


def _seed_routes() -> None:
    """Insert sample routes only if the routes table is empty (idempotent)."""
    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(Route)):
            return
        db.add_all([Route(origin=o, destination=d, price=p) for o, d, p in _SAMPLE_ROUTES])
        db.commit()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # When AUTO_CREATE_TABLES is on (local/dev/test/docker-compose without init.sql), create the
    # schema from the SQLAlchemy models and seed sample routes so the app is usable immediately.
    if os.getenv("AUTO_CREATE_TABLES", "false").lower() == "true":
        Base.metadata.create_all(engine)
        _seed_routes()
    yield


app = FastAPI(title="Booking Service", version=os.getenv("APP_VERSION", "1.0.0"), lifespan=lifespan,
              description="Smart Transit and QR Ticketing - bookings, tickets and QR codes")

origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",")]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])

app.include_router(routes.router)
app.include_router(bookings.router)
app.include_router(tickets.router)


@app.get("/health", tags=["health"])
def health():
    """Liveness probe: the process is running."""
    return {"status": "ok", "service": "booking-service", "version": app.version}


@app.get("/ready", tags=["health"])
def ready():
    """Readiness probe: the database is reachable."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ready"}
