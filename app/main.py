from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.api.system import router as system_router
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Место для подключения к брокерам/клиентам при старте
    yield
    # Место для корректного закрытия соединений при остановке


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

app.include_router(system_router, prefix=settings.API_V1_STR, tags=["system"])