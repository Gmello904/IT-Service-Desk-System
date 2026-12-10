import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from .config import settings
from .database import Base, SessionLocal, engine
from .routers import audit, auth, dashboard, tickets, users
from .seed import seed


def init_db(retries: int = 30) -> None:
    """Create tables and seed; retries so the API can start before Postgres is ready."""
    for attempt in range(retries):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            break
        except Exception:  # noqa: BLE001
            if attempt == retries - 1:
                raise
            time.sleep(1)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed(db)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="IT Service Desk API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth.router, users.router, tickets.router, dashboard.router, audit.router):
    app.include_router(r)


@app.get("/api/health")
def health():
    return {"status": "ok"}
