from app.services.translate_service import translate_text
from fastapi import HTTPException, Request
from app.schemas.translate import TranslateRequest

def translate(translate_request:TranslateRequest, request: Request) -> str:
    text = translate_request.text
    source = translate_request.source
    target = translate_request.target
    if not text:
        return
    translated_text = translate_text(text, source, target)
    if not translated_text:
        raise HTTPException(status_code=502, detail="Translation failed")
    return translated_text
