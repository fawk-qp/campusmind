from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.api.system import router as system_router
from app.api.v1.router import api_router as v1_router
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

# Подключаем роуты
app.include_router(system_router, prefix=settings.API_V1_STR, tags=["system"])
app.include_router(v1_router, prefix=settings.API_V1_STR)