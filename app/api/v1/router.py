from fastapi import APIRouter
from app.api.v1.ingestion import router as ingestion_router

api_router = APIRouter()
api_router.include_router(ingestion_router, prefix="/ingest", tags=["ingestion"])