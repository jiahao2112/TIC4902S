from collections.abc import AsyncIterator
from datetime import datetime, timezone
from jwt import InvalidTokenError
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials

from app.core.logger import logger
from app.core.security import decode_access_token
from app.schemas.user import UserResponse
from app.core.security import bearer_scheme


def to_user_response(user: dict) -> UserResponse:
    return UserResponse(id=str(user["_id"]), email=user["email"])


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or expired token.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized

    try:
        user_id = ObjectId(decode_access_token(credentials.credentials))
    except (InvalidTokenError, InvalidId, KeyError) as exc:
        logger.warning(f"Rejected token: {exc}")
        raise unauthorized from exc

    user = await request.app.state.db.users.find_one({"_id": user_id})
    if user is None:
        logger.warning(f"Token for unknown user {user_id}")
        raise unauthorized
    return user