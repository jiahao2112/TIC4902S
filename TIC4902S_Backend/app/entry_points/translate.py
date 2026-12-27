from fastapi import FastAPI
from app.routes.translate import router as translate_router

app = FastAPI(version="1.0.0")
app.include_router(translate_router)