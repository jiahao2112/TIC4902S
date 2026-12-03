from app.schemas.user import TokenResponse, UserResponse
from fastapi import APIRouter
from app.controllers.user_controller import signup, login, current_user

router = APIRouter()

@router.get("/")
async def health():
    return "User service is running"

router.add_api_route("/signup", signup, methods=["POST"], response_model=UserResponse)
router.add_api_route("/login", login, methods=["POST"], response_model=TokenResponse)
router.add_api_route("/me", current_user, methods=["GET"], response_model=UserResponse)