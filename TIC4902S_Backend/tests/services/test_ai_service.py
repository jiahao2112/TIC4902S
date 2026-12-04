from app.schemas.ai import GeneratedPlan
import httpx
from fastapi import HTTPException
from groq import APIConnectionError, APIStatusError, RateLimitError
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, MagicMock, patch
from pydantic import ValidationError
import json
from bson import ObjectId
from pymongo.errors import PyMongoError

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

def make_plan(destination="Gardens by the Bay"):
    return GeneratedPlan.model_validate({
        "destinations": [
            {
                "destination": destination,
                "longitude": 103.86381889,
                "latitude": 1.2815655,
            }
        ]
    })


class TestStoreCreatedPlan(IsolatedAsyncioTestCase):
    async def test_inserts_plan_and_returns_id(self):
        trips_db = MagicMock()
        inserted_id = ObjectId()
        trips_db.insert_one = AsyncMock(
            return_value=SimpleNamespace(inserted_id=inserted_id)
        )
        generated_plan = make_plan()

        result = await ai_service.store_created_plan(
            trips_db, generated_plan, "user-123"
        )

        self.assertEqual(result["_id"], str(inserted_id))
        self.assertEqual(result["user_id"], "user-123")
        trips_db.insert_one.assert_awaited_once()

    async def test_database_error_becomes_http_500(self):
        trips_db = MagicMock()
        trips_db.insert_one = AsyncMock(
            side_effect=PyMongoError("Database unavailable")
        )

        with self.assertRaises(HTTPException) as context:
            await ai_service.store_created_plan(
                trips_db, make_plan(), "user-123"
            )

        self.assertEqual(context.exception.status_code, 500)


class TestGetTripById(IsolatedAsyncioTestCase):
    async def test_returns_trip_when_found(self):
        trip_id = ObjectId()
        trips_db = MagicMock()
        trips_db.find_one = AsyncMock(
            return_value={
                "_id": trip_id,
                "destinations": [
                    {
                        "destination": "Gardens by the Bay",
                        "longitude": 103.86381889,
                        "latitude": 1.2815655,
                    }
                ],
            }
        )

        result = await ai_service.get_trip_by_id(trips_db, str(trip_id))

        self.assertEqual(
            result.destinations[0].destination,
            "Gardens by the Bay",
        )
        trips_db.find_one.assert_awaited_once_with({"_id": trip_id})

    async def test_raises_404_when_trip_is_missing(self):
        trips_db = MagicMock()
        trips_db.find_one = AsyncMock(return_value=None)

        with self.assertRaises(HTTPException) as context:
            await ai_service.get_trip_by_id(
                trips_db, str(ObjectId())
            )

        self.assertEqual(context.exception.status_code, 404)

    async def test_database_error_becomes_http_500(self):
        trips_db = MagicMock()
        trips_db.find_one = AsyncMock(
            side_effect=PyMongoError("Database unavailable")
        )

        with self.assertRaises(HTTPException) as context:
            await ai_service.get_trip_by_id(
                trips_db, str(ObjectId())
            )

        self.assertEqual(context.exception.status_code, 500)


class TestGetChangedFields(TestCase):
    def test_returns_only_changed_unprotected_fields(self):
        current = make_plan("Old place")
        updated = make_plan("New place")

        result = ai_service.get_changed_fields(current, updated)

        self.assertEqual(
            result["destinations"][0]["destination"],
            "New place",
        )
        self.assertNotIn("user_id", result)
        self.assertNotIn("id", result)


class TestGetTripsByUser(IsolatedAsyncioTestCase):
    async def test_returns_paginated_trips(self):
        trips_db = MagicMock()
        cursor = MagicMock()
        cursor.skip.return_value = cursor
        cursor.limit.return_value = cursor
        cursor.to_list = AsyncMock(
            return_value=[
                {
                    "_id": ObjectId(),
                    "destinations": [
                        {
                            "destination": "Gardens by the Bay",
                            "longitude": 103.86381889,
                            "latitude": 1.2815655,
                        }
                    ],
                }
            ]
        )
        trips_db.find.return_value = cursor

        result = await ai_service.get_trips_by_user(
            trips_db, "user-123", page=2, page_size=5
        )

        trips_db.find.assert_called_once_with({"user_id": "user-123"})
        cursor.skip.assert_called_once_with(5)
        cursor.limit.assert_called_once_with(5)
        cursor.to_list.assert_awaited_once_with(length=5)
        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0].destinations[0].destination,
            "Gardens by the Bay",
        )

    async def test_database_error_becomes_http_500(self):
        trips_db = MagicMock()
        trips_db.find.side_effect = PyMongoError("Database unavailable")

        with self.assertRaises(HTTPException) as context:
            await ai_service.get_trips_by_user(trips_db, "user-123")

        self.assertEqual(context.exception.status_code, 500)