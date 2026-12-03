from fastapi import HTTPException, Request
from app.db.database import create_client, create_indexes, get_database
from groq import AsyncGroq
from app.core.logger import logger
from app.services.ai_service import check_groq_client, create_generate_request, generate_plan, store_created_plan
from typing import Optional
from app.schemas.ai import ChatResponse, UserRequest

async def generate(userRequest: UserRequest, request: Request) -> ChatResponse:
    client: Optional[AsyncGroq] = check_groq_client(request)
    trips_db = request.app.state.db.trips
    
    generateRequest = await create_generate_request(userRequest)
    generatedPlan = await generate_plan(client, generateRequest)

    planStored=await store_created_plan(trips_db, generatedPlan, userRequest.user_id)
    if planStored:
        logger.info("Plan stored successfully in MongoDB")
    else:
        raise HTTPException(
                    status_code=500,
                    detail="Error occurred while storing plan in MongoDB"
                )
    return ChatResponse(content=generatedPlan.destinations)