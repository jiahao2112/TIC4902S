# tests/test_ai_controller.py
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, patch

from pymongo.errors import PyMongoError

from app.controllers import ai_controller


class TestGenerate(IsolatedAsyncioTestCase):
    def setUp(self):
        self.user_request = SimpleNamespace(user_id="user-123")
        self.groq_client = MagicMock()
        self.trips_db = MagicMock()
        self.request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(
                    db=SimpleNamespace(trips=self.trips_db)
                )
            )
        )
        self.generate_request = MagicMock()
        self.generated_plan = SimpleNamespace(destinations=["destination"])
        self.expected_response = MagicMock()

        self.check_client = self.enterContext(
            patch.object(
                ai_controller,
                "check_groq_client",
                return_value=self.groq_client,
            )
        )
        self.create_request = self.enterContext(
            patch.object(
                ai_controller,
                "create_generate_request",
                new_callable=AsyncMock,
                return_value=self.generate_request,
            )
        )
        self.generate_plan = self.enterContext(
            patch.object(
                ai_controller,
                "generate_plan",
                new_callable=AsyncMock,
                return_value=self.generated_plan,
            )
        )
        self.store_plan = self.enterContext(
            patch.object(
                ai_controller,
                "store_created_plan",
                new_callable=AsyncMock,
            )
        )
        self.chat_response = self.enterContext(
            patch.object(
                ai_controller,
                "ChatResponse",
                return_value=self.expected_response,
            )
        )

    async def test_generate_stores_plan_and_returns_response(self):
        result = await ai_controller.generate(self.user_request, self.request)

        self.assertIs(result, self.expected_response)
        self.store_plan.assert_awaited_once_with(
            self.trips_db,
            self.generated_plan,
            "user-123",
        )

    async def test_generate_raises_http_exception_on_store_failure(self):
        self.store_plan.return_value = False

        with self.assertRaises(ai_controller.HTTPException) as context:
            await ai_controller.generate(self.user_request, self.request)

        self.assertEqual(context.exception.status_code, 500)
        self.assertEqual(
            context.exception.detail,
            "Error occurred while storing plan in MongoDB",
        )