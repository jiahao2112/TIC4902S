from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import bcrypt
import jwt
import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.core.security import verify_password
from app.services.user_service import user_service

TEST_SECRET_KEY = "test-secret-key-for-unit-tests-only"
VALID_EMAIL = "alice@example.com"
VALID_PASSWORD = "password123"

userServiceClient = TestClient(user_service)


class FakeUsersCollection:
    """In-memory stand-in for the MongoDB users collection, so tests never touch a real database."""

    def __init__(self):
        self.documents = []

    async def insert_one(self, document):
        # Mirrors the unique index on email
        if any(existing["email"] == document["email"] for existing in self.documents):
            raise DuplicateKeyError("E11000 duplicate key error collection: users index: email_1")
        stored = {**document, "_id": ObjectId()}
        self.documents.append(stored)
        return MagicMock(inserted_id=stored["_id"])

    async def find_one(self, query):
        for document in self.documents:
            if all(document.get(key) == value for key, value in query.items()):
                return document
        return None


#Mock MongoDB, logger and secret key
@pytest.fixture
def fake_db():
    real_gensalt = bcrypt.gensalt
    db = SimpleNamespace(users=FakeUsersCollection())
    with patch("app.services.user_service.logger") as mock_logger, \
    patch("app.services.user_service.SECRET_KEY", TEST_SECRET_KEY), \
    patch("app.core.security.SECRET_KEY", TEST_SECRET_KEY), \
    patch("app.core.security.bcrypt.gensalt", lambda: real_gensalt(rounds=4)):
        # Fewer bcrypt rounds keeps the tests fast; hashing still works the same way
        mock_logger.disabled = True
        user_service.state.db = db
        yield db


#Mock the MongoDB client used during startup
@pytest.fixture
def mock_mongo():
    with patch("app.services.user_service.create_client") as mock_create_client, \
    patch("app.services.user_service.get_database") as mock_get_database, \
    patch("app.services.user_service.create_indexes", new_callable=AsyncMock) as mock_create_indexes, \
    patch("app.services.user_service.logger") as mock_logger, \
    patch("app.services.user_service.SECRET_KEY", TEST_SECRET_KEY):
        mock_logger.disabled = True
        mock_client = mock_create_client.return_value
        mock_client.close = AsyncMock()
        mock_db = mock_get_database.return_value
        yield SimpleNamespace(client=mock_client, db=mock_db, create_indexes=mock_create_indexes)


def signup(email=VALID_EMAIL, password=VALID_PASSWORD):
    return userServiceClient.post("/signup", json={"email": email, "password": password})


def login(email=VALID_EMAIL, password=VALID_PASSWORD):
    return userServiceClient.post("/login", json={"email": email, "password": password})


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def make_token(subject, expires_in_minutes=60, secret_key=TEST_SECRET_KEY):
    expire = datetime.now(timezone.utc) + timedelta(minutes=expires_in_minutes)
    return jwt.encode({"sub": subject, "exp": expire}, secret_key, algorithm="HS256")


class TestLifespan:
    def test_lifespan_start(self, mock_mongo):
        with TestClient(user_service):
            assert user_service.state.mongo_client is mock_mongo.client
            assert user_service.state.db is mock_mongo.db
            mock_mongo.create_indexes.assert_awaited_once_with(mock_mongo.db)

    def test_lifespan_stop(self, mock_mongo):
        with TestClient(user_service):
            pass

        mock_mongo.client.close.assert_awaited_once()

    def test_lifespan_missing_secret_key(self, mock_mongo):
        with patch("app.services.user_service.SECRET_KEY", ""):
            with pytest.raises(RuntimeError, match="SECRET_KEY is not set"):
                with TestClient(user_service):
                    pass

    def test_lifespan_mongodb_unreachable(self, mock_mongo):
        mock_mongo.create_indexes.side_effect = PyMongoError("Connection refused")

        with pytest.raises(PyMongoError):
            with TestClient(user_service):
                pass

        mock_mongo.client.close.assert_awaited_once()


