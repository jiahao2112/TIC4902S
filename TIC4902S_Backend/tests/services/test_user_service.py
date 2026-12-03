# tests/test_user_service.py
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, patch

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException
from jwt import InvalidTokenError

from app.services import user_service


class TestToUserResponse:
    def test_converts_database_user(self):
        user_id = ObjectId()

        result = user_service.to_user_response(
            {"_id": user_id, "email": "test@example.com"}
        )

        assert result.id == str(user_id)
        assert result.email == "test@example.com"


class TestGetCurrentUser(IsolatedAsyncioTestCase):
    def setUp(self):
        self.users_db = MagicMock()
        self.users_db.find_one = AsyncMock()

        self.request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(
                    db=SimpleNamespace(users=self.users_db)
                )
            )
        )

    async def test_returns_user_for_valid_token(self):
        user_id = ObjectId()
        user = {"_id": user_id, "email": "test@example.com"}
        self.users_db.find_one.return_value = user

        credentials = SimpleNamespace(credentials="valid-token")

        with patch.object(
            user_service, "decode_access_token", return_value=str(user_id)
        ):
            result = await user_service.get_current_user(
                self.request, credentials
            )

        self.assertEqual(result, user)
        self.users_db.find_one.assert_awaited_once_with({"_id": user_id})

    async def test_missing_credentials_returns_401(self):
        with self.assertRaises(HTTPException) as context:
            await user_service.get_current_user(self.request, None)

        self.assertEqual(context.exception.status_code, 401)
        self.assertEqual(
            context.exception.headers["WWW-Authenticate"], "Bearer"
        )
        self.users_db.find_one.assert_not_awaited()

    async def test_invalid_token_returns_401(self):
        credentials = SimpleNamespace(credentials="invalid-token")

        with patch.object(
            user_service,
            "decode_access_token",
            side_effect=InvalidTokenError("Invalid token"),
        ):
            with self.assertRaises(HTTPException) as context:
                await user_service.get_current_user(self.request, credentials)

        self.assertEqual(context.exception.status_code, 401)
        self.users_db.find_one.assert_not_awaited()

    async def test_invalid_user_id_returns_401(self):
        credentials = SimpleNamespace(credentials="valid-token")

        with patch.object(
            user_service, "decode_access_token", return_value="not-an-object-id"
        ):
            with self.assertRaises(HTTPException) as context:
                await user_service.get_current_user(self.request, credentials)

        self.assertEqual(context.exception.status_code, 401)
        self.users_db.find_one.assert_not_awaited()

    async def test_unknown_user_returns_401(self):
        user_id = ObjectId()
        self.users_db.find_one.return_value = None
        credentials = SimpleNamespace(credentials="valid-token")

        with patch.object(
            user_service, "decode_access_token", return_value=str(user_id)
        ):
            with self.assertRaises(HTTPException) as context:
                await user_service.get_current_user(self.request, credentials)

        self.assertEqual(context.exception.status_code, 401)
        self.users_db.find_one.assert_awaited_once_with({"_id": user_id})