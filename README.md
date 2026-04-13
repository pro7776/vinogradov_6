Моа-231, Виноградов А.В.



Задание 1. Подготовительный этап: создание проекта и первый коммит 


1. Создайте новую директорию для проекта, назовите её фамилия_инициалы_jwt (например, ivanov_ii_jwt) и перейдите в неё. 2. Инициализируйте git-репозиторий: git init 3. Создайте файл .gitignore и добавьте стандартные исключения для Pythonпроектов (шаблон: https://github.com/github/gitignore/blob/main/Python.gitignore). 4. Инициализируйте проект при помощи uv: uv init 5. Создайте виртуальное окружение и установите необходимые пакеты: uv venv # активация для Linux/macOS: source .venv/bin/activate # активация для Windows: .venv\Scripts\activate uv add fastapi uvicorn sqlalchemy alembic pydantic-settings python-jose[Проверьте файл pyproject.toml – зависимости должны появиться в [project.dependencies]. 6. Создайте структуру директорий: app/ ├── __init__.py ├── main.py ├── config.py ├── database.py ├── models/ │ └── __init__.py ├── schemas/ │ └── __init__.py ├── routers/ │ └── __init__.py └── core/ └── __init__.py 7. В app/config.py создайте базовый класс настроек (добавим параметры для JWT и БД): from pydantic_settings import BaseSettings, SettingsConfigDict class Settings(BaseSettings): app_name: str = "FastAPI JWT Lab" database_url: str = "sqlite+aiosqlite:///./app.db" secret_key: str = "change_this_in_production_please" algorithm: str = "HS256" access_token_expire_minutes: int = 30 model_config = SettingsConfigDict(env_file=".env") 8. В app/database.py настройте асинхронное подключение к SQLite: from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession from sqlalchemy.orm import sessionmaker, declarative_base from app.config import settings engine = create_async_engine(settings.database_url, echo=True) AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_Base = declarative_base() async def get_db() -> AsyncSession: async with AsyncSessionLocal() as session: yield session 9. В app/main.py создайте минимальноеприложение FastAPI с автогенерацией таблиц: from fastapi import FastAPI from app.database import engine, Base app = FastAPI(title="JWT Auth Lab") @app.on_event("startup") async def init_db(): async with engine.begin() as conn: await conn.run_sync(Base.metadata.create_all) @app.get("/") async def root(): return {"message": "Hello, JWT!"} 10. Запустите приложение и проверьте, что оно работает: uvicorn app.main:app --reload Откройте http://127.0.0.1:8000/docs – документация должна быть доступна.


![alt text](image-27.png)



![alt text](image-26.png)





11. Сделайте первый коммит: git add .gitignore pyproject.toml uv.lock .python-version app/ git commit -m "init: базовое FastAPI приложение с настройками БД и 






![alt text](image-25.png)







Задание 2. Модель пользователя и CRUD (без хеширования) 


1. Создайте файл app/models/user.py: from sqlalchemy import Column, Integer, String, Boolean from app.database import Base class User(Base): __tablename__ = "users" id = Column(Integer, primary_key=True, index=True) email = Column(String, unique=True, index=True, nullable=False) hashed_password = Column(String, nullable=False) is_active = Column(Boolean, default=True) 2. В app/models/__init__.py добавьте: from .user import User 3. Создайте Pydantic-схемы в app/schemas/user.py: from pydantic import BaseModel, EmailStr class UserBase(BaseModel): email: EmailStr is_active: bool = True class UserCreate(UserBase): password: str class User(UserBase): id: int class Config: from_attributes = True 4. В app/schemas/__init__.py: from .user import User, UserCreate 5. Создайте роутер app/routers/users.py с базовыми CRUD-эндпоинтами (пароль пока храним в открытом виде): from fastapi import APIRouter, Depends, HTTPException from sqlalchemy import select from sqlalchemy.ext.asyncio import AsyncSession from app import schemas from app.models import User from app.database import get_db router = APIRouter(prefix="/users", tags=["users"]) @router.post("/", response_model=schemas.User) async def create_user(user: schemas.UserCreate, db: AsyncSession = Depen result = await db.execute(select(User).where(User.email == user.emai if result.scalar_one_or_none(): raise HTTPException(400, "Email already registered") # Временно храним пароль как есть db_user = User(email=user.email, hashed_password=user.password) db.add(db_user) await db.commit() await db.refresh(db_user) return db_user @router.get("/", response_model=list[schemas.User]) async def read_users(skip: int = 0, limit: int = 10, db: AsyncSession = result = await db.execute(select(User).offset(skip).limit(limit)) return result.scalars().all() @router.get("/{user_id}", response_model=schemas.User) async def read_user(user_id: int, db: AsyncSession = Depends(get_db)): result = await db.execute(select(User).where(User.id == user_id)) user = result.scalar_one_or_none() if not user: raise HTTPException(404, "User not found") return user 6. В app/routers/__init__.py экспортируйте роутер: from .users import router as users_router 7. Подключите роутер в app/main.py. 8. Запустите приложение, через Swagger UI создайте пользователя (POST /users/) с email и паролем. Убедитесь, что пользователь создаётся. 




![alt text](image-24.png)









![alt text](image-23.png)
















9. Сделайте коммит: git add app/models/ app/schemas/ app/routers/ app/main.py git commit -m "feat: модель User и базовый CRUD (пароль открыт)" 


![alt text](image-22.png)






Задание 3. Хеширование паролей 

1. В app/core/security.py создайте функции хеширования: from passlib.context import CryptContext pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto") def verify_password(plain_password: str, hashed_password: str) -> bool: return pwd_context.verify(plain_password, hashed_password) def get_password_hash(password: str) -> str: return pwd_context.hash(password) 2. В роутере users.py импортируйте get_password_hash и замените прямое сохранение пароля на хеш: from app.core.security import get_password_hash # в create_user: hashed = get_password_hash(user.password) db_user = User(email=user.email, hashed_password=hashed) 3. Запустите приложение, создайте нового пользователя – в базе данных пароль должен храниться в захешированном виде. 











![alt text](image-21.png)










![alt text](image-20.png)








4. Сделайте коммит: git add app/core/security.py app/routers/users.py git commit -m "feat: добавлено хеширование паролей bcrypt" 








![alt text](image-19.png)







Задание 4. JWT: создание токенов и эндпоинт /token 


1. В app/core/security.py добавьте функцию создания JWT: from datetime import datetime, timedelta from jose import jwt from app.config import settings def create_access_token(data: dict, expires_delta: timedelta | None = No to_encode = data.copy() if expires_delta: expire = datetime.utcnow() + expires_delta else: expire = datetime.utcnow() + timedelta(minutes=15) to_encode.update({"exp": expire}) encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=s return encoded_jwt 2. Создайте схему токена в app/schemas/token.py: from pydantic import BaseModel class Token(BaseModel): access_token: str token_type: str class TokenData(BaseModel): email: str | None = None 3. Обновите app/schemas/__init__.py: from .user import User, UserCreate from .token import Token, TokenData 4. Создайте роутер app/routers/auth.py для эндпоинта /token: from fastapi import APIRouter, Depends, HTTPException, status from fastapi.security import OAuth2PasswordRequestForm from sqlalchemy import select from sqlalchemy.ext.asyncio import AsyncSession from datetime import timedelta from app import schemas from app.models import User from app.database import get_db from app.core.security import verify_password, create_access_token from app.config import settings router = APIRouter(tags=["authentication"]) @router.post("/token", response_model=schemas.Token) async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: As # Поиск пользователя по email (в form_data.username приходит email) result = await db.execute(select(User).where(User.email == form_data user = result.scalar_one_or_none() if not user or not verify_password(form_data.password, user.hashed_p raise HTTPException( status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password", headers={"WWW-Authenticate": "Bearer"}, ) access_token_expires = timedelta(minutes=settings.access_token_expir access_token = create_access_token( data={"sub": user.email}, expires_delta=access_token_expires ) return {"access_token": access_token, "token_type": "bearer"} 5. В app/routers/__init__.py добавьте: from .users import router as users_router from .auth import router as auth_router 6. В app/main.py подключите auth_router: from app.routers import users_router, auth_router app.include_router(auth_router) 7. Запустите приложение. Откройте /docs – появится кнопка "Authorize". Попробуйте выполнить POST /token с параметрами username (email) и password. Вы должны получить JSON с access_token.














![alt text](image-18.png)









8. Сделайте коммит: git add app/core/security.py app/schemas/token.py app/routers/auth.py ap git commit -m "feat: добавлен JWT-эндпоинт /token"



![alt text](image-17.png)








Задание 5. Защита маршрутов: зависимость get_current_user 


1. В app/core/security.py добавьте функцию для получения текущего пользователя из токена (пока без проверки scopes): from jose import JWTError from fastapi import Depends, HTTPException, status from fastapi.security import OAuth2PasswordBearer from sqlalchemy.ext.asyncio import AsyncSession from app.database import get_db from app.models import User from app.schemas import TokenData from app.config import settings oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token") async def get_current_user(token: str = Depends(oauth2_scheme), db: Asyn credentials_exception = HTTPException( status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials", headers={"WWW-Authenticate": "Bearer"}, ) try: payload = jwt.decode(token, settings.secret_key, algorithms=[set email: str = payload.get("sub") if email is None: raise credentials_exception token_data = TokenData(email=email) except JWTError: raise credentials_exception result = await db.execute(select(User).where(User.email == token_dat user = result.scalar_one_or_none() if user is None: raise credentials_exception return user 2. Добавьте защищённый эндпоинт /users/me в app/routers/users.py: from app.core.security import get_current_user @router.get("/me", response_model=schemas.User) async def read_users_me(current_user: User = Depends(get_current_user)): return current_user 3. Проверьте: откройте /docs, нажмите "Authorize", введите полученный ранее токен, затем вызовите GET /users/me. Должны получить данные текущего пользователя.


![alt text](image-16.png)








4. Сделайте коммит: git add app/core/security.py app/routers/users.py git commit -m "feat: добавлена защита маршрутов через get_current_use 



![alt text](image-15.png)





Задание 6. OAuth2 Scopes: разграничение доступа 




1. В модели User добавьте поле scopes (строка, например, "read:items write:items"): # app/models/user.py scopes = Column(String, default="read:items") 2. При создании пользователя можно задавать scopes (пока оставим по умолчанию). 3. В app/schemas/token.py добавьте scopes в TokenData: class TokenData(BaseModel): email: str | None = None scopes: str = "" 4. При создании токена включайте scopes пользователя: # в auth.py при логине access_token = create_access_token( data={"sub": user.email, "scopes": user.scopes}, expires_delta=access_token_expires ) 5. Модифицируйте get_current_user для проверки scopes (используя SecurityScopes): from fastapi.security import SecurityScopes oauth2_scheme = OAuth2PasswordBearer( tokenUrl="token", scopes={ "read:items": "Read items", "write:items": "Create or update items", "admin": "Administrative access", }, ) async def get_current_user( security_scopes: SecurityScopes, token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db) ) -> User: # ... декодирование ... token_scopes = payload.get("scopes", "").split() for scope in security_scopes.scopes: if scope not in token_scopes: raise HTTPException( status_code=status.HTTP_403_FORBIDDEN, detail=f"Not enough permissions. Required scope: {scope} ) # ... остальное ... 6. Создайте тестовый эндпоинт, требующий определённый scope (например, read:items): # app/routers/items.py (создайте, если нет) from fastapi import APIRouter, Depends from app.core.security import get_current_user router = APIRouter(prefix="/items", tags=["items"]) @router.get("/") async def read_items(current_user=Depends(get_current_user)): return [{"item": "example", "user": current_user.email}] И добавьте в main.py подключение этого роутера. 7. Проверьте: без токена – 401, с токеном, у которого нет scope read:items – 403.



















![alt text](image-14.png)









![alt text](image-13.png)





![alt text](image-12.png)







![alt text](image-11.png)






![alt text](image-10.png)


























8. Сделайте коммит: git add app/models/user.py app/schemas/token.py app/routers/auth.py app/git commit -m "feat: добавлена поддержка scopes" 




![alt text](image-9.png)






Задание 7. Самостоятельная работа (дополнительные коммиты) Каждый пункт должен быть отдельным коммитом с соответствующим префиксом (feat, fix, docs и т.д.). 


1. Добавьте refresh token • Создайте таблицу refresh_tokens (связь с пользователем). • При логине выдавайте refresh_token (JWT с долгим сроком жизни). • Эндпоинт /refresh принимает refresh token, проверяет его и выдаёт новый access token.



from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.sql import func
from app.database import Base

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token = Column(String, unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, server_default=func.now())







![alt text](image-8.png)










![alt text](image-7.png)






2. Логирование действий • Подключите стандартную библиотеку logging или loguru. • Логируйте попытки входа, ошибки аутентификации, доступ к защищённым ресурсам.





import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()]
)

logger = logging.getLogger("app")





2026-04-13 18:52:31,110 INFO sqlalchemy.engine.Engine BEGIN (implicit)
2026-04-13 18:52:31,110 - sqlalchemy.engine.Engine - INFO - BEGIN (implicit)
2026-04-13 18:52:31,112 INFO sqlalchemy.engine.Engine SELECT users.id, users.email, users.hashed_password, users.is_active, users.scopes 
FROM users 
WHERE users.email = ?
2026-04-13 18:52:31,112 - sqlalchemy.engine.Engine - INFO - SELECT users.id, users.email, users.hashed_password, users.is_active, users.scopes 
FROM users 
WHERE users.email = ?
2026-04-13 18:52:31,112 INFO sqlalchemy.engine.Engine [generated in 0.00019s] ('user@example.com',)
2026-04-13 18:52:31,112 - sqlalchemy.engine.Engine - INFO - [generated in 0.00019s] ('user@example.com',)
2026-04-13 18:52:31,329 - app - INFO - User user@example.com logged in successfully
2026-04-13 18:52:31,335 INFO sqlalchemy.engine.Engine INSERT INTO refresh_tokens (user_id, token, expires_at) VALUES (?, ?, ?) RETURNING id, created_at
2026-04-13 18:52:31,335 - sqlalchemy.engine.Engine - INFO - INSERT INTO refresh_tokens (user_id, token, expires_at) VALUES (?, ?, ?) RETURNING id, created_at
2026-04-13 18:52:31,335 INFO sqlalchemy.engine.Engine [generated in 0.00021s] (1, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyQGV4YW1wbGUuY29tIiwiZXhwIjoxNzc2Njg1OTUxLCJqdGkiOiIwMGViNjc3Yi1mYzM3LTRiNmUtOTU5YS0xYzQ1YTdmNzNmZDEifQ.9Nlr7GLA2P2fkluMwR9DriOzbsjLo5iSB6CKX3JJSMY', '2026-04-20 11:52:31.333730')
2026-04-13 18:52:31,335 - sqlalchemy.engine.Engine - INFO - [generated in 0.00021s] (1, 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyQGV4YW1wbGUuY29tIiwiZXhwIjoxNzc2Njg1OTUxLCJqdGkiOiIwMGViNjc3Yi1mYzM3LTRiNmUtOTU5YS0xYzQ1YTdmNzNmZDEifQ.9Nlr7GLA2P2fkluMwR9DriOzbsjLo5iSB6CKX3JJSMY', '2026-04-20 11:52:31.333730')
2026-04-13 18:52:31,336 INFO sqlalchemy.engine.Engine COMMIT
2026-04-13 18:52:31,336 - sqlalchemy.engine.Engine - INFO - COMMIT
INFO:     127.0.0.1:63946 - "POST /token HTTP/1.1" 200 OK





![alt text](image-6.png)







3. Роли пользователей (админ, обычный пользователь) • Расширьте модель User полем role (admin/user). • При создании токена добавляйте роль. • Напишите зависимость require_role(role), проверяющую роль из токена.












![alt text](image-5.png)














def require_role(required_role: str):
    async def role_checker(current_user: User = Depends(get_current_user)):
        if current_user.role != required_role:
            raise HTTPException(
                status_code=403, detail=f"Role {required_role} required")
        return current_user
    return role_checker



![alt text](image-4.png)








4. Тесты для аутентификации • Установите pytest, pytest-asyncio, httpx. • Напишите тесты на регистрацию, логин, доступ к защищённому маршруту с валидным/невалидным токеном.




import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.mark.asyncio
async def test_register_user():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/users/", json={
            "email": "test@example.com",
            "password": "123456",
            "role": "user"
        })
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "test@example.com"

@pytest.mark.asyncio
async def test_login_and_access_protected():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Регистрация
        await ac.post("/users/", json={"email": "test2@example.com", "password": "123"})
        # Логин
        resp = await ac.post("/token", data={"username": "test2@example.com", "password": "123"})
        assert resp.status_code == 200
        token = resp.json()["access_token"]
        # Доступ к защищённому ресурсу
        headers = {"Authorization": f"Bearer {token}"}
        resp2 = await ac.get("/users/me", headers=headers)
        assert resp2.status_code == 200
        # Доступ без токена
        resp3 = await ac.get("/users/me")
        assert resp3.status_code == 401

@pytest.mark.asyncio
async def test_wrong_password():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post("/users/", json={"email": "test3@example.com", "password": "correct"})
        resp = await ac.post("/token", data={"username": "test3@example.com", "password": "wrong"})
        assert resp.status_code == 401











(6) PS D:\Laba\Razrabotka\semsetr_2\6> pytest tests/ -v
=============================================================================================================== test session starts ================================================================================================================
platform win32 -- Python 3.13.2, pytest-9.0.3, pluggy-1.6.0 -- D:\Laba\Razrabotka\semsetr_2\6\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: D:\Laba\Razrabotka\semsetr_2\6
configfile: pyproject.toml
plugins: anyio-4.13.0, asyncio-1.3.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collected 3 items                                                                                                                                                                                                                                   

tests/test_auth.py::test_register_user PASSED                                                                                                                                                                                                 [ 33%]
tests/test_auth.py::test_login_and_access_protected PASSED                                                                                                                                                                                    [ 66%]
tests/test_auth.py::test_wrong_password PASSED                                                                                                                                                                                                [100%]

================================================================================================================= warnings summary =================================================================================================================
app\main.py:13
  D:\Laba\Razrabotka\semsetr_2\6\app\main.py:13: DeprecationWarning: 
          on_event is deprecated, use lifespan event handlers instead.
  
          Read more about it in the
          [FastAPI docs for Lifespan Events](https://fastapi.tiangolo.com/advanced/events/).
          
    @app.on_event("startup")

.venv\Lib\site-packages\fastapi\applications.py:4656
  D:\Laba\Razrabotka\semsetr_2\6\.venv\Lib\site-packages\fastapi\applications.py:4656: DeprecationWarning: 
          on_event is deprecated, use lifespan event handlers instead.
  
          Read more about it in the
          [FastAPI docs for Lifespan Events](https://fastapi.tiangolo.com/advanced/events/).
          
    return self.router.on_event(event_type)  # ty: ignore[deprecated]

tests/test_auth.py::test_login_and_access_protected
  D:\Laba\Razrabotka\semsetr_2\6\app\core\security.py:107: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    expire = datetime.utcnow() + expires_delta

tests/test_auth.py::test_login_and_access_protected
  D:\Laba\Razrabotka\semsetr_2\6\app\routers\auth.py:51: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    expires_at=datetime.utcnow() + refresh_token_expires

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
========================================================================================================== 3 passed, 4 warnings in 2.03s ===========================================================================================================
(6) PS D:\Laba\Razrabotka\semsetr_2\6> 



![alt text](image-3.png)







5. Документация в Swagger • Добавьте детальные описания для всех эндпоинтов (summary, description, примеры ответов). • Убедитесь, что scopes отображаются в документации. 

![alt text](image-2.png)



![alt text](image-1.png)



![alt text](image.png)

