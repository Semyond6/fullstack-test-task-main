from fastapi import APIRouter

from src.api.endpoints import alerts, files

api_router = APIRouter()

api_router.include_router(alerts.router)
api_router.include_router(files.router)