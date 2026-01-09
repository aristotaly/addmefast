from fastapi import FastAPI
from shopassist.core.config import settings
from shopassist.api.v1.api import api_router

app = FastAPI(title=settings.PROJECT_NAME)

app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/")
async def root():
    return {"message": "Welcome to ShopAssist Autopilot API"}

@app.get("/health")
async def health_check():
    return {"status": "ok"}
