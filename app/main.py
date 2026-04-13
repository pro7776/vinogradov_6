from fastapi import FastAPI
from app.database import engine, Base
from app.routers import users_router, auth_router
from app.logger import logger

# Метаданные для группировки эндпоинтов в документации
tags_metadata = [
    {
        "name": "users",
        "description": "Операции с пользователями: регистрация, просмотр списка, получение своих данных, защищённые ресурсы с проверкой scopes."
    },
    {
        "name": "authentication",
        "description": "Аутентификация и управление токенами: вход (получение access и refresh токенов), обновление access токена."
    }
]

app = FastAPI(
    title="JWT Auth Lab",
    description="Лабораторная работа №6: аутентификация и авторизация с использованием JWT, OAuth2, scopes и refresh token.",
    version="1.0.0",
    openapi_tags=tags_metadata
)

# Подключаем роутеры
app.include_router(users_router)
app.include_router(auth_router)


@app.on_event("startup")
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database initialized")


@app.get("/")
async def root():
    return {"message": "Welcome to JWT Auth Lab"}
