# tests/test_ai_controller.py
from fastapi import HTTPException
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId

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
        self.store_plan.side_effect = HTTPException(
            status_code=500,
            detail="Error occurred while storing plan in MongoDB"
        )

        with self.assertRaises(ai_controller.HTTPException) as context:
            await ai_controller.generate(self.user_request, self.request)

        self.assertEqual(context.exception.status_code, 500)
        self.assertEqual(
            context.exception.detail,
            "Error occurred while storing plan in MongoDB",
        )

class TestUpdateTrip(IsolatedAsyncioTestCase):
    async def test_update_trip_success(self):
        trip_id = "507f1f77bcf86cd799439011"
        trips_db = MagicMock()
        trips_db.update_one = AsyncMock(
            return_value=SimpleNamespace(matched_count=1, modified_count=1)
        )
        request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(
                    db=SimpleNamespace(trips=trips_db)
                )
            )
        )
        existing_trip = {"destinations": [{"destination": "Old place"}]}
        update_model = MagicMock()

        with (
            patch.object(
                ai_controller,
                "get_trip_by_id",
                new_callable=AsyncMock,
                return_value=existing_trip,
            ),
            patch.object(
                ai_controller,
                "get_changed_fields",
                return_value={"destinations": [{"destination": "New place"}]},
            ),
        ):
            result = await ai_controller.update_trip(
                trip_id, update_model, request
            )

        assert result == {"message": "Trip updated successfully"}
        trips_db.update_one.assert_awaited_once()

    async def test_update_trip_not_found(self):
        trip_id = "507f1f77bcf86cd799439011"
        trips_db = MagicMock()
        trips_db.update_one = AsyncMock()
        request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(db=SimpleNamespace(trips=trips_db))
            )
        )

        with (
            patch.object(
                ai_controller,
                "get_trip_by_id",
                new_callable=AsyncMock,
                return_value=None,
            ),
            patch.object(ai_controller, "get_changed_fields") as get_changed_fields,
        ):
            with self.assertRaises(HTTPException) as context:
                await ai_controller.update_trip(trip_id, MagicMock(), request)

        self.assertEqual(context.exception.status_code, 404)
        self.assertEqual(context.exception.detail, "Trip not found")
        get_changed_fields.assert_not_called()
        trips_db.update_one.assert_not_awaited()


    async def test_update_trip_with_no_changed_fields(self):
        trip_id = "507f1f77bcf86cd799439011"
        trips_db = MagicMock()
        trips_db.update_one = AsyncMock()
        request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(db=SimpleNamespace(trips=trips_db))
            )
        )
        existing_trip = {"destinations": [{"destination": "Same place"}]}

        with (
            patch.object(
                ai_controller,
                "get_trip_by_id",
                new_callable=AsyncMock,
                return_value=existing_trip,
            ),
            patch.object(
                ai_controller,
                "get_changed_fields",
                return_value={},
            ),
        ):

            with self.assertRaises(HTTPException) as context:
                await ai_controller.update_trip(trip_id, MagicMock(), request)

            self.assertEqual(context.exception.status_code, 404)
            self.assertEqual(context.exception.detail, "No changes made")
            trips_db.update_one.assert_not_awaited()

class TestGetTrip(IsolatedAsyncioTestCase):
    def setUp(self):
        self.trips_db = MagicMock()
        self.request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(
                    db=SimpleNamespace(trips=self.trips_db)
                )
            )
        )

    async def test_returns_trip_when_found(self):
        trip_id = str(ObjectId())
        trip = {"destinations": []}

        with patch.object(
            ai_controller,
            "get_trip_by_id",
            new_callable=AsyncMock,
            return_value=trip,
        ) as get_by_id:
            result = await ai_controller.get_trip(trip_id, self.request)

        self.assertEqual(result, trip)
        get_by_id.assert_awaited_once_with(self.trips_db, trip_id)

    async def test_raises_404_when_trip_not_found(self):
        with patch.object(
            ai_controller,
            "get_trip_by_id",
            new_callable=AsyncMock,
            return_value=None,
        ):
            with self.assertRaises(HTTPException) as context:
                await ai_controller.get_trip(
                    str(ObjectId()), self.request
                )

        self.assertEqual(context.exception.status_code, 404)
        self.assertEqual(context.exception.detail, "Trip not found")


class TestGetTripsOfUser(IsolatedAsyncioTestCase):
    def setUp(self):
        self.trips_db = MagicMock()
        self.request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(
                    db=SimpleNamespace(trips=self.trips_db)
                )
            )
        )
        self.user_id = str(ObjectId())
        self.credentials = SimpleNamespace(credentials="test-token")

    async def test_returns_user_trips(self):
        trips = [{"destinations": []}]

        with (
            patch.object(
                ai_controller,
                "decode_access_token",
                return_value=self.user_id,
            ),
            patch.object(
                ai_controller,
                "get_trips_by_user",
                new_callable=AsyncMock,
                return_value=trips,
            ) as get_by_user,
        ):
            result = await ai_controller.get_trip_of_user(
                self.request, self.credentials
            )

        self.assertEqual(result, trips)
        get_by_user.assert_awaited_once_with(
            self.trips_db, self.user_id
        )

    async def test_returns_empty_list_when_user_has_no_trips(self):
        with (
            patch.object(
                ai_controller,
                "decode_access_token",
                return_value=self.user_id,
            ),
            patch.object(
                ai_controller,
                "get_trips_by_user",
                new_callable=AsyncMock,
                return_value=[],
            ),
        ):
            result = await ai_controller.get_trip_of_user(
                self.request, self.credentials
            )

        self.assertEqual(result, [])

class TestDeleteTrip(IsolatedAsyncioTestCase):
    def setUp(self):
        self.trips_db = AsyncMock()
        self.request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(
                    db=SimpleNamespace(trips=self.trips_db)
                )
            )
        )

    async def test_delete_trip_success(self):
        trip_id = str(ObjectId())
        trip = {"destinations": []}

        with patch.object(
            ai_controller,
            "get_trip_by_id",
            new_callable=AsyncMock,
            return_value=trip,
        ) as get_by_id:
            result = await ai_controller.delete_trip(trip_id, self.request)

        self.assertEqual(result, {"message": "Trip deleted successfully"})
        get_by_id.assert_awaited_once_with(self.trips_db, trip_id)
        self.trips_db.delete_one.assert_awaited_once_with({"_id": ObjectId(trip_id)})

    async def test_delete_trip_not_found(self):
        trip_id = str(ObjectId())

        with patch.object(
            ai_controller,
            "get_trip_by_id",
            new_callable=AsyncMock,
            return_value=None,
        ):
            with self.assertRaises(HTTPException) as context:
                await ai_controller.delete_trip(trip_id, self.request)

        self.assertEqual(context.exception.status_code, 404)
        self.assertEqual(context.exception.detail, "Trip not found")
        