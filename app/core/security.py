from uuid import uuid4
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, SecurityScopes
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import User
from app.schemas import TokenData
from app.logger import logger

# Хеширование паролей
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    # bcrypt: обрезаем до 72 символов (опционально, если пароль длинный)
    plain_password = plain_password[:72]
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    # bcrypt: обрезаем до 72 символов
    truncated = password[:72]
    return pwd_context.hash(truncated)

# Создание JWT токена


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode, settings.secret_key, algorithm=settings.algorithm)
    return encoded_jwt


# OAuth2 схема (для Swagger и получения токена)
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="token",
    scopes={
        "read:items": "Read items",
        "write:items": "Create or update items",
        "admin": "Administrative access",
    },
)

# Получение текущего пользователя из токена


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
    security_scopes: SecurityScopes = None,  # теперь необязательный
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.secret_key,
                             algorithms=[settings.algorithm])
        email: str = payload.get("sub")
        token_scopes = payload.get("scopes", "")
        if email is None:
            raise credentials_exception
        token_data = TokenData(email=email, scopes=token_scopes)
    except JWTError as e:
        logger.error(f"JWT decode error: {e}")
        raise credentials_exception

    result = await db.execute(select(User).where(User.email == token_data.email))
    user = result.scalar_one_or_none()
    if user is None:
        logger.warning(f"User {token_data.email} not found in DB")
        raise credentials_exception

    # Проверка scopes только если они были запрошены (через Security(...))
    if security_scopes and security_scopes.scopes:
        required_scopes = security_scopes.scopes
        user_scopes = token_data.scopes.split()
        for scope in required_scopes:
            if scope not in user_scopes:
                logger.warning(f"User {user.email} missing scope {scope}")
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Not enough permissions. Required scope: {scope}",
                    headers={"WWW-Authenticate": "Bearer"},
                )
    return user


# Функция создания refresh token (долгоживущий)

def create_refresh_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=7)
    to_encode.update({"exp": expire, "jti": str(uuid4())})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def require_role(required_role: str):
    async def role_checker(current_user: User = Depends(get_current_user)):
        if current_user.role != required_role:
            raise HTTPException(
                status_code=403, detail=f"Role {required_role} required")
        return current_user
    return role_checker
