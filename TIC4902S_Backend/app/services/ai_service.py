from typing import Optional
from app.schemas.ai import (
    ChatRequest,
    SystemMessage,
    GeneratedPlan,
    UserMessage,
    UserRequest,
)
import json
from groq import APIConnectionError, APIStatusError, AsyncGroq, RateLimitError
from app.core.logger import logger
from fastapi import HTTPException, Request
from pymongo.errors import PyMongoError


def check_groq_client(request: Request) -> AsyncGroq:
    client: Optional[AsyncGroq] = request.app.state.groq_client
    if client is None:
        logger.warning("Groq is not configured. Set GROQ_API_KEY in your .env file.")
        raise HTTPException(
            status_code=503,
            detail="Groq is not configured. Set GROQ_API_KEY in your .env file.",
        )
    return client


async def create_generate_request(userRequest: UserRequest) -> ChatRequest:
    return ChatRequest(
        messages=[
            SystemMessage(),
            UserMessage(content=userRequest.content),
        ]
    )

def convert_message_content(message: UserMessage) -> str:
    # Convert each content item into a JSON string
    converted_content = [c.model_dump_json() for c in message.content]
    # Join them into one string (API requires content to be a string)
    return " ".join(converted_content)

def create_payload(generateRequest: ChatRequest) -> dict:
    messages = []
    for message in generateRequest.messages:
        if isinstance(message, UserMessage):
            # Convert each content item into a JSON string
            converted_content = convert_message_content(message)
            msg_dict = {
                "role": message.role,
                "content": converted_content,
            }
        else:
            # If content is already a string
            msg_dict = {"role": message.role, "content": str(message.content)}
        messages.append(msg_dict)
    payload = {
        "model": generateRequest.model,
        "messages": messages,
        "temperature": generateRequest.temperature,
        "max_tokens": generateRequest.max_tokens,
        "response_format": generateRequest.response_format.model_dump(
            by_alias=True
        ),
    }
    return payload

async def generate_plan(client: AsyncGroq, generateRequest: ChatRequest) -> GeneratedPlan:
    try:
        payload = create_payload(generateRequest)
        completion = await client.chat.completions.create(**payload)
        logger.info("Plan generated successfully from Groq")
    except RateLimitError as exc:
        logger.warning(
            "Groq rate limit exceeded. Retry after: %s; token reset: %s; request reset: %s",
            exc.response.headers.get("retry-after"),
            exc.response.headers.get("x-ratelimit-reset-tokens"),
            exc.response.headers.get("x-ratelimit-reset-requests"),
        )
        raise HTTPException(
            status_code=429, detail="Groq rate limit exceeded."
        ) from exc
    except APIConnectionError as exc:
        logger.warning("Could not connect to Groq. Please try again.")
        raise HTTPException(
            status_code=502, detail="Could not connect to Groq. Please try again."
        ) from exc
    except APIStatusError as exc:
        logger.warning(exc)
        raise HTTPException(
            status_code=502,
            detail="Groq returned an error while generating a response.",
        ) from exc

    content = completion.choices[0].message.content or None
    # Try to parse the JSON string into a dict
    parsed = json.loads(content)
    # Validate against your Pydantic model
    plan = GeneratedPlan.model_validate(parsed)
    return plan


async def store_created_plan(trips_db, generatedPlan: GeneratedPlan, user_id: str) -> bool:
    try:
        plan = generatedPlan.model_dump()
        plan["user_id"] = user_id
        # Store the plan in MongoDB
        await trips_db.insert_one(plan)
        return True
    except PyMongoError as exc:
        logger.error("Error occurred while storing plan in MongoDB")
        return False
