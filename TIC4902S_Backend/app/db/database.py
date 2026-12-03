from pymongo import ASCENDING, AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.core.db_config import MONGODB_DB_NAME, MONGODB_URL


def create_client() -> AsyncMongoClient:
    return AsyncMongoClient(MONGODB_URL)


def get_database(client: AsyncMongoClient) -> AsyncDatabase:
    return client[MONGODB_DB_NAME]


async def create_indexes(db: AsyncDatabase, collection_name: str, fields: list[tuple[str, int]], unique: bool) -> None:
    # Unique index
    await db[collection_name].create_index(fields, unique=unique)
