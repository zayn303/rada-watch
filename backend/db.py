import logging
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from backend.config import settings

logger = logging.getLogger(__name__)

_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


async def connect_db() -> None:
    global _client, _db
    _client = AsyncIOMotorClient(settings.MONGODB_URL)
    _db = _client[settings.MONGODB_DB]
    await _setup_indexes()
    logger.info("MongoDB connected: %s/%s", settings.MONGODB_URL, settings.MONGODB_DB)


async def disconnect_db() -> None:
    global _client
    if _client:
        _client.close()
        logger.info("MongoDB disconnected")


def get_db() -> AsyncIOMotorDatabase:
    if _db is None:
        raise RuntimeError("DB not initialized — call connect_db() first")
    return _db


async def _setup_indexes() -> None:
    db = _db
    await db["mps"].create_index("mp_id", unique=True)

    await db["bills"].create_index("bill_id", unique=True)
    await db["bills"].create_index("date")

    await db["votes"].create_index("vote_id", unique=True)
    await db["votes"].create_index([("bill_id", 1), ("mp_id", 1)])

    await db["alerts"].create_index("mp_id")
    await db["alerts"].create_index("created_at")

    logger.info("MongoDB indexes created")
