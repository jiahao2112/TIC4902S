from fastapi import HTTPException, Request, Depends
from groq import AsyncGroq
from app.core.logger import logger
from app.services.ai_service import check_groq_client, create_generate_request, generate_plan, get_changed_fields, store_created_plan, get_trip_by_id, get_trips_by_user
from typing import Optional
from app.schemas.ai import ChatResponse, GeneratedPlan, UserRequest
from fastapi.security import HTTPAuthorizationCredentials
from app.core.security import decode_access_token, bearer_scheme
from bson import ObjectId

async def generate(userRequest: UserRequest, request: Request) -> ChatResponse:
    client: Optional[AsyncGroq] = check_groq_client(request)
    trips_db = request.app.state.db.trips
    
    generateRequest = await create_generate_request(userRequest)
    generatedPlan = await generate_plan(client, generateRequest)

    stored_plan = await store_created_plan(trips_db, generatedPlan, userRequest.user_id)
    return ChatResponse(trip_id=stored_plan["_id"], trip=stored_plan["destinations"])

async def update_trip(trip_id:str, toUpdateTrip: GeneratedPlan, request: Request) -> dict:
    trips_db = request.app.state.db.trips
    trip = await get_trip_by_id(trips_db, trip_id)
    if not trip:
        raise HTTPException(
            status_code=404,
            detail="Trip not found"
        )
    fields_to_update = get_changed_fields(trip, toUpdateTrip)
    if not fields_to_update:
        raise HTTPException(
            status_code=404,
            detail="No changes made"
        )
    await trips_db.update_one({"_id": ObjectId(trip_id)}, {"$set": fields_to_update})
    return {"message": "Trip updated successfully"}

async def get_trip(trip_id:str, request: Request) -> GeneratedPlan:
    trips_db = request.app.state.db.trips
    trip = await get_trip_by_id(trips_db, trip_id)
    if trip:
        return trip
    else:
        raise HTTPException(
            status_code=404,
            detail="Trip not found"
        )

async def get_trip_of_user(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)) -> list[GeneratedPlan]:
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authorization credentials are missing"
        )
    user_id = str(ObjectId(decode_access_token(credentials.credentials)))
    trips_db = request.app.state.db.trips
    trips = await get_trips_by_user(trips_db, user_id)
    if trips:
        return trips
    else:
        return []

async def delete_trip(trip_id:str, request: Request) -> dict:
    trips_db = request.app.state.db.trips
    trip = await get_trip_by_id(trips_db, trip_id)
    if not trip:
        raise HTTPException(
            status_code=404,
            detail="Trip not found"
        )
    await trips_db.delete_one({"_id": ObjectId(trip_id)})
    return {"message": "Trip deleted successfully"}