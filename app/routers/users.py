from fastapi import APIRouter, Depends, HTTPException, Security
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app import schemas
from app.models import User
from app.database import get_db
from app.core.security import get_password_hash, get_current_user

router = APIRouter(prefix="/users", tags=["users"])


@router.post(
    "/",
    response_model=schemas.User,
    summary="Регистрация нового пользователя",
    description="Создаёт пользователя с указанными email, паролем и ролью (по умолчанию 'user'). Пароль хешируется перед сохранением.",
    responses={
        200: {"description": "Пользователь успешно создан"},
        400: {"description": "Email уже зарегистрирован"}
    }
)
async def create_user(user: schemas.UserCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == user.email))
    if result.scalar_one_or_none():
        raise HTTPException(400, "Email already registered")
    hashed = get_password_hash(user.password)
    db_user = User(email=user.email, hashed_password=hashed)
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user


@router.get(
    "/",
    response_model=list[schemas.User],
    summary="Получить список пользователей",
    description="Возвращает список всех зарегистрированных пользователей (без паролей). Поддерживается пагинация через параметры skip и limit.",
    responses={
        200: {"description": "Список пользователей успешно получен"}
    }
)
async def read_users(skip: int = 0, limit: int = 10, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).offset(skip).limit(limit))
    return result.scalars().all()


@router.get(
    "/me",
    response_model=schemas.User,
    summary="Получить данные текущего пользователя",
    description="Возвращает информацию о пользователе, который в данный момент авторизован (по токену). Требует наличия access токена.",
    responses={
        200: {"description": "Данные пользователя"},
        401: {"description": "Невалидный или отсутствующий токен"}
    }
)
async def read_users_me(current_user: User = Security(get_current_user)):
    return current_user


@router.get(
    "/protected-items",
    summary="Доступ к защищённому ресурсу (требуется scope read:items)",
    description="Эндпоинт требует наличия у пользователя scope 'read:items'. В противном случае возвращается ошибка 403.",
    responses={
        200: {"description": "Секретные данные"},
        401: {"description": "Отсутствует или невалидный токен"},
        403: {"description": "Недостаточно прав (требуется scope read:items)"}
    }
)
async def protected_items(current_user: User = Security(get_current_user, scopes=["read:items"])):
    return [{"item": "secret", "description": "You have read:items scope"}]


@router.get(
    "/{user_id}",
    response_model=schemas.User,
    summary="Получить пользователя по ID",
    description="Возвращает данные пользователя по его числовому идентификатору.",
    responses={
        200: {"description": "Пользователь найден"},
        404: {"description": "Пользователь с таким ID не существует"}
    }
)
async def read_user(user_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "User not found")
    return user
