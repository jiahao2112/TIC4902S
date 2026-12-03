# app/entry_points/ai.py

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pymongo import ASCENDING
from pymongo.errors import PyMongoError
from groq import AsyncGroq

from app.core.ai_config import GROQ_API_KEY
from app.core.db_config import SECRET_KEY
from app.core.logger import logger
from app.db.database import create_client, create_indexes, get_database
from app.routes.ai import router as ai_router

async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.groq_client = AsyncGroq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

    if not SECRET_KEY:
        raise RuntimeError("SECRET_KEY is not set. Set SECRET_KEY in your .env file.")

    app.state.mongo_client = create_client()
    app.state.db = get_database(app.state.mongo_client)

    try:
        await create_indexes(
            app.state.db,
            "trips",
            [("user_id", ASCENDING)],
            unique=False
        )
        logger.info("Connected to MongoDB")
        yield
    except PyMongoError:
        logger.exception("Could not connect to MongoDB")
        raise
    finally:
        if app.state.groq_client is not None:
            await app.state.groq_client.close()

        if hasattr(app.state, "mongo_client"):
            await app.state.mongo_client.close()


app = FastAPI(version="1.0.0", lifespan=lifespan)
app.include_router(ai_router)