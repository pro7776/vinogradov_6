from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
from jose import jwt, JWTError

from app import schemas
from app.models import User, RefreshToken
from app.database import get_db
from app.core.security import verify_password, create_access_token, create_refresh_token
from app.config import settings
from app.logger import logger

router = APIRouter(tags=["authentication"])


@router.post(
    "/token",
    response_model=schemas.Token,
    summary="Логин и получение токенов",
    description="Аутентификация по email (в поле username) и паролю. Возвращает access_token (срок жизни задаётся в настройках) и refresh_token (срок жизни 7 дней).",
    responses={
        200: {"description": "Успешная аутентификация, возвращены токены"},
        401: {"description": "Неверный email или пароль"}
    }
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(User).where(User.email == form_data.username))
    user = result.scalar_one_or_none()
    if not user or not verify_password(form_data.password, user.hashed_password):
        logger.warning(f"Failed login attempt for email: {form_data.username}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    logger.info(f"User {user.email} logged in successfully")

    access_token_expires = timedelta(
        minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": user.email, "scopes": user.scopes},
        expires_delta=access_token_expires
    )

    refresh_token_expires = timedelta(days=7)
    refresh_token = create_refresh_token(
        data={"sub": user.email},
        expires_delta=refresh_token_expires
    )

    db_refresh = RefreshToken(
        user_id=user.id,
        token=refresh_token,
        expires_at=datetime.utcnow() + refresh_token_expires
    )
    db.add(db_refresh)
    await db.commit()

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "refresh_token": refresh_token
    }


@router.post(
    "/refresh",
    response_model=schemas.Token,
    summary="Обновление access токена",
    description="Передайте действующий refresh_token, чтобы получить новый access_token. Refresh token при этом остаётся действительным.",
    responses={
        200: {"description": "Новый access_token успешно выдан"},
        401: {"description": "Невалидный, истёкший или отсутствующий refresh_token"}
    }
)
async def refresh_access_token(
    refresh_token: str,
    db: AsyncSession = Depends(get_db)
):
    try:
        payload = jwt.decode(refresh_token, settings.secret_key,
                             algorithms=[settings.algorithm])
        email = payload.get("sub")
        jti = payload.get("jti")
        if email is None or jti is None:
            raise HTTPException(
                status_code=401, detail="Invalid refresh token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    result = await db.execute(select(RefreshToken).where(RefreshToken.token == refresh_token))
    stored_token = result.scalar_one_or_none()
    if not stored_token or stored_token.expires_at < datetime.utcnow():
        raise HTTPException(
            status_code=401, detail="Refresh token expired or revoked")

    result_user = await db.execute(select(User).where(User.email == email))
    user = result_user.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    access_token_expires = timedelta(
        minutes=settings.access_token_expire_minutes)
    new_access_token = create_access_token(
        data={"sub": user.email, "scopes": user.scopes},
        expires_delta=access_token_expires
    )
    logger.info(
        f"Refresh token used for user {user.email}, issued new access token")

    return {
        "access_token": new_access_token,
        "token_type": "bearer",
        "refresh_token": refresh_token
    }
