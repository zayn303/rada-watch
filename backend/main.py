from contextlib import asynccontextmanager
from fastapi import FastAPI
from backend.db import connect_db, disconnect_db, get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await disconnect_db()


app = FastAPI(title="TheyWork4You", lifespan=lifespan)


@app.get("/health")
async def health():
    try:
        db = get_db()
        await db.command("ping")
        db_status = "connected"
    except Exception:
        db_status = "error"
    return {"status": "ok", "db": db_status}
