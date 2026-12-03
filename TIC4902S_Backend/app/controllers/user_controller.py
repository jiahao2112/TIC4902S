from app.core.security import create_access_token, create_access_token, hash_password, verify_password
from app.schemas.user import LoginRequest, SignupRequest, TokenResponse, TokenResponse, UserResponse
from app.services.user_service import to_user_response, get_current_user
from fastapi import Depends, FastAPI, HTTPException, Request
from collections.abc import AsyncIterator
from app.core.logger import logger
from datetime import datetime, timezone
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

async def signup(signup_request: SignupRequest, request: Request) -> UserResponse:
    email = signup_request.email.lower()
    user = {
        "email": email,
        "hashed_password": hash_password(signup_request.password),
        "created_at": datetime.now(timezone.utc),
    }
    try:
        result = await request.app.state.db.users.insert_one(user)
    except DuplicateKeyError as exc:
        logger.warning(f"Signup failed: {email} is already registered")
        raise HTTPException(status_code=409, detail="Email is already registered.") from exc

    user["_id"] = result.inserted_id
    logger.info(f"User {result.inserted_id} signed up")
    return to_user_response(user)

async def login(login_request: LoginRequest, request: Request) -> TokenResponse:
    email = login_request.email.lower()
    user = await request.app.state.db.users.find_one({"email": email})
    if user is None or not verify_password(login_request.password, user["hashed_password"]):
        logger.warning(f"Login failed for {email}")
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    logger.info(f"User {user['_id']} logged in")
    return TokenResponse(access_token=create_access_token(str(user["_id"])))

async def current_user(current_user: dict = Depends(get_current_user)) -> UserResponse:
    return to_user_response(current_user)