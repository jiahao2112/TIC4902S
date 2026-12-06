from fastapi import APIRouter
from app.schemas.ai import ChatResponse
from app.controllers.ai_controller import delete_trip, generate, get_trip_of_user, update_trip, get_trip

router = APIRouter()

@router.get("/")
async def health():
    return {"status": "AI service is running"}

router.add_api_route("/generate", generate, methods=["POST"], response_model=ChatResponse)
router.add_api_route("/update/{trip_id}", update_trip, methods=["PUT"])
router.add_api_route("/trip/{trip_id}", get_trip, methods=["GET"])
router.add_api_route("/my_trips", get_trip_of_user, methods=["GET"])
router.add_api_route("/delete/{trip_id}", delete_trip, methods=["DELETE"])