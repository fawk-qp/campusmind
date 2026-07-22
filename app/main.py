from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.system import router as system_router
from app.api.v1.router import api_router as v1_router
from app.api.v1 import categories  # Наш новый роутер
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


# 1. Сначала ИНИЦИАЛИЗИРУЕМ приложение
app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

# 2. Затем добавляем CORS Middleware (ОБЯЗАТЕЛЬНО ПОСЛЕ инициализации app)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Разрешаем запросы откуда угодно (для локальной разработки)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. Подключаем роуты
app.include_router(system_router, prefix=settings.API_V1_STR, tags=["system"])
app.include_router(v1_router, prefix=settings.API_V1_STR)

# 4. Подключаем категории
app.include_router(categories.router, prefix=settings.API_V1_STR)