class TestSignup:
    def test_signup_success(self, fake_db):
        response = signup()

        assert response.status_code == 201
        assert response.json()["email"] == VALID_EMAIL
        assert ObjectId.is_valid(response.json()["id"])
        assert "password" not in response.json()
        assert "hashed_password" not in response.json()

    def test_signup_stores_hashed_password(self, fake_db):
        signup()

        stored_user = fake_db.users.documents[0]
        assert stored_user["hashed_password"] != VALID_PASSWORD
        assert verify_password(VALID_PASSWORD, stored_user["hashed_password"])
        assert "password" not in stored_user

    def test_signup_lowercases_email(self, fake_db):
        response = signup(email="Alice@Example.COM")

        assert response.status_code == 201
        assert response.json()["email"] == VALID_EMAIL
        assert fake_db.users.documents[0]["email"] == VALID_EMAIL

    def test_signup_duplicate_email(self, fake_db):
        signup()

        response = signup()

        assert response.status_code == 409
        assert response.json()["detail"] == "Email is already registered."

    def test_signup_duplicate_email_different_case(self, fake_db):
        signup()

        response = signup(email="ALICE@example.com")

        assert response.status_code == 409

    def test_signup_invalid_email(self, fake_db):
        response = signup(email="not-an-email")

        assert response.status_code == 422
        assert fake_db.users.documents == []

    def test_signup_password_too_short(self, fake_db):
        response = signup(password="short")

        assert response.status_code == 422
        assert fake_db.users.documents == []

    def test_signup_password_too_long(self, fake_db):
        response = signup(password="a" * 73)

        assert response.status_code == 422
        assert fake_db.users.documents == []

    def test_signup_missing_fields(self, fake_db):
        response = userServiceClient.post("/signup", json={})

        assert response.status_code == 422


class TestLogin:
    def test_login_success(self, fake_db):
        user_id = signup().json()["id"]

        response = login()

        assert response.status_code == 200
        assert response.json()["token_type"] == "bearer"
        payload = jwt.decode(response.json()["access_token"], TEST_SECRET_KEY, algorithms=["HS256"])
        assert payload["sub"] == user_id
        assert "exp" in payload

    def test_login_email_case_insensitive(self, fake_db):
        signup()

        response = login(email="ALICE@Example.com")

        assert response.status_code == 200

    def test_login_wrong_password(self, fake_db):
        signup()

        response = login(password="wrongpassword")

        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid email or password."

    def test_login_unknown_email(self, fake_db):
        response = login(email="nobody@example.com")

        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid email or password."

    def test_login_missing_fields(self, fake_db):
        response = userServiceClient.post("/login", json={"email": VALID_EMAIL})

        assert response.status_code == 422


class TestMe:
    def test_me_success(self, fake_db):
        user_id = signup().json()["id"]
        token = login().json()["access_token"]

        response = userServiceClient.get("/me", headers=auth_header(token))

        assert response.status_code == 200
        assert response.json() == {"id": user_id, "email": VALID_EMAIL}

    def test_me_no_token(self, fake_db):
        response = userServiceClient.get("/me")

        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid or expired token."
        assert response.headers["WWW-Authenticate"] == "Bearer"

    def test_me_malformed_token(self, fake_db):
        response = userServiceClient.get("/me", headers=auth_header("abc.def.ghi"))

        assert response.status_code == 401

    def test_me_expired_token(self, fake_db):
        user_id = signup().json()["id"]
        token = make_token(user_id, expires_in_minutes=-1)

        response = userServiceClient.get("/me", headers=auth_header(token))

        assert response.status_code == 401

    def test_me_token_with_invalid_user_id(self, fake_db):
        token = make_token("not-an-object-id")

        response = userServiceClient.get("/me", headers=auth_header(token))

        assert response.status_code == 401

    def test_me_token_for_deleted_user(self, fake_db):
        signup()
        token = login().json()["access_token"]
        fake_db.users.documents.clear()

        response = userServiceClient.get("/me", headers=auth_header(token))

        assert response.status_code == 401

    def test_me_token_without_subject(self, fake_db):
        expire = datetime.now(timezone.utc) + timedelta(minutes=60)
        token = jwt.encode({"exp": expire}, TEST_SECRET_KEY, algorithm="HS256")

        response = userServiceClient.get("/me", headers=auth_header(token))

        assert response.status_code == 401
