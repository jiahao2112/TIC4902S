# tests/test_user_controller.py
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, patch

from bson import ObjectId
from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from app.controllers import user_controller


class TestUserController(IsolatedAsyncioTestCase):
    def setUp(self):
        self.users_db = MagicMock()
        self.request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(
                    db=SimpleNamespace(users=self.users_db)
                )
            )
        )

    async def test_signup_success(self):
        user_id = ObjectId()
        self.users_db.insert_one = AsyncMock(
            return_value=SimpleNamespace(inserted_id=user_id)
        )
        expected_response = MagicMock()

        with (
            patch.object(user_controller, "hash_password", return_value="hashed"),
            patch.object(
                user_controller, "to_user_response", return_value=expected_response
            ) as to_user_response,
        ):
            result = await user_controller.signup(
                SimpleNamespace(email="TEST@example.com", password="secret"),
                self.request,
            )

        self.assertIs(result, expected_response)
        inserted_user = self.users_db.insert_one.await_args.args[0]
        self.assertEqual(inserted_user["email"], "test@example.com")
        self.assertEqual(inserted_user["hashed_password"], "hashed")
        self.assertEqual(inserted_user["_id"], user_id)
        to_user_response.assert_called_once()

    async def test_signup_duplicate_email_returns_409(self):
        self.users_db.insert_one = AsyncMock(
            side_effect=DuplicateKeyError("duplicate email")
        )

        with patch.object(user_controller, "hash_password", return_value="hashed"):
            with self.assertRaises(HTTPException) as context:
                await user_controller.signup(
                    SimpleNamespace(email="test@example.com", password="secret"),
                    self.request,
                )

        self.assertEqual(context.exception.status_code, 409)
        self.assertEqual(
            context.exception.detail,
            "Email is already registered.",
        )

    async def test_login_success_returns_token(self):
        self.users_db.find_one = AsyncMock(
            return_value={
                "_id": ObjectId(),
                "hashed_password": "hashed",
            }
        )

        with (
            patch.object(user_controller, "verify_password", return_value=True),
            patch.object(
                user_controller,
                "create_access_token",
                return_value="test-token",
            ) as create_token,
        ):
            result = await user_controller.login(
                SimpleNamespace(email="TEST@example.com", password="secret"),
                self.request,
            )

        self.assertEqual(result.access_token, "test-token")
        create_token.assert_called_once()

    async def test_login_unknown_email_returns_401(self):
        self.users_db.find_one = AsyncMock(return_value=None)

        with self.assertRaises(HTTPException) as context:
            await user_controller.login(
                SimpleNamespace(email="missing@example.com", password="secret"),
                self.request,
            )

        self.assertEqual(context.exception.status_code, 401)
        self.assertEqual(context.exception.detail, "Invalid email or password.")

    async def test_login_wrong_password_returns_401(self):
        self.users_db.find_one = AsyncMock(
            return_value={"hashed_password": "hashed"}
        )

        with patch.object(user_controller, "verify_password", return_value=False):
            with self.assertRaises(HTTPException) as context:
                await user_controller.login(
                    SimpleNamespace(email="test@example.com", password="wrong"),
                    self.request,
                )

        self.assertEqual(context.exception.status_code, 401)

    async def test_current_user_returns_user_response(self):
        user = {"_id": ObjectId(), "email": "test@example.com"}
        expected_response = MagicMock()

        with patch.object(
            user_controller, "to_user_response", return_value=expected_response
        ):
            result = await user_controller.current_user(current_user=user)

        self.assertIs(result, expected_response)