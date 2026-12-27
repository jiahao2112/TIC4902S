from fastapi import APIRouter
from app.controllers.translate_controller import translate

router = APIRouter()

@router.get("/")
async def health():
    return "Translate service is running"

router.add_api_route("/translate_text",translate, methods=["POST"])