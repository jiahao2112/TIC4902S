from fastapi import APIRouter
from app.schemas.ai import ChatResponse
from app.controllers.ai_controller import generate

router = APIRouter()

@router.get("/")
async def health():
    return {"status": "AI service is running"}

router.add_api_route("/generate", generate, methods=["POST"], response_model=ChatResponse)