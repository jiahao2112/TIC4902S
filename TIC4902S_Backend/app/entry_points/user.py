# app/entry_points/ai.py

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pymongo import ASCENDING
from pymongo.errors import PyMongoError

from fastapi import FastAPI
from fastapi.security import HTTPBearer


from app.core.db_config import SECRET_KEY
from app.core.logger import logger
from app.db.database import create_client, create_indexes, get_database
from app.routes.user import router as user_router

async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    if not SECRET_KEY:
        logger.critical("SECRET_KEY is not set. Set SECRET_KEY in your .env file.")
        raise RuntimeError("SECRET_KEY is not set. Set SECRET_KEY in your .env file.")

    app.state.mongo_client = create_client()
    app.state.db = get_database(app.state.mongo_client)
    try:
        await create_indexes(app.state.db, "users", [("email", 1)], unique=True) #ascending index for email field
        logger.info("Connected to MongoDB")
    except PyMongoError as exc:
        logger.critical(f"Could not connect to MongoDB: {exc}")
        await app.state.mongo_client.close()
        raise

    yield

    await app.state.mongo_client.close()


app = FastAPI(version="1.0.0", lifespan=lifespan)

app.include_router(user_router)