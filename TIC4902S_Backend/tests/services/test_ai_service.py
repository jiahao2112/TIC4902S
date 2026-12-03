import httpx
from fastapi import HTTPException
from groq import APIConnectionError, APIStatusError, RateLimitError
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, MagicMock, patch
from pydantic import ValidationError
import json

from app.services import ai_service

class TestCheckGroqClient(TestCase):
    def test_returns_configured_client(self):
        client = MagicMock()
        request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(groq_client=client)
            )
        )

        self.assertIs(ai_service.check_groq_client(request), client)

    def test_raises_503_when_client_is_not_configured(self):
        request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(groq_client=None)
            )
        )

        with self.assertRaises(HTTPException) as context:
            ai_service.check_groq_client(request)

        self.assertEqual(context.exception.status_code, 503)

class TestGeneratePlanExceptions(IsolatedAsyncioTestCase):
    async def _assert_groq_error(self, error, status_code, detail):
        client = MagicMock()
        client.chat.completions.create = AsyncMock(side_effect=error)

        with patch.object(ai_service, "create_payload", return_value={}):
            with self.assertRaises(HTTPException) as context:
                await ai_service.generate_plan(client, MagicMock())

        self.assertEqual(context.exception.status_code, status_code)
        self.assertEqual(context.exception.detail, detail)

    async def test_rate_limit_error_becomes_429(self):
        response = httpx.Response(
            429,
            headers={"retry-after": "30"},
            request=httpx.Request("POST", "https://api.groq.com"),
        )
        error = RateLimitError(
            message="Rate limit exceeded",
            response=response,
            body={"error": "Rate limit exceeded"},
        )

        await self._assert_groq_error(
            error, 429, "Groq rate limit exceeded."
        )

    async def test_connection_error_becomes_502(self):
        error = APIConnectionError(
            message="Connection failed",
            request=httpx.Request("POST", "https://api.groq.com"),
        )

        await self._assert_groq_error(
            error, 502, "Could not connect to Groq. Please try again."
        )

    async def test_api_status_error_becomes_502(self):
        response = httpx.Response(
            400,
            request=httpx.Request("POST", "https://api.groq.com"),
        )
        error = APIStatusError(
            message="Bad request",
            response=response,
            body={"error": "Bad request"},
        )

        await self._assert_groq_error(
            error, 502, "Groq returned an error while generating a response."
        )

    async def test_invalid_json_from_groq_raises_json_decode_error(self):
        client = MagicMock()
        client.chat.completions.create = AsyncMock(
            return_value=SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content="not JSON")
                    )
                ]
            )
        )

        with patch.object(ai_service, "create_payload", return_value={}):
            with self.assertRaises(json.JSONDecodeError):
                await ai_service.generate_plan(client, MagicMock())

    async def test_schema_invalid_json_from_groq_raises_validation_error(self):
        client = MagicMock()
        client.chat.completions.create = AsyncMock(
            return_value=SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(
                            content='{"destinations": [{}]}'
                        )
                    )
                ]
            )
        )

        with patch.object(ai_service, "create_payload", return_value={}):
            with self.assertRaises(ValidationError):
                await ai_service.generate_plan(client, MagicMock())